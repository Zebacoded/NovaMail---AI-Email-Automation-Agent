import streamlit as st
import pandas as pd
from datetime import datetime

from utils.common import page_header, init_store, log_activity, get_contacts, add_contact, delete_contact
from utils.theme import apply_theme


st.set_page_config(
    page_title="Contacts",
    layout="wide"
)

init_store()
apply_theme("Contacts")

page_header("Contacts")


# ==========================
# HERO
# ==========================

st.markdown(
"""
<div class="hero-card">

<div class="hero-title">
Contact Management
</div>

<div class="hero-sub">
Manage customers, organize mailing lists and maintain your campaign audience efficiently.
</div>

</div>
""",
unsafe_allow_html=True
)



# ==========================
# METRICS (from real contacts)
# ==========================


contacts = get_contacts()

total = len(contacts)

active = sum(
    c["Status"] == "Active"
    for c in contacts
)

inactive = total - active


m1,m2,m3 = st.columns(3)


for col,data in zip(
    [m1,m2,m3],
    [
        ("Total Contacts",total,"All Users"),
        ("Active",active,"Available"),
        ("Inactive",inactive,"Need Attention")
    ]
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
# MAIN AREA
# ==========================


left,right = st.columns([1,1.5])



# ADD CONTACT

with left:


    st.subheader("Add New Contact")


    name = st.text_input(
        "Name",
        placeholder="Enter name"
    )


    email = st.text_input(
        "Email",
        placeholder="example@gmail.com"
    )


    company = st.text_input(
        "Company",
        placeholder="Company name"
    )


    status = st.selectbox(
        "Status",
        [
            "Active",
            "Inactive"
        ]
    )



    if st.button(
        "Add Contact",
        use_container_width=True
    ):


        if name and email and company:


            add_contact(name, email, company, status)

            log_activity("contact_added", name)

            st.success(
                "Contact added successfully"
            )

            st.rerun()


        else:

            st.warning(
                "Please fill all fields"
            )




# CONTACT LIST

with right:


    st.subheader("Contact List")


    if contacts:

        df = pd.DataFrame(contacts).drop(columns=["id", "Added"])

        search = st.text_input(
            "Search Contact",
            placeholder="Search name..."
        )

        if search:

            df = df[
                df["Name"].str.contains(
                    search,
                    case=False
                )
            ]

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No contacts yet. Add your first contact on the left.")



st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# DELETE
# ==========================


st.subheader("Remove Contact")


names = [
    c["Name"]
    for c in contacts
]


if names:

    selected = st.selectbox(
        "Select Contact",
        names
    )

    if st.button(
        "Delete Contact",
        use_container_width=True
    ):

        match = next(c for c in contacts if c["Name"] == selected)
        delete_contact(match["id"])

        log_activity("contact_removed", selected)

        st.success(
            "Contact removed successfully"
        )

        st.rerun()

else:

    st.caption("No contacts to remove yet.")



st.markdown("<br>",unsafe_allow_html=True)



# ==========================
# FOOTER
# ==========================


st.markdown(
"""
<div class="card" style="text-align:center">

Contact Management Module

<br>

AI Email Campaign Automation Agent

</div>
""",
unsafe_allow_html=True
)