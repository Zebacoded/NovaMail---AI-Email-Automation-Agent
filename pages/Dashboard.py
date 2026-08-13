import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta

from utils.common import (
    init_store, total_contacts, active_contacts,
    total_campaigns, total_emails_sent, emails_sent_today,
    contacts_added_today, campaigns_created_today, average_open_rate,
    status_counts, get_campaigns
)
from utils.theme import apply_theme


st.set_page_config(
    page_title="Dashboard",
    layout="wide"
)

init_store()
apply_theme("Dashboard")


# ==========================
# HERO
# ==========================

st.markdown(
"""
<div class="hero-card">

<div class="hero-title">
AI Campaign Intelligence Dashboard
</div>

<div class="hero-sub">
Monitor email campaigns, analyze performance and manage your AI-powered marketing workflow from one place.
</div>

</div>
""",
unsafe_allow_html=True
)


# ==========================
# KPI CARDS (real data)
# ==========================

col1,col2,col3,col4 = st.columns(4)


metrics = [
    ("Total Contacts", total_contacts(), f"+{contacts_added_today()} today"),
    ("Campaigns", total_campaigns(), f"+{campaigns_created_today()} today"),
    ("Emails Sent", f"{total_emails_sent():,}", f"+{emails_sent_today()} today"),
    ("Avg. Open Rate", f"{average_open_rate()}%" if average_open_rate() is not None else "No data yet", ""),
]


for col,data in zip(
    [col1,col2,col3,col4],
    metrics
):

    with col:

        st.markdown(
        f"""
        <div class="metric-card">

        <div class="metric-title">
        {data[0]}
        </div>

        <div class="metric-value">
        {data[1]}
        </div>

        <div class="metric-growth">
        {data[2]}
        </div>

        </div>
        """,
        unsafe_allow_html=True
        )


st.markdown("<br>",unsafe_allow_html=True)


# ==========================
# CHARTS (built from real campaigns)
# ==========================

campaigns_df = pd.DataFrame(get_campaigns())

left,right = st.columns([2,1])

with left:

    if not campaigns_df.empty:

        monthly = campaigns_df.copy()
        monthly["Month"] = monthly["Created"].dt.strftime("%b %Y")
        monthly = monthly.groupby("Month", sort=False)["Emails"].sum().reset_index()

        chart = px.line(
            monthly,
            x="Month",
            y="Emails",
            markers=True
        )

        chart.update_traces(line_width=4, marker_size=9)

        chart.update_layout(
            title="Emails Sent by Month",
            height=380,
            paper_bgcolor="#1E293B",
            plot_bgcolor="#1E293B",
            font_color="#F8FAFC",
            margin=dict(l=20, r=20, t=50, b=20)
        )

        st.plotly_chart(chart, use_container_width=True)

    else:

        st.info("No campaigns yet. Create one to see monthly email volume here.")


with right:

    counts = status_counts()

    if counts:

        status_df = pd.DataFrame(
            {"Status": list(counts.keys()), "Count": list(counts.values())}
        )

        pie = px.pie(
            status_df,
            names="Status",
            values="Count",
            hole=0.65
        )

        pie.update_layout(
            title="Campaign Status Breakdown",
            height=380,
            paper_bgcolor="#1E293B",
            font_color="#F8FAFC",
            margin=dict(l=20, r=20, t=50, b=20)
        )

        st.plotly_chart(pie, use_container_width=True)

    else:

        st.info("No campaigns yet.")


st.markdown("<br>",unsafe_allow_html=True)

# ==========================
# RECENT CAMPAIGNS
# ==========================

st.subheader("Recent Campaigns")

if not campaigns_df.empty:

    recent = campaigns_df.sort_values("Created", ascending=False).head(5).copy()
    recent["Open Rate"] = recent["Open Rate"].apply(
        lambda v: f"{v}%" if isinstance(v, (int, float)) else "N/A"
    )

    st.dataframe(
        recent[["Campaign", "Audience", "Status", "Emails", "Open Rate"]],
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No campaigns created yet. Head to Create Campaign to get started.")


st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# QUICK ACTIONS
# ==========================


st.subheader("Quick Actions")


a,b,c = st.columns(3)


with a:

    if st.button(
        "Create Campaign",
        use_container_width=True
    ):
        st.switch_page("pages/Create_campaign.py")



with b:

    if st.button(
        "Manage Contacts",
        use_container_width=True
    ):
        st.switch_page("pages/Contacts.py")


with c:

    if st.button(
        "Analytics",
        use_container_width=True
    ):
        st.switch_page("pages/Analytics.py")



st.markdown("<br>",unsafe_allow_html=True)



left,right = st.columns([1.3,1])


with left:

    st.subheader("Contacts Snapshot")

    snapshot = pd.DataFrame({
        "Metric": ["Total Contacts", "Active", "Inactive", "Total Campaigns", "Total Emails Sent"],
        "Value": [
            total_contacts(),
            active_contacts(),
            total_contacts() - active_contacts(),
            total_campaigns(),
            total_emails_sent(),
        ]
    })

    st.dataframe(snapshot, use_container_width=True, hide_index=True)


with right:

    st.subheader("Top Campaign")

    numeric_rated = campaigns_df[
        campaigns_df["Open Rate"].apply(lambda v: isinstance(v, (int, float)))
    ] if not campaigns_df.empty else pd.DataFrame()

    if not numeric_rated.empty:

        top = numeric_rated.sort_values("Open Rate", ascending=False).iloc[0]

        st.markdown(
        f"""
        <div class="card">

        <h3>
         {top['Campaign']}
        </h3>

        <p>
        Highest open rate recorded so far.
        </p>

        <hr>

        <b>Emails Sent</b>
        <br>
        {top['Emails']}

        <br><br>

        <b>Open Rate</b>
        <br>
        {top['Open Rate']}%

        <br><br>

        <b>Status</b>
        <br>
        {top['Status']}

        </div>
        """,
        unsafe_allow_html=True
        )

    else:

        st.markdown(
        """
        <div class="card">
        No campaign performance data yet. Once campaigns have tracked
        open rates, the top performer will show up here.
        </div>
        """,
        unsafe_allow_html=True
        )


st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# TODAY'S ACTIVITY (real log)
# ==========================


st.subheader("Today's Activity")


today_events = [
    e for e in st.session_state.activity_log
    if e["time"].date() == date.today()
]

x,y = st.columns(2)

with x:

    if today_events:

        lines = "\n\n".join(
            f"{e['type'].replace('_', ' ').title()}: {e['detail']}" if e["detail"]
            else f" {e['type'].replace('_', ' ').title()}"
            for e in today_events
        )

        st.info(lines)

    else:

        st.info("No activity yet today. Add a contact or create a campaign to see it here.")


with y:

    avg_open = average_open_rate()

    if avg_open is not None:

        st.success(f"Avg. Open Rate across tracked campaigns: {avg_open}%")

    else:

        st.success("No performance data yet - it will appear once campaigns report open rates.")



st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# WEEKLY ACTIVITY CHART (real campaigns, last 7 days)
# ==========================


last_7_days = [date.today() - timedelta(days=i) for i in range(6, -1, -1)]

daily_counts = []
for d in last_7_days:
    count = sum(
        1 for c in campaigns_df.to_dict("records")
        if c.get("Created") and c["Created"].date() == d
    )
    daily_counts.append(count)

progress = pd.DataFrame({
    "Day": [d.strftime("%a") for d in last_7_days],
    "Campaigns": daily_counts
})

bar = px.bar(
    progress,
    x="Day",
    y="Campaigns",
    text="Campaigns"
)

bar.update_layout(
    title="Campaigns Created - Last 7 Days",
    height=350,
    paper_bgcolor="#1E293B",
    plot_bgcolor="#1E293B",
    font_color="#F8FAFC"
)

st.plotly_chart(bar, use_container_width=True)



# ==========================
# FOOTER
# ==========================


st.markdown(
"""
<div class="card" style="text-align:center;">

© Catalyst Intelligence

<br>

AI Email Campaign Automation Agent

</div>
""",
unsafe_allow_html=True
)