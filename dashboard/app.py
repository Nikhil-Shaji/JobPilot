import os
import sys
import json
import sqlite3
import pandas as pd
import streamlit as st

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from db.database import execute_query, DB_PATH
from core.state_machine import StateMachine, STATE_SUBMITTED

st.set_page_config(
    page_title="JobPilot Dashboard v3.0",
    page_icon="🚀",
    layout="wide"
)

def fetch_pipeline_data():
    """Fetches live application and daemon status from SQLite database."""
    query = """
        SELECT 
            p.version_id,
            p.current_state,
            p.eligibility_status,
            p.technical_score,
            p.confidence_tier,
            p.error_class,
            p.error_context,
            p.retry_count,
            p.normalized_json_path,
            p.context_json_path,
            p.cv_pdf_path,
            p.cover_pdf_path,
            p.track,
            p.track_category,
            p.ats_portal_type,
            p.autofill_status,
            p.updated_at,
            j.company,
            j.source,
            j.source_url,
            v.raw_title,
            v.raw_location,
            v.raw_description,
            v.discovered_at
        FROM pipeline_states p
        JOIN job_versions v ON p.version_id = v.version_id
        JOIN jobs j ON v.job_id = j.id
        ORDER BY p.updated_at DESC
    """
    try:
        rows = execute_query(query, fetch_all=True)
        if not rows:
            return []
        
        apps = []
        for r in rows:
            row = dict(r)
            company = row.get("company", "Unknown")
            title = row.get("raw_title", "Unknown Position")
            
            # Enrich with normalized JSON data if present
            norm_path = row.get("normalized_json_path")
            norm_data = {}
            if norm_path and os.path.exists(norm_path):
                try:
                    with open(norm_path, "r", encoding="utf-8") as f:
                        norm_data = json.load(f)
                        if norm_data.get("company") and norm_data.get("company") != "Unknown":
                            company = norm_data.get("company")
                        if norm_data.get("title") and norm_data.get("title") != "Unknown":
                            title = norm_data.get("title")
                except Exception:
                    pass

            # Enrich with generated AI JSON if present
            gen_path = os.path.join(PROJECT_ROOT, "db", "artifacts", "generated", f"{row['version_id']}.json")
            gen_data = {}
            if os.path.exists(gen_path):
                try:
                    with open(gen_path, "r", encoding="utf-8") as f:
                        gen_data = json.load(f)
                except Exception:
                    pass

            apps.append({
                "version_id": row.get("version_id"),
                "company": company,
                "position": title,
                "score": float(row.get("technical_score") or 0.0),
                "priority": row.get("confidence_tier") or "MEDIUM",
                "status": row.get("current_state"),
                "eligibility_status": row.get("eligibility_status"),
                "source": row.get("source"),
                "url": row.get("source_url"),
                "cv": row.get("cv_pdf_path"),
                "cover_letter": row.get("cover_pdf_path"),
                "track": row.get("track") or "TRACK_B",
                "track_category": row.get("track_category") or "UNKNOWN",
                "ats_portal_type": row.get("ats_portal_type") or "GENERIC",
                "autofill_status": row.get("autofill_status") or "PENDING",
                "error_class": row.get("error_class"),
                "error_context": row.get("error_context"),
                "retry_count": row.get("retry_count", 0),
                "updated_at": row.get("updated_at"),
                "raw_description": row.get("raw_description") or "",
                "raw_location": row.get("raw_location") or "",
                "norm_data": norm_data,
                "gen_data": gen_data
            })
        return apps
    except Exception as e:
        st.error(f"Failed to query database at {DB_PATH}: {e}")
        return []

# Sidebar Navigation & Filters
st.sidebar.title("JobPilot Controls 🚀")

if st.sidebar.button("🔄 Refresh Data"):
    st.rerun()

applications = fetch_pipeline_data()

# Filter options
priorities = ["ALL", "HIGH", "MEDIUM", "LOW"]
selected_priority = st.sidebar.selectbox("Filter by Priority", priorities)

all_states = ["ALL", "DISCOVERED", "NORMALIZED", "ELIGIBILITY", "QUEUED_FOR_GEN", "GENERATING", "COMPILE_READY", "APPLICATION_READY", "READY_FOR_REVIEW", "SUBMITTED"]
selected_state = st.sidebar.selectbox("Filter by Pipeline State", all_states)

all_tracks = ["ALL", "TRACK_A", "TRACK_B"]
selected_track = st.sidebar.selectbox("Filter by Track", all_tracks)

search_query = st.sidebar.text_input("🔍 Search Company or Title", "")

# Filter Dataset
filtered_apps = applications
if selected_priority != "ALL":
    filtered_apps = [a for a in filtered_apps if a["priority"] == selected_priority]
if selected_state != "ALL":
    filtered_apps = [a for a in filtered_apps if a["status"] == selected_state]
if selected_track != "ALL":
    filtered_apps = [a for a in filtered_apps if a["track"] == selected_track]
if search_query:
    q = search_query.lower()
    filtered_apps = [a for a in filtered_apps if q in a["company"].lower() or q in a["position"].lower()]

# Dashboard Header & Top Metrics
st.title("JobPilot Application & Pipeline Dashboard v3.0")
st.caption(f"Connected to SQLite Database: `{DB_PATH}`")

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("Total Jobs Ingested", len(applications))
with col2:
    high_count = len([a for a in applications if a["priority"] == "HIGH"])
    st.metric("HIGH Priority Matches", high_count)
with col3:
    review_count = len([a for a in applications if a["status"] in ["READY_FOR_REVIEW", "APPLICATION_READY"]])
    st.metric("Ready for Review", review_count)
with col4:
    submitted_count = len([a for a in applications if a["status"] == "SUBMITTED"])
    st.metric("Submitted", submitted_count)
with col5:
    error_count = len([a for a in applications if a.get("error_class")])
    st.metric("Error Flags", error_count, delta_color="inverse")

st.divider()

if not filtered_apps:
    st.info("No applications match the selected criteria.")
    st.stop()

st.header(f"Job Applications & Pipeline Cards ({len(filtered_apps)})")

for app in filtered_apps:
    with st.container():
        # Title and badges
        col_title, col_state = st.columns([3, 1])
        with col_title:
            st.subheader(f"{app['company']} -- {app['position']}")
            source_info = f"Source: `{app['source']}`"
            if app.get("url") and app["url"] != "#":
                st.markdown(f"🔗 [Open Target Portal Page]({app['url']}) | {source_info}")
            else:
                st.markdown(f"📍 {source_info}")
        with col_state:
            badge_color = "green" if app["status"] in ["SUBMITTED", "READY_FOR_REVIEW", "APPLICATION_READY"] else "orange"
            st.markdown(f"**Track:** `{app['track']}` (`{app['track_category']}`)")
            st.markdown(f"**State:** :{badge_color}[`{app['status']}`]")

        # Progress bar & scores
        score = app["score"]
        st.progress(min(max(score / 100.0, 0.0), 1.0))
        
        c1, c2, c3, c4 = st.columns(4)
        c1.write(f"**Match Score:** `{score:.1f}%`")
        c2.write(f"**Priority:** `{app['priority']}`")
        c3.write(f"**Eligibility:** `{app.get('eligibility_status', 'N/A')}`")
        c4.write(f"**Updated:** `{app['updated_at']}`")

        # Downloads & PDF actions
        col_cv, col_cl, col_status = st.columns(3)
        with col_cv:
            cv_path = app.get("cv")
            if cv_path and os.path.exists(cv_path):
                with open(cv_path, "rb") as f:
                    st.download_button(
                        label="📄 Download CV PDF",
                        data=f.read(),
                        file_name=os.path.basename(cv_path),
                        mime="application/pdf",
                        key=f"cv_{app['version_id']}"
                    )
            else:
                st.caption("CV PDF Pending Compilation")

        with col_cl:
            cl_path = app.get("cover_letter")
            if cl_path and os.path.exists(cl_path):
                with open(cl_path, "rb") as f:
                    st.download_button(
                        label="✉️ Download Cover Letter PDF",
                        data=f.read(),
                        file_name=os.path.basename(cl_path),
                        mime="application/pdf",
                        key=f"cl_{app['version_id']}"
                    )
            else:
                st.caption("Cover Letter Pending Compilation")

        with col_status:
            if app.get("error_class"):
                st.error(f"Error ({app['error_class']}): {app.get('error_context')}")

        # Expandable Job Description & Requirements
        with st.expander("📄 View Full Job Description", expanded=False):
            raw_desc = app.get("raw_description", "")
            if raw_desc:
                st.markdown(raw_desc)
            else:
                st.caption("No raw description stored for this position.")

        with st.expander("🔍 View Extracted Job Requirements & Skills", expanded=False):
            norm = app.get("norm_data", {})
            if norm:
                st.json(norm)
            else:
                st.write("No normalization artifact available yet.")

        with st.expander("📝 View AI Generated Application Text", expanded=False):
            gen = app.get("gen_data", {})
            if gen:
                st.markdown(f"**Opening Paragraph:**\n>{gen.get('opening', '')}")
                st.markdown(f"**Experience Paragraph:**\n>{gen.get('experience_paragraph', '')}")
                st.markdown(f"**Skills Paragraph:**\n>{gen.get('skills_paragraph', '')}")
                st.markdown(f"**Motivation:**\n>{gen.get('motivation', '')}")
                st.markdown("**Tailored CV Bullet Points:**")
                for bullet in gen.get("cv_bullet_points", []):
                    st.markdown(f"- {bullet}")
            else:
                st.write("No AI generated application text available yet.")

        # Human-in-the-Loop Action Button
        if app["status"] in ["READY_FOR_REVIEW", "APPLICATION_READY"]:
            if st.button(f"✅ Mark {app['company']} Application as SUBMITTED", key=f"sub_{app['version_id']}"):
                StateMachine.transition_state(
                    app["version_id"],
                    STATE_SUBMITTED,
                    context={"autofill_status": "SUBMITTED_BY_USER"}
                )
                st.success(f"Application for {app['company']} marked as SUBMITTED!")
                st.rerun()

        st.divider()