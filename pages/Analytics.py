import streamlit as st
import pandas as pd
import plotly.express as px

from utils.common import (
    page_header, init_store, total_campaigns,
    total_emails_sent, average_open_rate, average_click_rate,
    status_counts, get_campaigns
)
from utils.theme import apply_theme


st.set_page_config(
    page_title="Analytics",
    layout="wide"
)

init_store()
apply_theme("Analytics")

page_header("Analytics")


# ==========================
# HERO
# ==========================

st.markdown(
"""
<div class="hero-card">

<div class="hero-title">
Campaign Analytics
</div>

<div class="hero-sub">
Track campaign performance, user engagement and email delivery insights with AI-powered analytics.
</div>

</div>
""",
unsafe_allow_html=True
)



# ==========================
# METRICS (real, from campaigns created so far)
# ==========================

avg_open = average_open_rate()
avg_click = average_click_rate()

m1,m2,m3,m4 = st.columns(4)

metrics = [
    ("Avg. Open Rate", f"{avg_open}%" if avg_open is not None else "No data yet", ""),
    ("Avg. Click Rate", f"{avg_click}%" if avg_click is not None else "No data yet", ""),
    ("Total Campaigns", total_campaigns(), ""),
    ("Total Emails Sent", f"{total_emails_sent():,}", ""),
]

for col,data in zip([m1,m2,m3,m4], metrics):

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
# DATA (from real campaigns)
# ==========================

campaigns_df = pd.DataFrame(get_campaigns())


# ==========================
# CHARTS
# ==========================

left,right = st.columns([2,1])

with left:

    if not campaigns_df.empty:

        monthly = campaigns_df.copy()
        monthly["Month"] = monthly["Created"].dt.strftime("%b %Y")
        monthly = monthly.groupby("Month", sort=False)["Emails"].sum().reset_index()

        line = px.line(
            monthly,
            x="Month",
            y="Emails",
            markers=True,
            title="Monthly Emails Sent"
        )

        line.update_traces(line_width=4, marker_size=8)

        line.update_layout(
            height=360,
            paper_bgcolor="#1E293B",
            plot_bgcolor="#1E293B",
            font_color="#F8FAFC"
        )

        st.plotly_chart(line, use_container_width=True)

    else:

        st.info("No campaigns yet - create one to see monthly volume here.")


with right:

    counts = status_counts()

    if counts:

        status_df = pd.DataFrame({"Status": list(counts.keys()), "Count": list(counts.values())})

        pie = px.pie(
            status_df,
            names="Status",
            values="Count",
            hole=.65,
            title="Campaign Status"
        )

        pie.update_layout(
            height=360,
            paper_bgcolor="#1E293B",
            font_color="#F8FAFC"
        )

        st.plotly_chart(pie, use_container_width=True)

    else:

        st.info("No campaigns yet.")



# ==========================
# PERFORMANCE CHART (only campaigns with tracked rates)
# ==========================

rated = campaigns_df[
    campaigns_df.apply(
        lambda r: isinstance(r.get("Open Rate"), (int, float)) or isinstance(r.get("Click Rate"), (int, float)),
        axis=1
    )
] if not campaigns_df.empty else pd.DataFrame()

if not rated.empty:

    bar = px.bar(
        rated,
        x="Campaign",
        y=[c for c in ["Open Rate", "Click Rate"] if c in rated.columns],
        barmode="group",
        title="Campaign Performance"
    )

    bar.update_layout(
        height=400,
        paper_bgcolor="#1E293B",
        plot_bgcolor="#1E293B",
        font_color="#F8FAFC"
    )

    st.plotly_chart(bar, use_container_width=True)

else:

    st.info("No campaigns with tracked open/click rates yet.")



# ==========================
# TABLE
# ==========================


st.subheader("Top Performing Campaigns")

if not rated.empty:

    top = rated.sort_values("Open Rate", ascending=False).head(5).copy()
    top["Open Rate"] = top["Open Rate"].apply(lambda v: f"{v}%" if isinstance(v, (int, float)) else "N/A")
    top["Click Rate"] = top["Click Rate"].apply(lambda v: f"{v}%" if isinstance(v, (int, float)) else "N/A")

    st.dataframe(
        top[["Campaign", "Open Rate", "Click Rate", "Status"]],
        hide_index=True,
        use_container_width=True
    )

else:

    st.caption("No performance data recorded yet.")



# ==========================
# FOOTER
# ==========================


st.markdown(
"""
<div class="card" style="text-align:center">

Analytics Module

<br>

 AI Email Campaign Automation Agent

</div>
""",
unsafe_allow_html=True
)