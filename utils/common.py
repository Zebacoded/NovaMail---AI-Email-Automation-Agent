import streamlit as st
import pandas as pd
from datetime import datetime, date
 
from backend import database

def page_header(title):
    st.caption("AI EMAIL AUTOMATION AGENT")
 
def init_store():
    database.init_database()
 
    if "activity_log" not in st.session_state:
        st.session_state.activity_log = []
 
def log_activity(event_type, detail=""):
    init_store()
    st.session_state.activity_log.append({
        "time": datetime.now(),
        "type": event_type,
        "detail": detail,
    })
 
 
def add_contact(name, email, company, status):
    database.add_contact(name, email, status=status.lower(), notes=company)
 
 
def get_contacts():
    rows = database.get_contacts()
    return [
        {
            "id": r["id"],
            "Name": r["name"],
            "Email": r["email"],
            "Company": r["notes"],
            "Status": r["status"].capitalize(),
            "Added": datetime.fromisoformat(r["created_at"]),
        }
        for r in rows
    ]
 
 
def delete_contact(contact_id):
    database.delete_contact(contact_id)
 
 
def delete_campaign(campaign_id):
    database.delete_campaign(campaign_id)
 
 
def total_contacts():
    return database.contact_count()
 
 
def active_contacts():
    return len(database.get_contacts("active"))
 
 
def add_campaign(campaign_name, audience, goal, tone, status, subject, body):
    campaign_id = database.create_campaign(campaign_name, goal, tone, audience)
    database.set_campaign_status(campaign_id, status.lower())
 
    if status.lower() != "draft":
        segment = "active" if audience == "Active Contacts Only" else "ALL"
        contacts = database.get_contacts(segment)
        for c in contacts:
            database.add_campaign_email(campaign_id, c["id"], "A", subject, body)
 
    return campaign_id
 
 
def get_campaigns():
    rows = database.get_campaigns()
    records = []
    for r in rows:
        stats = database.campaign_status(r["id"])
        sent = stats["sent"]
        records.append({
            "id": r["id"],
            "Campaign": r["name"],
            "Audience": r["segment"],
            "Status": r["status"].capitalize(),
            "Emails": stats["total"],
            "Open Rate": round(stats["opened"] / sent * 100, 1) if sent else None,
            "Click Rate": round(stats["clicked"] / sent * 100, 1) if sent else None,
            "Created": datetime.fromisoformat(r["created_at"]),
        })
    return records
 
 
def total_campaigns():
    return database.campaign_count()
 
 
def total_emails_sent():
    return database.overall_stats()["total_sent"]
 
 
def emails_sent_today():
    today = date.today().isoformat()
    return sum(
        c["Emails"] for c in get_campaigns()
        if c["Created"].date().isoformat() == today
    )
 
 
def campaigns_created_today():
    today = date.today().isoformat()
    return sum(
        1 for c in get_campaigns()
        if c["Created"].date().isoformat() == today
    )
 
 
def contacts_added_today():
    today = date.today().isoformat()
    return sum(
        1 for c in get_contacts()
        if c["Added"].date().isoformat() == today
    )
 
 
def numeric_open_rates():
    return [c["Open Rate"] for c in get_campaigns() if isinstance(c["Open Rate"], (int, float))]
 
 
def numeric_click_rates():
    return [c["Click Rate"] for c in get_campaigns() if isinstance(c["Click Rate"], (int, float))]
 
 
def average_open_rate():
    rates = numeric_open_rates()
    return round(sum(rates) / len(rates), 1) if rates else None
 
 
def average_click_rate():
    rates = numeric_click_rates()
    return round(sum(rates) / len(rates), 1) if rates else None
 
 
def status_counts():
    counts = {}
    for c in get_campaigns():
        counts[c["Status"]] = counts.get(c["Status"], 0) + 1
    return counts
 
 
def run_async(coro):
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()
 
 
def _fallback_template_email(campaign_name, audience, goal, topic, tone):
    tone_openers = {
        "Professional": "Dear Valued Customer,",
        "Friendly": "Hey there!",
        "Marketing": "Don't miss out!",
        "Personal": "Hi,",
    }
    subject = f"{campaign_name}: {topic.split('.')[0][:60]}"
    body = (
        f"{tone_openers.get(tone, 'Hello,')}\n\n"
        f"{topic.strip()}\n\n"
        f"This message is part of our '{goal}' campaign, "
        f"reaching out to {audience.lower()}.\n\n"
        f"Thanks for being part of our community."
    )
    return subject, body, False
 
 
def generate_ai_email(campaign_name, audience, goal, topic, tone):
    try:
        from backend.config import GEMINI_API_KEY, GROQ_API_KEY
        from backend.ai.ai_adapter import ai_adapter
        from backend.ai.prompt_builder import build_simple_campaign_prompt
 
        has_real_provider = bool(GEMINI_API_KEY or GROQ_API_KEY)
        if not has_real_provider:
            return _fallback_template_email(campaign_name, audience, goal, topic, tone)
 
        user_instructions = (
            f"Email type/goal: {goal}\n"
            f"Tone: {tone}\n\n"
            f"What the email should say:\n{topic.strip()}\n\n"
            f"(Internal reference only, do not mention this in the email unless it is naturally part of the content: campaign name \"{campaign_name}\", audience \"{audience}\")"
        )
 
        prompt_data = build_simple_campaign_prompt(user_instructions)
        email = run_async(ai_adapter.generate_email(prompt_data))
 
        body_parts = email.get("body", {})
        subject = email.get("subject_line") or campaign_name
        body_text = "\n\n".join(
            part for part in [
                body_parts.get("greeting", ""),
                body_parts.get("opening", ""),
                body_parts.get("main_content", ""),
                f"{body_parts.get('call_to_action', '')} -> {body_parts.get('cta_url', '')}"
                if body_parts.get("call_to_action") else "",
                body_parts.get("closing", ""),
            ] if part
        )
        return subject, body_text, has_real_provider
 
    except Exception:
        return _fallback_template_email(campaign_name, audience, goal, topic, tone)
 
 
def process_due_campaigns():
    due = database.get_due_emails()
    sent = 0
    failed = 0
    touched = set()
    for e in due:
        result = send_real_email(e["contact_email"], e["subject"] or "Update from us", e["body"] or "")
        if result.get("success"):
            database.mark_sent(e["id"])
            sent += 1
        else:
            database.mark_failed(e["id"], result.get("message", ""))
            failed += 1
        touched.add(e["campaign_id"])
 
    for campaign_id in touched:
        stats = database.campaign_status(campaign_id)
        if stats["pending"] > 0:
            database.set_campaign_status(campaign_id, "running")
        elif stats["sent"] == 0:
            database.set_campaign_status(campaign_id, "failed")
        else:
            database.set_campaign_status(campaign_id, "completed")
 
    return {"total": len(due), "sent": sent, "failed": failed}
 
 
def send_real_email(recipient_email, subject, body_text):
    try:
        from src.services.email_service import EmailService
    except Exception as e:
        return {"success": False, "message": f"Email service unavailable: {e}"}
 
    try:
        service = EmailService()
    except Exception as e:
        return {"success": False, "message": str(e)}
 
    html_body = f"<html><body><p>{body_text.replace(chr(10), '<br>')}</p></body></html>"
    return service.send(recipient_email, subject, html_body)