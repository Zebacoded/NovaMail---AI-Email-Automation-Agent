"""
email_generator.py — Email Generation Orchestrator
==================================================
Connects dataset → prompt_builder → ai_adapter → json_extractor → SMTP/Email sender
"""

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timezone

from backend.ai.ai_adapter import ai_adapter
from backend.ai.prompt_builder import (
    build_welcome_email_prompt,
    build_reengagement_prompt,
    build_variant_test_prompt,
    build_followup_prompt,
    build_rewrite_prompt,
    build_custom_campaign_prompt,
    get_builder,
)
from backend.data.stream_manager import dataset_manager
from backend.config import DEFAULT_VARIANT_COUNT

try:
    from backend.ml.ml_engine import run_ml_predictions, train_ml_models
    _ML_AVAILABLE = True
except ImportError:
    _ML_AVAILABLE = False
    def run_ml_predictions(customer, all_customers=None):
        return {}
    def train_ml_models(customers):
        pass

logger = logging.getLogger(__name__)


# =============================================================================
# SMART CUSTOMER LOOKUP — Never throws 404 during demos
# =============================================================================

async def _get_customer_or_mock(customer_id: Optional[str]) -> Dict[str, Any]:
    import random
    import uuid as _uuid

    clean_id = None
    if customer_id and customer_id.strip().lower() not in ("string", ""):
        clean_id = customer_id.strip()

    if clean_id:
        customer = await dataset_manager.get_by_id(clean_id)
        if customer:
            return customer
        logger.warning(
            f"Customer {clean_id[:8]}... rotated out of live dataset. "
            "Generating a realistic mock profile for seamless demo."
        )
        target_uuid = clean_id
    else:
        random_customers = await dataset_manager.get_random(count=1)
        if random_customers:
            return random_customers[0]
        target_uuid = str(_uuid.uuid4())

    first_names = ["Emma", "Liam", "Sophia", "Noah", "Olivia",
                   "Jackson", "Ava", "Lucas", "Isabella", "Ethan"]
    last_names  = ["Smith", "Jones", "Miller", "Davis", "Garcia",
                   "Rodriguez", "Wilson", "Martinez", "Anderson", "Taylor"]
    interest_pools = [
        ["fitness", "nutrition", "running"],
        ["coding", "open-source", "web design"],
        ["cooking", "baking", "fine dining"],
        ["music", "concerts", "guitar"],
        ["gardening", "sustainability", "plants"],
        ["books", "creative writing", "podcasts"],
        ["travel", "photography", "culture"],
        ["investing", "budgeting", "crypto"],
    ]
    domains = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"]
    segments = ["active", "high_value", "at_risk", "inactive"]

    first  = random.choice(first_names)
    last   = random.choice(last_names)
    domain = random.choice(domains)

    return {
        "id":            target_uuid,
        "first_name":    first,
        "last_name":     last,
        "name":          f"{first} {last}",
        "email":         f"{first.lower()}.{last.lower()}@{domain}",
        "segment":       random.choice(segments),
        "interests":     random.choice(interest_pools),
        "purchase_history": [
            {"date": "2026-05-20", "item": "Starter Package",    "amount": 49.99, "currency": "USD"},
            {"date": "2026-06-15", "item": "Premium Membership", "amount": 19.99, "currency": "USD"},
        ],
        "email_behavior": {
            "open_rate":           round(random.uniform(0.25, 0.65), 2),
            "click_rate":          round(random.uniform(0.05, 0.25), 2),
            "emails_received":     random.randint(5, 40),
            "preferred_send_time": random.choice(["Tuesday 10:00 AM", "Wednesday 2:00 PM", "Thursday 10:00 AM"]),
            "unsubscribed":        False,
            "bounced":             False,
        },
        "account_age_days":   random.randint(30, 400),
        "last_active":        "2026-07-10T14:30:00Z",
        "tags":               ["active", "demo-mock"],
    }


# =============================================================================
# RESULT WRAPPER
# =============================================================================

def _wrap_result(
    email_data: Union[Dict, List[Dict]],
    campaign_type: str,
    customer: Dict,
    generation_time_ms: float,
    sent: bool = False,
    send_result: Optional[Dict] = None,
) -> Dict[str, Any]:
    if isinstance(email_data, list):
        html_content = [_compose_html_email(v, customer) for v in email_data]
    else:
        if "campaign_type" not in email_data:
            email_data["campaign_type"] = campaign_type
        html_content = _compose_html_email(email_data, customer)

    return {
        "success": True,
        "campaign_type": campaign_type,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_time_ms": round(generation_time_ms, 2),
        "customer": {
            "id": customer.get("id"),
            "name": customer.get("name"),
            "email": customer.get("email"),
            "segment": customer.get("segment"),
        },
        "email": email_data,
        "html_content": html_content,
        "sent": sent,
        "send_result": send_result,
    }


# =============================================================================
# CORE GENERATION FUNCTIONS
# =============================================================================

async def generate_welcome_email(
    customer_id: Optional[str] = None,
    send: bool = False,
    to_override: Optional[str] = None,
) -> Dict[str, Any]:
    start = time.time()
    if customer_id:
        customer = await _get_customer_or_mock(customer_id)
    else:
        import random
        new_users = await dataset_manager.get_by_segment("new_signup", limit=50)
        if not new_users:
            new_users = await dataset_manager.get_by_segment("new", limit=50)
        if not new_users:
            new_users = await dataset_manager.get_random(count=1)
        if not new_users:
            raise RuntimeError("Dataset is empty — cannot generate email")
        customer = random.choice(new_users)

    all_customers = await dataset_manager.get_all()
    if all_customers and _ML_AVAILABLE:
        try:
            train_ml_models(all_customers)
        except Exception:
            pass
    ml_predictions = run_ml_predictions(customer, all_customers)

    prompt_data = build_welcome_email_prompt(customer, ml_predictions=ml_predictions)
    email_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000

    send_result = None
    sent = False
    if send:
        send_result = await _send_via_smtp(customer, email_data, to_override=to_override)
        sent = send_result.get("success", False)

    result = _wrap_result(email_data, "welcome", customer, generation_time_ms, sent, send_result)
    result["ml_predictions"] = ml_predictions
    return result


async def generate_reengagement_email(
    customer_id: Optional[str] = None,
    send: bool = False,
    to_override: Optional[str] = None,
) -> Dict[str, Any]:
    start = time.time()
    if customer_id:
        customer = await _get_customer_or_mock(customer_id)
    else:
        import random
        inactive = await dataset_manager.get_by_segment("inactive", limit=100)
        at_risk  = await dataset_manager.get_by_segment("at_risk",  limit=50)
        candidates = inactive + at_risk
        if not candidates:
            candidates = await dataset_manager.get_random(count=1)
        customer = random.choice(candidates)

    all_customers = await dataset_manager.get_all()
    if all_customers and _ML_AVAILABLE:
        try:
            train_ml_models(all_customers)
        except Exception:
            pass
    ml_predictions = run_ml_predictions(customer, all_customers)

    prompt_data = build_reengagement_prompt(customer, ml_predictions=ml_predictions)
    email_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000

    send_result = None
    sent = False
    if send:
        send_result = await _send_via_smtp(customer, email_data, to_override=to_override)
        sent = send_result.get("success", False)

    result = _wrap_result(email_data, "reengagement", customer, generation_time_ms, sent, send_result)
    result["ml_predictions"] = ml_predictions
    return result


async def generate_ab_variants(
    customer_id: Optional[str] = None,
    num_variants: int = DEFAULT_VARIANT_COUNT,
    base_campaign_type: str = "reengagement",
) -> Dict[str, Any]:
    start = time.time()
    customer = await _get_customer_or_mock(customer_id)
    prompt_data = build_variant_test_prompt(
        customer=customer,
        base_campaign_type=base_campaign_type,
        num_variants=num_variants,
    )
    variants_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000
    return _wrap_result(variants_data, "variant_test", customer, generation_time_ms)


async def generate_followup_email(
    customer_id: Optional[str] = None,
    previous_email_subject: str = "Welcome to our platform!",
    outcome: str = "opened_no_click",
    send: bool = False,
    to_override: Optional[str] = None,
) -> Dict[str, Any]:
    start = time.time()
    customer = await _get_customer_or_mock(customer_id)
    all_customers = await dataset_manager.get_all()
    ml_predictions = run_ml_predictions(customer, all_customers)
    prompt_data = build_followup_prompt(
        customer=customer,
        previous_email_subject=previous_email_subject,
        outcome=outcome,
        ml_predictions=ml_predictions,
    )
    email_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000

    send_result = None
    sent = False
    if send:
        send_result = await _send_via_smtp(customer, email_data, to_override=to_override)
        sent = send_result.get("success", False)

    result = _wrap_result(email_data, "followup", customer, generation_time_ms, sent, send_result)
    result["ml_predictions"] = ml_predictions
    return result


async def generate_rewrite(
    original_email: str,
    feedback: str,
    customer_id: Optional[str] = None,
) -> Dict[str, Any]:
    start = time.time()
    customer = await _get_customer_or_mock(customer_id)
    prompt_data = build_rewrite_prompt(
        customer=customer,
        original_email=original_email,
        feedback=feedback,
    )
    email_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000
    return _wrap_result(email_data, "rewrite", customer, generation_time_ms)


async def generate_custom_campaign(
    user_instructions: str,
    customer_id: Optional[str] = None,
    send: bool = False,
    to_override: Optional[str] = None,
) -> Dict[str, Any]:
    start = time.time()
    customer = await _get_customer_or_mock(customer_id)
    all_customers = await dataset_manager.get_all()
    ml_predictions = run_ml_predictions(customer, all_customers)
    prompt_data = build_custom_campaign_prompt(
        customer=customer,
        user_instructions=user_instructions,
        ml_predictions=ml_predictions,
    )
    email_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000

    send_result = None
    sent = False
    if send:
        send_result = await _send_via_smtp(customer, email_data, to_override=to_override)
        sent = send_result.get("success", False)

    result = _wrap_result(email_data, "custom", customer, generation_time_ms, sent, send_result)
    result["ml_predictions"] = ml_predictions
    return result


async def generate_campaign_email(
    campaign_type: str = "welcome",
    customer_id: Optional[str] = None,
    send: bool = False,
    to_override: Optional[str] = None,
    num_variants: int = DEFAULT_VARIANT_COUNT,
    base_campaign_type: str = "reengagement",
    user_instructions: Optional[str] = None,
) -> Dict[str, Any]:
    start = time.time()
    customer = await _get_customer_or_mock(customer_id)
    builder = get_builder(campaign_type)
    if builder is None:
        builder = build_welcome_email_prompt

    all_customers = await dataset_manager.get_all()
    if all_customers and _ML_AVAILABLE:
        try:
            train_ml_models(all_customers)
        except Exception:
            pass
    ml_predictions = run_ml_predictions(customer, all_customers)

    if campaign_type == "variant_test":
        prompt_data = build_variant_test_prompt(customer, base_campaign_type, num_variants)
    elif campaign_type == "custom" and user_instructions:
        prompt_data = build_custom_campaign_prompt(customer, user_instructions, ml_predictions=ml_predictions)
    else:
        try:
            prompt_data = builder(customer, ml_predictions=ml_predictions)
        except TypeError:
            prompt_data = builder(customer)

    email_data = await ai_adapter.generate_email(prompt_data)
    generation_time_ms = (time.time() - start) * 1000

    send_result = None
    sent = False
    if send and not prompt_data.get("is_multi_variant", False):
        send_result = await _send_via_smtp(customer, email_data, to_override=to_override)
        sent = send_result.get("success", False)

    result = _wrap_result(email_data, campaign_type, customer, generation_time_ms, sent, send_result)
    result["ml_predictions"] = ml_predictions
    return result


async def generate_batch_campaign(
    customer_ids: List[str],
    campaign_type: str = "welcome",
    send: bool = False,
) -> List[Dict[str, Any]]:
    tasks = [
        generate_campaign_email(campaign_type=campaign_type, customer_id=cid, send=send)
        for cid in customer_ids
    ]
    return await asyncio.gather(*tasks)


# =============================================================================
# SMTP EMAIL DELIVERY ENGINE
# =============================================================================

async def _send_via_smtp(
    customer: Dict[str, Any],
    email_data: Dict[str, Any],
    to_override: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sends an email using standard SMTP (smtplib / email.mime).
    Works with Gmail, Outlook, SendGrid SMTP Relay, Amazon SES, Mailtrap, etc.
    """
    import asyncio
    import smtplib
    import uuid
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    from backend.config import (
        EMAIL_STUB_MODE,
        EMAIL_SERVICE,
        SMTP_HOST,
        SMTP_PORT,
        SMTP_USER,
        SMTP_PASSWORD,
        SMTP_USE_TLS,
        SENDGRID_API_KEY,
        FROM_EMAIL,
        FROM_NAME,
    )

    recipient_email = to_override if to_override else customer.get("email", "")
    recipient_name  = customer.get("name", "Valued Customer")

    if EMAIL_STUB_MODE or (EMAIL_SERVICE == "smtp" and (not SMTP_USER or not SMTP_PASSWORD)):
        logger.info(
            f"[STUB/SIMULATION] Would send '{email_data.get('subject_line')}' "
            f"via SMTP ({SMTP_HOST}) to {recipient_email}"
        )
        return {
            "success": True,
            "message_id": f"smtp-stub-{customer.get('id', 'unknown')[:8]}",
            "status_code": 200,
            "error": None,
            "stub_mode": True,
            "note": "Email simulated. Set EMAIL_STUB_MODE=false and provide SMTP_USER & SMTP_PASSWORD in .env to send real emails.",
        }

    if EMAIL_SERVICE == "smtp":
        try:
            body = email_data.get("body", {})
            html_body = _compose_html_email(email_data, customer)
            plain_text = (
                f"{body.get('greeting', '')}\n\n"
                f"{body.get('opening', '')}\n\n"
                f"{body.get('main_content', '')}\n\n"
                f"{body.get('call_to_action', '')} -> {body.get('cta_url', '')}\n\n"
                f"{body.get('closing', '')}"
            )

            msg = MIMEMultipart("alternative")
            sender_addr = FROM_EMAIL or SMTP_USER
            msg["From"] = f"{FROM_NAME} <{sender_addr}>"
            msg["To"] = f"{recipient_name} <{recipient_email}>"
            msg["Subject"] = email_data.get("subject_line", "Campaign Message")

            part1 = MIMEText(plain_text, "plain", "utf-8")
            part2 = MIMEText(html_body, "html", "utf-8")
            msg.attach(part1)
            msg.attach(part2)

            def _smtp_send():
                with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
                    if SMTP_USE_TLS:
                        server.starttls()
                    server.login(SMTP_USER, SMTP_PASSWORD)
                    server.sendmail(sender_addr, [recipient_email], msg.as_string())

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, _smtp_send)

            msg_id = f"smtp-{uuid.uuid4().hex[:12]}"
            logger.info(f"[OK] Email sent via SMTP ({SMTP_HOST}) to {recipient_email}")
            return {
                "success": True,
                "message_id": msg_id,
                "status_code": 200,
                "error": None,
                "stub_mode": False,
            }

        except Exception as e:
            logger.error(f"SMTP send failed: {e}")
            return {
                "success": False,
                "message_id": None,
                "status_code": 500,
                "error": f"SMTP Error: {str(e)}",
            }

    # Fallback SendGrid if explicitly selected
    try:
        import sendgrid
        from sendgrid.helpers.mail import Mail, Email, To, Content, HtmlContent
    except ImportError:
        return {
            "success": False,
            "error": "sendgrid package not installed.",
            "message_id": None,
            "status_code": None,
        }

    body = email_data.get("body", {})
    html_body = _compose_html_email(email_data, customer)
    plain_text = (
        f"{body.get('greeting', '')}\n\n"
        f"{body.get('opening', '')}\n\n"
        f"{body.get('main_content', '')}\n\n"
        f"{body.get('call_to_action', '')} -> {body.get('cta_url', '')}\n\n"
        f"{body.get('closing', '')}"
    )

    message = Mail(
        from_email=Email(FROM_EMAIL, FROM_NAME),
        to_emails=To(recipient_email, recipient_name),
        subject=email_data.get("subject_line", "Hello from us"),
        plain_text_content=Content("text/plain", plain_text),
        html_content=HtmlContent(html_body),
    )

    loop = asyncio.get_event_loop()
    try:
        sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
        response = await loop.run_in_executor(None, lambda: sg.send(message))

        if response.status_code == 202:
            logger.info(f"[OK] Email sent via SendGrid to {recipient_email}")
            return {
                "success": True,
                "message_id": response.headers.get("X-Message-Id", ""),
                "status_code": response.status_code,
                "error": None,
                "stub_mode": False,
            }
        else:
            return {
                "success": False,
                "message_id": None,
                "status_code": response.status_code,
                "error": f"SendGrid status {response.status_code}",
            }
    except Exception as e:
        logger.error(f"SendGrid send failed: {e}")
        return {
            "success": False,
            "message_id": None,
            "status_code": None,
            "error": str(e),
        }

_send_via_sendgrid = _send_via_smtp  # Alias for backward compatibility


# =============================================================================
# HTML EMAIL MARKUP COMPOSER
# =============================================================================

def _compose_html_email(email_data: Dict, customer: Dict) -> str:
    body         = email_data.get("body", {})
    preview_txt  = email_data.get("preview_text", "")
    campaign_type = email_data.get("campaign_type", "welcome")
    cta_text     = body.get("call_to_action", "Learn More")
    cta_url      = body.get("cta_url", "https://example.com/start")
    main_content = body.get("main_content", "").replace("\n\n", "</p><p>").replace("\n", "<br>")
    metadata     = email_data.get("metadata", {})

    campaign_themes = {
        "welcome": {
            "gradient": "linear-gradient(135deg,#0ea5e9,#6366f1)",
            "accent":   "#6366f1",
            "badge_bg": "#e0e7ff",
            "badge_txt": "#4338ca",
            "banner_label": "NEW MEMBER",
            "banner_title": f"Welcome to the Family, {customer.get('first_name', 'there')}!",
        },
        "reengagement": {
            "gradient": "linear-gradient(135deg,#f59e0b,#ef4444)",
            "accent":   "#ef4444",
            "badge_bg": "#fef9c3",
            "badge_txt": "#92400e",
            "banner_label": "WE MISS YOU",
            "banner_title": "We Saved Something Special for You",
        },
        "followup": {
            "gradient": "linear-gradient(135deg,#10b981,#0ea5e9)",
            "accent":   "#10b981",
            "badge_bg": "#d1fae5",
            "badge_txt": "#065f46",
            "banner_label": "FOLLOWING UP",
            "banner_title": "Just Checking In",
        },
        "rewrite": {
            "gradient": "linear-gradient(135deg,#8b5cf6,#ec4899)",
            "accent":   "#8b5cf6",
            "badge_bg": "#ede9fe",
            "badge_txt": "#5b21b6",
            "banner_label": "REWRITTEN",
            "banner_title": "Enhanced Email Version",
        },
        "custom": {
            "gradient": "linear-gradient(135deg,#14b8a6,#6366f1)",
            "accent":   "#14b8a6",
            "badge_bg": "#ccfbf1",
            "badge_txt": "#115e59",
            "banner_label": "CUSTOM CAMPAIGN",
            "banner_title": "A Personal Message for You",
        },
        "variant_test": {
            "gradient": "linear-gradient(135deg,#f97316,#8b5cf6)",
            "accent":   "#f97316",
            "badge_bg": "#ffedd5",
            "badge_txt": "#9a3412",
            "banner_label": "A/B TEST VARIANT",
            "banner_title": "Optimized Email Experience",
        },
        "cold_outreach": {
            "gradient": "linear-gradient(135deg,#4f46e5,#06b6d4)",
            "accent":   "#4f46e5",
            "badge_bg": "#e0e7ff",
            "badge_txt": "#4338ca",
            "banner_label": "COLD OUTREACH",
            "banner_title": "Personalized Outreach Proposal",
        },
        "newsletter": {
            "gradient": "linear-gradient(135deg,#10b981,#3b82f6)",
            "accent":   "#10b981",
            "badge_bg": "#d1fae5",
            "badge_txt": "#065f46",
            "banner_label": "WEEKLY NEWSLETTER",
            "banner_title": "Your Interest Insights & Updates",
        },
        "product_launch": {
            "gradient": "linear-gradient(135deg,#ec4899,#f43f5e)",
            "accent":   "#ec4899",
            "badge_bg": "#fce7f3",
            "badge_txt": "#be185d",
            "banner_label": "NEW PRODUCT RELEASE",
            "banner_title": "Introducing Our Latest Innovation",
        },
        "sales_pitch": {
            "gradient": "linear-gradient(135deg,#f59e0b,#ea580c)",
            "accent":   "#ea580c",
            "badge_bg": "#fef3c7",
            "badge_txt": "#d97706",
            "banner_label": "EXCLUSIVE OFFER",
            "banner_title": "Unlock Your Custom Discount Inside",
        },
    }
    theme = campaign_themes.get(campaign_type, campaign_themes["welcome"])
    gradient  = theme["gradient"]
    accent    = theme["accent"]
    badge_bg  = theme["badge_bg"]
    badge_txt = theme["badge_txt"]
    banner_label = theme["banner_label"]
    banner_title = theme["banner_title"]

    attachments = email_data.get("attachments", [])
    attachments_html = ""
    if attachments:
        cards = []
        for a in attachments:
            a_type = a.get("type", "link").lower()
            title = a.get("title", "Resource Attachment")
            url = a.get("url", "https://example.com")
            thumb = a.get("thumbnail_url")

            if a_type == "image" and not thumb:
                thumb = "https://images.unsplash.com/photo-1460925895917-afdab827c52f?auto=format&fit=crop&w=600&q=80"
            elif a_type == "video" and not thumb:
                thumb = "https://images.unsplash.com/photo-1611162617213-7d7a39e9b1d7?auto=format&fit=crop&w=600&q=80"

            if a_type == "pdf":
                cards.append(f"""
                <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:14px;border:1px solid #e2e8f0;border-radius:10px;background-color:#f8fafc;padding:12px 16px;">
                  <tr>
                    <td width="36" style="font-size:24px;text-align:center;line-height:1;color:#ef4444;vertical-align:middle;">📕</td>
                    <td style="padding-left:12px;vertical-align:middle;">
                      <div style="font-size:14px;font-weight:700;color:#0f172a;margin-bottom:2px;">{title}</div>
                      <div style="font-size:11px;color:#64748b;">PDF Document • Direct Download</div>
                    </td>
                    <td align="right" style="vertical-align:middle;">
                      <a href="{url}" style="font-size:12px;font-weight:700;color:#ffffff;background:{gradient};text-decoration:none;padding:8px 14px;border-radius:6px;display:inline-block;">Download</a>
                    </td>
                  </tr>
                </table>
                """)
            elif a_type == "video":
                thumb_block = ""
                if thumb:
                    thumb_block = f"""
                    <tr>
                      <td style="position:relative;background:#000000;">
                        <a href="{url}" style="display:block;text-align:center;">
                          <img src="{thumb}" width="100%" style="display:block;opacity:0.85;border-bottom:1px solid #e2e8f0;max-height:180px;object-fit:cover;" alt="{title}" />
                          <div style="position:absolute;top:50%;left:50%;margin-top:-22px;margin-left:-22px;width:44px;height:44px;background:#ef4444;border-radius:50%;text-align:center;line-height:44px;color:#ffffff;font-size:18px;font-weight:bold;">▶</div>
                        </a>
                      </td>
                    </tr>
                    """
                cards.append(f"""
                <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:14px;border:1px solid #e2e8f0;border-radius:10px;background-color:#f8fafc;overflow:hidden;">
                  {thumb_block}
                  <tr>
                    <td style="padding:12px 16px;">
                      <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                          <td style="vertical-align:middle;">
                            <div style="font-size:14px;font-weight:700;color:#0f172a;margin-bottom:2px;">🎬 {title}</div>
                            <div style="font-size:11px;color:#64748b;">Video Walkthrough • Watch Demo</div>
                          </td>
                          <td align="right" style="vertical-align:middle;">
                            <a href="{url}" style="font-size:12px;font-weight:700;color:#ffffff;background:{gradient};text-decoration:none;padding:8px 14px;border-radius:6px;display:inline-block;">Watch</a>
                          </td>
                        </tr>
                      </table>
                    </td>
                  </tr>
                </table>
                """)
            elif a_type == "image":
                img_src = thumb if thumb else url
                cards.append(f"""
                <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:14px;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;background-color:#ffffff;">
                  <tr>
                    <td>
                      <a href="{url}" style="display:block;">
                        <img src="{img_src}" width="100%" style="display:block;max-height:220px;object-fit:cover;" alt="{title}" />
                      </a>
                    </td>
                  </tr>
                  <tr>
                    <td style="padding:10px 14px;background-color:#f8fafc;border-top:1px solid #e2e8f0;">
                      <div style="font-size:13px;font-weight:600;color:#475569;text-align:center;">📷 {title}</div>
                    </td>
                  </tr>
                </table>
                """)
            else:
                cards.append(f"""
                <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:10px;border:1px solid #e2e8f0;border-radius:10px;background-color:#f8fafc;padding:12px 16px;">
                  <tr>
                    <td width="28" style="font-size:20px;text-align:center;vertical-align:middle;">🔗</td>
                    <td style="padding-left:12px;vertical-align:middle;">
                      <div style="margin-bottom:2px;"><a href="{url}" style="font-size:14px;font-weight:700;color:{accent};text-decoration:none;">{title}</a></div>
                      <div style="font-size:11px;color:#64748b;">Useful Link • Visit Web Resource</div>
                    </td>
                  </tr>
                </table>
                """)

        cards_html = "".join(cards)
        attachments_html = f"""
        <table width="100%" cellpadding="0" cellspacing="0" role="presentation" style="margin-top:8px;margin-bottom:24px;">
          <tr>
            <td>
              <div style="font-size:11px;font-weight:700;letter-spacing:1.5px;color:#94a3b8;text-transform:uppercase;margin-bottom:12px;border-bottom:1px solid #f1f5f9;padding-bottom:6px;">
                Campaign Attachments
              </div>
              {cards_html}
            </td>
          </tr>
        </table>
        """

    send_time = metadata.get("recommended_send_time", "")
    open_boost = metadata.get("estimated_open_rate_boost", "")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{email_data.get('subject_line', '')}</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased;">
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;">
    {preview_txt}&nbsp;&#847;&nbsp;&#847;&nbsp;&#847;
  </div>
  <table width="100%" cellpadding="0" cellspacing="0" role="presentation" style="background-color:#f1f5f9;padding:40px 20px;">
    <tr>
      <td align="center">
        <table width="600" cellpadding="0" cellspacing="0" role="presentation" style="background-color:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);border:1px solid #e2e8f0;max-width:600px;">
          <tr>
            <td style="background:{gradient};padding:48px 40px 40px 40px;">
              <table width="100%" cellpadding="0" cellspacing="0" role="presentation">
                <tr>
                  <td>
                    <table cellpadding="0" cellspacing="0" role="presentation" style="margin-bottom:16px;">
                      <tr>
                        <td style="background:rgba(255,255,255,0.2);border-radius:100px;padding:5px 14px;">
                          <span style="font-size:10px;font-weight:800;letter-spacing:2px;color:#ffffff;text-transform:uppercase;">
                            {banner_label}
                          </span>
                        </td>
                      </tr>
                    </table>
                    <h1 style="margin:0 0 8px 0;font-size:28px;font-weight:800;color:#ffffff;line-height:1.2;letter-spacing:-0.5px;">
                      {banner_title}
                    </h1>
                    <p style="margin:0;font-size:14px;color:rgba(255,255,255,0.85);line-height:1.5;">
                      {preview_txt[:80] + '...' if len(preview_txt) > 80 else preview_txt}
                    </p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="padding:20px 40px;border-bottom:1px solid #f1f5f9;">
              <table width="100%" cellpadding="0" cellspacing="0" role="presentation">
                <tr>
                  <td>
                    <span style="font-size:13px;font-weight:700;letter-spacing:1px;color:{accent};text-transform:uppercase;">
                      AI Campaign Agent
                    </span>
                  </td>
                  <td align="right">
                    <span style="font-size:12px;color:#94a3b8;">
                      {datetime.now(timezone.utc).strftime('%B %d, %Y')}
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="padding:32px 40px 8px 40px;">
              <h2 style="margin:0 0 20px 0;font-size:20px;color:#0f172a;font-weight:700;line-height:1.35;letter-spacing:-0.3px;">
                {email_data.get('subject_line', 'Important Update')}
              </h2>
              <p style="margin:0 0 16px 0;font-size:16px;color:#1e293b;font-weight:600;line-height:1.5;">
                {body.get('greeting', 'Hi there,')}
              </p>
              <p style="margin:0 0 18px 0;font-size:15px;color:#475569;line-height:1.75;">
                {body.get('opening', '')}
              </p>
              <p style="margin:0 0 28px 0;font-size:15px;color:#475569;line-height:1.75;">
                {main_content}
              </p>
              <table cellpadding="0" cellspacing="0" role="presentation" style="margin:8px 0 32px 0;">
                <tr>
                  <td style="border-radius:10px;background:{gradient};" align="center">
                    <a href="{cta_url}" style="display:inline-block;padding:16px 36px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none;border-radius:10px;">
                      {cta_text}
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td style="padding:0 40px 28px 40px;">
              <p style="margin:0;font-size:14px;color:#64748b;line-height:1.7;font-style:italic;">
                {body.get('closing', 'Warm regards,<br>The Team')}
              </p>
            </td>
          </tr>
          {attachments_html}
          <tr>
            <td style="background-color:#f8fafc;border-top:1px solid #e2e8f0;padding:28px 40px;text-align:center;">
              <p style="margin:0 0 16px 0;font-size:12px;color:#94a3b8;">
                <a href="#" style="color:{accent};text-decoration:none;font-weight:600;margin:0 8px;">Website</a>&nbsp;•&nbsp;
                <a href="#" style="color:{accent};text-decoration:none;font-weight:600;margin:0 8px;">Support</a>&nbsp;•&nbsp;
                <a href="#" style="color:{accent};text-decoration:none;font-weight:600;margin:0 8px;">Privacy</a>
              </p>
              <p style="margin:0;font-size:11px;color:#94a3b8;line-height:1.6;">
                You are receiving this based on your profile interests.<br>
                &copy; {datetime.now(timezone.utc).year} AI Campaign Agent. All rights reserved.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>""".strip()
