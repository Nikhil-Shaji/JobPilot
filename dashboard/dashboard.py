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

st.set_page_config(
    page_title="JobPilot Dashboard",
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
            p.updated_at,
            j.company,
            j.source,
            j.source_url,
            v.raw_title,
            v.raw_location,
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
                "error_class": row.get("error_class"),
                "error_context": row.get("error_context"),
                "retry_count": row.get("retry_count", 0),
                "updated_at": row.get("updated_at"),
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

priority_options = ["ALL", "HIGH", "MEDIUM", "LOW"]
selected_priority = st.sidebar.selectbox("Filter by Priority", priority_options)

state_options = ["ALL", "APPLICATION_READY", "COMPILE_READY", "QUEUED_FOR_GEN", "NORMALIZED", "DISCOVERED"]
selected_state = st.sidebar.selectbox("Filter by State", state_options)

# Filter Dataset
filtered_apps = applications
if selected_priority != "ALL":
    filtered_apps = [a for a in filtered_apps if a["priority"] == selected_priority]
if selected_state != "ALL":
    filtered_apps = [a for a in filtered_apps if a["status"] == selected_state]

# Dashboard Header & Top Metrics
st.title("JobPilot Application & Pipeline Dashboard")
st.caption(f"Connected to SQLite Database: `{DB_PATH}`")

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Jobs Ingested", len(applications))
with col2:
    high_count = len([a for a in applications if a["priority"] == "HIGH"])
    st.metric("HIGH Priority Matches", high_count)
with col3:
    ready_count = len([a for a in applications if a["status"] == "APPLICATION_READY"])
    st.metric("Applications Ready", ready_count)
with col4:
    error_count = len([a for a in applications if a.get("error_class")])
    st.metric("Error Flags", error_count, delta_color="inverse")

st.divider()

if not filtered_apps:
    st.info("No applications match the selected criteria.")
    st.stop()

st.header(f"Job Applications & Pipeline Cards ({len(filtered_apps)})")

for app in filtered_apps:
    with st.container():
        col_title, col_state = st.columns([3, 1])
        with col_title:
            st.subheader(f"{app['company']} -- {app['position']}")
            if app.get("url") and app["url"] != "#":
                st.markdown(f"🔗 [Open Job Posting]({app['url']}) | Source: `{app['source']}`")
        with col_state:
            badge_color = "green" if app["status"] == "APPLICATION_READY" else "orange"
            st.markdown(f"**State:** :{badge_color}[`{app['status']}`]")

        score = app["score"]
        st.progress(min(max(score / 100.0, 0.0), 1.0))
        
        c1, c2, c3, c4 = st.columns(4)
        c1.write(f"**Match Score:** `{score:.1f}%`")
        c2.write(f"**Priority:** `{app['priority']}`")
        c3.write(f"**Eligibility:** `{app.get('eligibility_status', 'N/A')}`")
        c4.write(f"**Updated:** `{app['updated_at']}`")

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

        with st.expander("🔍 View Extracted Job Requirements & Skills"):
            norm = app.get("norm_data", {})
            if norm:
                st.json(norm)
            else:
                st.write("No normalization artifact available yet.")

        with st.expander("📝 View AI Generated Application Text"):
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
                st.write("No AI generated text available yet.")

        st.divider()