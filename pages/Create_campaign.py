import streamlit as st
from utils.common import (
    init_store, log_activity, add_campaign,
    total_contacts, active_contacts, average_open_rate, total_campaigns,
    generate_ai_email, send_real_email
)
from utils.theme import apply_theme
 
 
st.set_page_config(
    page_title="Create Campaign",
    layout="wide"
)
 
init_store()
apply_theme("Create_campaign")
 
 
# ==========================
# HERO
# ==========================
 
st.markdown(
"""
<div class="hero-card">
 
<div class="hero-title">
Create AI Email Campaign
</div>
 
<div class="hero-sub">
Generate smart email campaigns using AI. Define your audience, create engaging content and prepare campaigns faster.
</div>
 
</div>
""",
unsafe_allow_html=True
)
 
 
if total_contacts() == 0:
    st.warning("You don't have any contacts yet. Add contacts on the Contacts page so campaigns have a real audience to reach.")
 
 
# ==========================
# CAMPAIGN FORM
# ==========================
 
 
left,right = st.columns([1.5,1])
 
 
with left:
 
 
    st.subheader("Campaign Details")
 
 
    campaign_name = st.text_input(
        "Campaign Name",
        placeholder="Example: Summer Sale Promotion"
    )
 
 
    audience = st.selectbox(
        "Select Audience",
        [
            "All Contacts",
            "Active Contacts Only",
        ]
    )
 
 
    goal = st.selectbox(
        "Campaign Goal",
        [
            "Product Promotion",
            "Newsletter",
            "Customer Engagement",
            "Feedback Collection"
        ]
    )
 
 
    topic = st.text_area(
        "Email Topic",
        placeholder="Describe what your email should be about..."
    )
 
 
    tone = st.selectbox(
        "Email Tone",
        [
            "Professional",
            "Friendly",
            "Marketing",
            "Personal"
        ]
    )
 
 
    # Reach is computed from the contacts the user actually added,
    # filtered by the audience they picked - not a fixed number.
    if audience == "Active Contacts Only":
        reach = active_contacts()
    else:
        reach = total_contacts()
 
 
    if st.button(
        "Generate AI Email",
        use_container_width=True
    ):
 
        if campaign_name and topic:
 
            with st.spinner("Asking the AI to write your campaign..."):
                subject, body, was_ai = generate_ai_email(
                    campaign_name=campaign_name,
                    audience=audience,
                    goal=goal,
                    topic=topic,
                    tone=tone,
                )
 
            st.session_state["preview_subject"] = subject
            st.session_state["preview_body"] = body
            st.session_state["preview_was_ai"] = was_ai
 
            if was_ai:
                st.success("AI email generated (Gemini/Groq).")
            else:
                st.info(
                    "Generated from a template — no AI provider is configured. "
                    "Add GEMINI_API_KEY or GROQ_API_KEY to backend/.env for real AI writing."
                )
 
        else:
 
            st.warning("Enter a campaign name and email topic first.")
 
 
with right:
 
    subject = st.session_state.get("preview_subject")
    body = st.session_state.get("preview_body")
    was_ai = st.session_state.get("preview_was_ai", False)
 
    if subject and body:
 
        body_html = body.replace("\n", "<br>")
        badge = "AI-generated" if was_ai else "Template-generated"
 
        st.markdown(
        f"""
        <div class="card">
 
        <h3>
        Email Preview <span style="font-size:12px;opacity:.7;">({badge})</span>
        </h3>
 
        <hr>
 
        <b>Subject:</b>
 
        <p>
        {subject}
        </p>
 
        <b>Email Body:</b>
 
        <p>
        {body_html}
        </p>
 
        </div>
        """,
        unsafe_allow_html=True
        )
 
    else:
 
        st.markdown(
        """
        <div class="card">
 
        <h3>
        Email Preview
        </h3>
 
        <hr>
 
        Fill in the campaign details and click <b>Generate AI Email</b>
        to see a real preview based on what you entered.
 
        </div>
        """,
        unsafe_allow_html=True
        )
 
 
 
st.markdown("<br>",unsafe_allow_html=True)
 
 
 
# ==========================
# CAMPAIGN SETTINGS
# ==========================
 
 
st.subheader("Campaign Settings")
 
 
c1,c2,c3 = st.columns(3)
 
 
with c1:
 
    st.metric(
        "Estimated Reach",
        f"{reach:,} Contacts"
    )
 
 
with c2:
 
    avg_open = average_open_rate()
 
    st.metric(
        "Historical Avg. Open Rate",
        f"{avg_open}%" if avg_open is not None else "No data yet"
    )
 
 
with c3:
 
    st.metric(
        "Campaigns Sent So Far",
        total_campaigns()
    )
 
 
 
st.markdown("<br>",unsafe_allow_html=True)
 
 
 
# ==========================
# ACTIONS
# ==========================
 
 
a,b = st.columns(2)
 
 
with a:
 
    if st.button(
        "Schedule Campaign",
        use_container_width=True
    ):
 
        if campaign_name and topic:
 
            add_campaign(
                campaign_name, audience, goal, tone, "Scheduled",
                st.session_state.get("preview_subject", ""),
                st.session_state.get("preview_body", ""),
            )
 
            log_activity("campaign_scheduled", campaign_name)
 
            st.success("Campaign scheduled successfully!")
 
        else:
 
            st.warning("Enter a campaign name and email topic first.")
 
 
with b:
 
    if st.button(
        "Save Draft",
        use_container_width=True
    ):
 
        if campaign_name:
 
            add_campaign(campaign_name, audience, goal, tone, "Draft", "", "")
 
            log_activity("campaign_draft_saved", campaign_name)
 
            st.info("Campaign saved as draft.")
 
        else:
 
            st.warning("Enter a campaign name first.")
 
 
 
st.markdown("<br>",unsafe_allow_html=True)
 
 
# ==========================
# REAL SEND (SMTP)
# ==========================
 
st.subheader("Send a Real Test Email")
st.caption("Sends the generated preview above via SMTP, using the credentials configured in config/.env "
           "(src/services/email_service.py).")
 
send_col, btn_col = st.columns([2, 1])
 
with send_col:
    test_recipient = st.text_input(
        "Recipient Email",
        placeholder="you@example.com",
        key="cc_test_recipient",
    )
 
with btn_col:
    st.markdown("<br>", unsafe_allow_html=True)
    send_clicked = st.button("Send Now", use_container_width=True, key="cc_send_now")
 
if send_clicked:
    preview_subject = st.session_state.get("preview_subject")
    preview_body = st.session_state.get("preview_body")
 
    if not (preview_subject and preview_body):
        st.warning("Generate an email above first.")
    elif not test_recipient:
        st.warning("Enter a recipient email address.")
    else:
        with st.spinner(f"Sending to {test_recipient}..."):
            result = send_real_email(test_recipient, preview_subject, preview_body)
 
        if result.get("success"):
            st.success(f"{result.get('message')}")
            log_activity("test_email_sent", test_recipient)
        else:
            st.error(f"{result.get('message')}")
 
 
st.markdown("<br>",unsafe_allow_html=True)
 
 
 
st.markdown(
"""
<div class="card" style="text-align:center">
 
AI Email Campaign Automation Agent 
 
</div>
""",
unsafe_allow_html=True
)