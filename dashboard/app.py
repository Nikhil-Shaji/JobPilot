import os
import json
import pandas as pd
import streamlit as st


TRACKER_FILE = "output/applications_tracker.json"



def load_applications():

    if not os.path.exists(TRACKER_FILE):

        return []


    with open(
        TRACKER_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)



# -------------------------------------------------
# Dashboard Title
# -------------------------------------------------

st.title(
    "JobPilot Application Dashboard"
)



# -------------------------------------------------
# Load Tracker Data
# -------------------------------------------------

applications = load_applications()



if not applications:

    st.info(
        "No applications found"
    )

    st.stop()



df = pd.DataFrame(
    applications
)



# -------------------------------------------------
# Dashboard Metrics
# -------------------------------------------------

col1, col2, col3 = st.columns(3)


with col1:

    st.metric(
        "Total Applications",
        len(df)
    )


with col2:

    high_priority = len(
        df[df["priority"] == "HIGH"]
    )

    st.metric(
        "HIGH Priority",
        high_priority
    )


with col3:

    generated = len(
        df[df["status"] == "GENERATED"]
    )

    st.metric(
        "Generated",
        generated
    )



st.divider()



# -------------------------------------------------
# Application Cards
# -------------------------------------------------

st.header(
    "Application Details"
)



for _, row in df.iterrows():


    st.subheader(
        row["company"]
    )


    st.write(
        f"**Position:** {row['position']}"
    )
    st.markdown(f"**Link:** [Open Job Posting]({row.get('url', '#')})")


    score = float(
        row["score"]
    )


    st.progress(
        score / 100
    )


    st.write(
        f"**Match Score:** {score:.1f}%"
    )


    st.write(
        f"**Priority:** {row['priority']}"
    )
    


    st.write(
        f"**Status:** {row['status']}"
    )



    col1, col2, col3 = st.columns(3)



    # -------------------------------------------------
    # CV Download
    # -------------------------------------------------

    with col1:

        if (
            "cv" in row
            and
            os.path.exists(row["cv"])
        ):

            with open(
                row["cv"],
                "rb"
            ) as file:

                st.download_button(

                    label="Download CV",

                    data=file,

                    file_name="Nikhil_Shaji_CV.pdf",

                    mime="application/pdf"

                )



    # -------------------------------------------------
    # Cover Letter Download
    # -------------------------------------------------

    with col2:

        if (
            "cover_letter" in row
            and
            os.path.exists(row["cover_letter"])
        ):

            with open(
                row["cover_letter"],
                "rb"
            ) as file:

                st.download_button(

                    label="Download Cover Letter",

                    data=file,

                    file_name="Cover_Letter.pdf",

                    mime="application/pdf"

                )



    # -------------------------------------------------
    # Created Date
    # -------------------------------------------------

    with col3:

        st.write(
            f"Created:\n{row['created']}"
        )



    # -------------------------------------------------
    # Match Report
    # -------------------------------------------------

    if (
        "report" in row
        and
        os.path.exists(row["report"])
    ):

        with st.expander(
            "View Match Report"
        ):

            with open(
                row["report"],
                "r",
                encoding="utf-8"
            ) as file:

                report_data = json.load(file)


            st.json(
                report_data
            )



    st.divider()