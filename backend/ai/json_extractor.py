import json
import re
import logging
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)

# These are the fields that MUST exist in a valid email JSON.
# If any are missing, we fill them with the default value.
REQUIRED_EMAIL_FIELDS = {
    "campaign_type":  "custom",
    "recipient_id":   "",
    "subject_line":   "Hello from us",
    "preview_text":   "",
    "body": {
        "greeting":      "Hi there,",
        "opening":       "",
        "main_content":  "",
        "call_to_action": "Learn More",
        "cta_url":       "https://example.com",
        "closing":       "Best regards, The Team",
    },
    "metadata": {
        "tone":                        "professional",
        "personalization_signals_used": [],
        "recommended_send_time":       "Tuesday 10:00 AM",
        "estimated_open_rate_boost":   "unknown",
        "reasoning":                   "",
    }
}


# =============================================================================
# LAYER 1: Direct JSON Parse
# =============================================================================

def _try_direct_parse(text: str) -> Optional[Any]:
    """
    Attempt direct json.loads() on the raw text.
    This works when the AI correctly outputs clean JSON with no extra text.
    
    Returns None if parsing fails (not a ValueError/exception — just None).
    """
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        return None


# =============================================================================
# LAYER 2: Regex Extraction + Text Cleaning
# =============================================================================

def _clean_json_text(text: str) -> str:

    text = re.sub(r'```(?:json|JSON|javascript|js)?\s*', '', text)
    text = text.replace('```', '')
    
    json_object_match = re.search(r'\{[\s\S]*\}', text)
    json_array_match  = re.search(r'\[[\s\S]*\]', text)
    
    if json_object_match and json_array_match:
        if json_object_match.start() < json_array_match.start():
            text = json_object_match.group()
        else:
            text = json_array_match.group()
    elif json_object_match:
        text = json_object_match.group()
    elif json_array_match:
        text = json_array_match.group()
    text = re.sub(r',\s*([}\]])', r'\1', text)
    text = re.sub(r"(?<!\w)'([^']*?)'(?!\w)", r'"\1"', text)
    text = re.sub(r'\bNone\b', 'null', text)
    text = re.sub(r'\bTrue\b', 'true', text)
    text = re.sub(r'\bFalse\b', 'false', text)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    return text.strip()


def _try_cleaned_parse(text: str) -> Optional[Any]:
    cleaned = _clean_json_text(text)
    
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.debug(f"Cleaned parse failed: {e}  cleaned text preview: {cleaned[:200]}")
        return None


# =============================================================================
# LAYER 3: JSON5 Fallback (More Permissive Parser)
# =============================================================================

def _try_json5_parse(text: str) -> Optional[Any]:

    try:
        import json5
        cleaned = _clean_json_text(text)
        return json5.loads(cleaned)
    except ImportError:
        logger.debug("json5 library not installed  skipping JSON5 fallback")
        return None
    except Exception as e:
        logger.debug(f"JSON5 parse failed: {e}")
        return None


# =============================================================================
# SCHEMA VALIDATION & NORMALIZATION
# =============================================================================

def _deep_merge_defaults(data: dict, defaults: dict) -> dict:
    
    result = dict(defaults)  # Start with a copy of defaults
    
    for key, value in data.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            # Recursively merge nested dicts
            result[key] = _deep_merge_defaults(value, result[key])
        else:
            # Non-dict value: data's value takes priority over default
            result[key] = value
    
    return result


def _validate_single_email(data: dict, customer_id: str = "") -> dict:
    
    validated = _deep_merge_defaults(data, REQUIRED_EMAIL_FIELDS)
    
    # Inject customer_id if the AI left it blank
    if not validated.get("recipient_id") and customer_id:
        validated["recipient_id"] = customer_id
    
    # Truncate subject line if too long (60 char mobile limit)
    subject = validated.get("subject_line", "")
    if len(subject) > 60:
        logger.warning(f"Subject line too long ({len(subject)} chars)  truncating")
        validated["subject_line"] = subject[:57] + "..."
    
    # Validate campaign_type
    valid_types = {"welcome", "reengagement", "followup", "variant_test", "custom", "rewrite"}
    if validated.get("campaign_type") not in valid_types:
        logger.warning(f"Invalid campaign_type '{validated.get('campaign_type')}'  setting to 'custom'")
        validated["campaign_type"] = "custom"
    
    return validated


# =============================================================================
# MAIN PUBLIC FUNCTION
# =============================================================================

def extract_email_json(
    ai_response: str,
    is_multi_variant: bool = False,
    customer_id: str = "",
) -> Union[Dict, List[Dict]]:
    
    if not ai_response or not ai_response.strip():
        raise ValueError("AI returned an empty response — cannot extract JSON")
    
    logger.debug(f"Extracting JSON from response ({len(ai_response)} chars)...")
    
    # ---- Layer 1: Direct parse ----
    parsed = _try_direct_parse(ai_response)
    
    if parsed is None:
        logger.debug("Layer 1 (direct) failed  trying Layer 2 (cleaned)")
        # ---- Layer 2: Cleaned parse ----
        parsed = _try_cleaned_parse(ai_response)
    
    if parsed is None:
        logger.debug("Layer 2 (cleaned) failed  trying Layer 3 (JSON5)")
        # ---- Layer 3: JSON5 parse ----
        parsed = _try_json5_parse(ai_response)
    
    if parsed is None:
        # All layers failed. Raise with the raw response so caller can retry.
        raise ValueError(
            f"All JSON extraction layers failed.\n"
            f"Raw AI response (first 500 chars):\n{ai_response[:500]}"
        )
    
    logger.debug(f"JSON extracted successfully (type: {type(parsed).__name__})")
    
    # ---- Validate and normalize ----
    
    if is_multi_variant:
        # Expecting a list of email dicts
        if isinstance(parsed, list):
            variants = [_validate_single_email(item, customer_id) for item in parsed]
            logger.info(f"[OK] Extracted {len(variants)} email variants")
            return variants
        
        elif isinstance(parsed, dict):
            # AI returned a single dict when we expected an array
            # Wrap it in a list and add a warning
            logger.warning(
                "Expected JSON array for variants but got a single dict — "
                "wrapping in list. Consider retrying."
            )
            return [_validate_single_email(parsed, customer_id)]
        
        else:
            raise ValueError(f"Expected list for variants, got {type(parsed).__name__}")
    
    else:
        # Expecting a single email dict
        if isinstance(parsed, dict):
            validated = _validate_single_email(parsed, customer_id)
            logger.info("[OK] Extracted and validated single email JSON")
            return validated
        
        elif isinstance(parsed, list) and len(parsed) > 0:
            # AI returned an array when we expected single — take the first one
            logger.warning(
                "Expected single dict but got array — using first element"
            )
            return _validate_single_email(parsed[0], customer_id)
        
        else:
            raise ValueError(f"Expected dict for email, got {type(parsed).__name__}")


# =============================================================================
# RETRY CORRECTION PROMPT — Used by email_generator.py for Layer 4 (AI self-fix)
# =============================================================================

def build_correction_prompt(broken_response: str, error_message: str) -> str:
    """
    Builds a prompt asking the AI to fix its own broken JSON output.
    
    This is the "nuclear option" — only used after all 3 extraction layers fail.
    We send the broken response BACK to the AI and ask it to correct itself.
    
    Parameters:
    -----------
    broken_response : str
        The AI's previous, invalid response
    error_message : str
        The JSON parsing error to show the AI
        
    Returns:
    --------
    A corrective user message to send to the AI
    """
    return f"""
Your previous response could not be parsed as valid JSON.

Error: {error_message}

Your previous response was:
{broken_response[:1000]}

Please output ONLY the corrected, valid JSON object.
No explanation. No markdown. No code fences. Raw JSON only.
Start your response with {{ and end with }}.
""".strip()