import streamlit as st
import pandas as pd

from utils.common import page_header, init_store, total_emails_sent, average_open_rate, get_campaigns, process_due_campaigns, delete_campaign
from utils.theme import apply_theme


st.set_page_config(
    page_title="Campaign History",
    layout="wide"
)

init_store()
apply_theme("Campaign_History")

page_header("Campaign History")


# ==========================
# HERO
# ==========================

st.markdown(
"""
<div class="hero-card">

<div class="hero-title">
Campaign History
</div>

<div class="hero-sub">
Track previous campaigns, monitor status and analyze email performance history from one centralized dashboard.
</div>

</div>
""",
unsafe_allow_html=True
)



# ==========================
# DATA (from real campaigns)
# ==========================

history = pd.DataFrame(get_campaigns())

if not history.empty:
    history = history.rename(columns={"Emails": "Emails Sent"})
    history["Open Rate"] = history["Open Rate"].apply(
        lambda v: f"{v}%" if isinstance(v, (int, float)) else "N/A"
    )
else:
    history = pd.DataFrame(columns=["Campaign", "Audience", "Status", "Emails Sent", "Open Rate"])



# ==========================
# METRICS
# ==========================


m1,m2,m3,m4 = st.columns(4)


metrics = [

("Total Campaigns",
len(history),
"All Created"),

("Completed",
len(history[history["Status"]=="Completed"]) if not history.empty else 0,
"Successful"),

("Running",
len(history[history["Status"]=="Running"]) if not history.empty else 0,
"Active"),

("Scheduled",
len(history[history["Status"]=="Scheduled"]) if not history.empty else 0,
"Upcoming")

]


for col,data in zip(
    [m1,m2,m3,m4],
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
# PROCESS DUE EMAILS
# ==========================


st.subheader("Send Due Emails")

if st.button("Process Due Emails", use_container_width=True):

    result = process_due_campaigns()

    if result["total"] == 0:
        st.info("No due emails to send right now.")
    else:
        st.success(f"Sent {result['sent']}/{result['total']} emails ({result['failed']} failed).")


st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# FILTERS
# ==========================


st.subheader("Search & Filter")


left,right = st.columns([2,1])


with left:

    search = st.text_input(
        "Search Campaign",
        placeholder="Enter campaign name..."
    )


with right:

    status = st.selectbox(
        "Campaign Status",
        [
            "All",
            "Completed",
            "Running",
            "Scheduled",
            "Draft",
            "Failed"
        ]
    )



filtered = history.copy()


if search and not filtered.empty:

    filtered = filtered[
        filtered["Campaign"].str.contains(
            search,
            case=False
        )
    ]


if status != "All" and not filtered.empty:

    filtered = filtered[
        filtered["Status"] == status
    ]



# ==========================
# TABLE
# ==========================


st.subheader("Campaign Records")

if not history.empty:

    st.dataframe(
        filtered.drop(columns=["id"]) if "id" in filtered.columns else filtered,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No campaigns created yet. Go to Create Campaign to add your first one.")


st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# DELETE
# ==========================


st.subheader("Delete Campaign")

if not history.empty:

    names = history["Campaign"].tolist()

    selected = st.selectbox(
        "Select Campaign",
        names
    )

    if st.button(
        "Delete Campaign",
        use_container_width=True
    ):

        match_id = history.loc[history["Campaign"] == selected, "id"].iloc[0]
        delete_campaign(int(match_id))

        st.success("Campaign deleted successfully")

        st.rerun()

else:

    st.caption("No campaigns to delete yet.")



st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# INSIGHTS (real)
# ==========================


a,b = st.columns(2)


with a:

    st.markdown(
    f"""
    <div class="card">

    <h3>
     Campaign Summary
    </h3>

    <hr>

    Total Emails Sent

    <br>

    <b>{total_emails_sent():,} Emails</b>

    <br><br>

    Average Open Rate

    <br>

    <b>{f"{average_open_rate()}%" if average_open_rate() is not None else "No data yet"}</b>

    </div>
    """,
    unsafe_allow_html=True
    )



with b:

    numeric_rated = history[
        history["Open Rate"].str.endswith("%")
    ] if not history.empty else pd.DataFrame()

    if not numeric_rated.empty:

        numeric_rated = numeric_rated.copy()
        numeric_rated["_open_num"] = numeric_rated["Open Rate"].str.rstrip("%").astype(float)
        best = numeric_rated.sort_values("_open_num", ascending=False).iloc[0]

        st.markdown(
        f"""
        <div class="card">

        <h3>
         Best Campaign
        </h3>

        <hr>

        Campaign

        <br>

        <b>{best['Campaign']}</b>

        <br><br>

        Open Rate

        <br>

        <b>{best['Open Rate']}</b>

        </div>
        """,
        unsafe_allow_html=True
        )

    else:

        st.markdown(
        """
        <div class="card">

        <h3>
         Best Campaign
        </h3>

        <hr>

        No campaigns with a tracked open rate yet.

        </div>
        """,
        unsafe_allow_html=True
        )



# ==========================
# FOOTER
# ==========================


st.markdown(
"""
<div class="card" style="text-align:center">

Campaign History Module

<br>

AI Email Campaign Automation Agent

</div>
""",
unsafe_allow_html=True
)