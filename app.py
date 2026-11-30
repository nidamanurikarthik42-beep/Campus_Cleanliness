"""
Campus Cleanliness Reporter - Streamlit interface.
Run with:  streamlit run app.py
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

import core

st.set_page_config(page_title="Campus Cleanliness Reporter", page_icon="🧹", layout="wide")

# ----------------------------------------------------------------------------
# Look and feel
# ----------------------------------------------------------------------------
INK, TEAL, MIST = "#12302F", "#0F6B6B", "#F1F6F5"
STATUS_STYLE = {"Pending": ("#FCEBD7", "#9A5412"),
                "In Progress": ("#DEEBFB", "#1F55A3"),
                "Resolved": ("#D9F2E6", "#1B6B47")}
PRIORITY_STYLE = {"High": ("#FBDDD9", "#9B2C20"),
                  "Medium": ("#FCEBD7", "#9A5412"),
                  "Low": ("#E4ECEB", "#385554")}

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap');
    html, body, [class*="css"], .stApp {{ font-family: 'Figtree', system-ui, sans-serif; }}
    .stApp {{ background: {MIST}; color: {INK}; }}
    h1, h2, h3 {{ color: {INK}; letter-spacing: -0.01em; }}
    h1 {{ font-weight: 700; }}
    section[data-testid="stSidebar"] {{ background: {INK}; }}
    section[data-testid="stSidebar"] * {{ color: #E6F0EF; }}
    div[data-testid="stMetric"] {{
        background: #FFFFFF; border: 1px solid #D5E3E1; border-radius: 12px; padding: 14px 16px;
    }}
    div[data-testid="stMetricValue"] {{ color: {TEAL}; font-weight: 700; }}
    .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
        border-radius: 8px; font-weight: 600;
    }}
    .alert-box {{
        background: #FBE9E7; border-left: 5px solid #C0392B; color: #7A1F15;
        padding: 12px 16px; border-radius: 8px; margin: 8px 0 16px 0;
    }}
    .alert-box ul {{ margin: 6px 0 0 18px; padding: 0; }}
    .empty {{
        background: #FFFFFF; border: 1px dashed #A9C3C0; border-radius: 12px;
        padding: 24px; text-align: center; color: #3F5F5D;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def stretch(fn, *args, **kwargs):
    """Call a Streamlit widget at full width on both older and newer Streamlit versions."""
    try:
        return fn(*args, use_container_width=True, **kwargs)
    except TypeError:  # newer Streamlit removed use_container_width
        return fn(*args, width="stretch", **kwargs)


# ----------------------------------------------------------------------------
# State
# ----------------------------------------------------------------------------
if "records" not in st.session_state:
    recs, warns = core.read_records()
    st.session_state.records = recs
    st.session_state.load_warnings = warns

records: list[dict] = st.session_state.records


def persist():
    core.save_records(st.session_state.records)


def empty_state(message: str):
    st.markdown(f'<div class="empty">{message}</div>', unsafe_allow_html=True)


def to_frame(rows) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=core.FIELDS)


def styled_table(rows, show_description=False):
    """A table with coloured status and priority badges."""
    df = to_frame(rows)
    cols = ["id", "date", "location", "category", "priority", "status"]
    if show_description:
        cols.insert(4, "description")
    df = df[cols]
    df.columns = [c.title() if c != "id" else "ID" for c in cols]

    def colour(table):
        def cell(value, palette):
            bg, fg = palette.get(value, ("#FFFFFF", INK))
            return f"background-color: {bg}; color: {fg}; font-weight: 600;"
        out = pd.DataFrame("", index=table.index, columns=table.columns)
        out["Priority"] = table["Priority"].map(lambda v: cell(v, PRIORITY_STYLE))
        out["Status"] = table["Status"].map(lambda v: cell(v, STATUS_STYLE))
        return out

    return df.style.apply(colour, axis=None)


def show_table(rows, show_description=False):
    if not rows:
        empty_state("No reports match. Try a different keyword or clear a filter.")
        return
    stretch(st.dataframe, styled_table(rows, show_description), hide_index=True)
    st.caption(f"{len(rows)} record(s).")


# ----------------------------------------------------------------------------
# Sidebar navigation
# ----------------------------------------------------------------------------
PAGES = ["Dashboard", "Add report", "All reports", "Search and filter", "Update status",
         "Charts", "Export", "Import CSV", "Demo data"]

with st.sidebar:
    st.markdown("## Campus Cleanliness Reporter")
    st.caption("Environment and sustainability")
    page = st.radio("Go to", PAGES, label_visibility="collapsed")
    st.divider()
    st.caption(f"{len(records)} report(s) saved locally")

st.title(page)

for w in st.session_state.get("load_warnings", []):
    st.warning(w)

# ----------------------------------------------------------------------------
# Dashboard (executive summary)
# ----------------------------------------------------------------------------
if page == "Dashboard":
    s = core.compute_stats(records)
    if s is None:
        empty_state("No reports yet. Use <b>Add report</b>, import a CSV, or open <b>Demo data</b> to get started.")
    else:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total reports", s["total"])
        c2.metric("Resolved", s["resolved"])
        c3.metric("Pending", s["pending"])
        c4.metric("In progress", s["in_progress"])
        c5.metric("Resolution rate", f"{s['resolution_rate']:.1f}%")
        if s["avg_per_day"] is not None:
            st.caption(f"Average reports per recorded day: {s['avg_per_day']:.2f}")

        crit = s["critical_pending"]
        if crit:
            items = "".join(f"<li>#{r['id']} · {r['location']} ({r['status']})</li>" for r in crit[:5])
            more = f"<br>and {len(crit) - 5} more" if len(crit) > 5 else ""
            st.markdown(
                f'<div class="alert-box"><b>{len(crit)} high-priority issue(s) are still unresolved.</b>'
                f"<ul>{items}</ul>{more}</div>", unsafe_allow_html=True)
        else:
            st.success("No unresolved high-priority issues.")

        left, right = st.columns(2)
        with left:
            st.subheader("Reports by category")
            st.bar_chart(pd.DataFrame(s["categories"], columns=["Category", "Reports"]).set_index("Category"),
                         color=TEAL)
            st.subheader("Most reported locations")
            stretch(st.dataframe, pd.DataFrame(s["locations"], columns=["Location", "Reports"]),
                    hide_index=True)
        with right:
            st.subheader("Priority breakdown")
            stretch(st.dataframe, pd.DataFrame(s["priorities"], columns=["Priority", "Reports"]),
                    hide_index=True)
            st.subheader("Trend by date")
            trend = pd.DataFrame(s["trend"], columns=["Date", "Reports"]).set_index("Date")
            st.line_chart(trend, color=TEAL)

# ----------------------------------------------------------------------------
# Add report
# ----------------------------------------------------------------------------
elif page == "Add report":
    st.caption("The date is set to today and the status starts as Pending.")
    with st.form("add_report_form", clear_on_submit=True):
        location = st.text_input("Location", max_chars=core.MAX_LOCATION,
                                 placeholder="Block A, Canteen, Library…")
        category = st.selectbox("Issue category", core.CATEGORIES)
        description = st.text_area("Describe the issue", max_chars=core.MAX_DESCRIPTION, height=110)
        priority = st.select_slider("Priority", options=core.PRIORITIES, value="Medium")
        submitted = st.form_submit_button("Save report", type="primary")
    if submitted:
        report, err = core.add_report(records, location, category, description, priority)
        if err:
            st.error(err)
        else:
            persist()
            st.success(f"Report #{report['id']} saved. Status: {report['status']}.")

# ----------------------------------------------------------------------------
# All reports
# ----------------------------------------------------------------------------
elif page == "All reports":
    if not records:
        empty_state("No reports found. Add one or load demo data.")
    else:
        show_description = st.toggle("Show descriptions", value=False)
        show_table(records, show_description)
        st.download_button("Download as CSV", to_frame(records).to_csv(index=False).encode("utf-8"),
                           file_name="reports.csv", mime="text/csv")

# ----------------------------------------------------------------------------
# Search and filter
# ----------------------------------------------------------------------------
elif page == "Search and filter":
    k1, k2, k3, k4 = st.columns([2, 1, 1, 1])
    keyword = k1.text_input("Keyword", placeholder="Location, description or category")
    category = k2.selectbox("Category", ["All"] + core.CATEGORIES)
    status = k3.selectbox("Status", ["All"] + core.STATUSES)
    priority = k4.selectbox("Priority", ["All"] + core.PRIORITIES)
    if not records:
        empty_state("No reports saved yet, so there is nothing to search.")
    else:
        show_table(core.filter_records(records, keyword, category, status, priority), show_description=True)

# ----------------------------------------------------------------------------
# Update status
# ----------------------------------------------------------------------------
elif page == "Update status":
    if not records:
        empty_state("No reports to update yet.")
    else:
        by_id = {int(r["id"]): r for r in records}
        ids = sorted(by_id)
        chosen = st.selectbox(
            "Report", ids,
            format_func=lambda i: f"#{i} · {by_id[i]['location']} · {by_id[i]['category']} ({by_id[i]['status']})")
        current = by_id[chosen]
        st.write(f"**Description:** {current['description']}")
        st.write(f"**Priority:** {current['priority']} · **Date:** {current['date']}")
        new_status = st.selectbox("New status", core.STATUSES, index=core.STATUSES.index(current["status"]),
                                  key=f"new_status_{chosen}")
        if st.button("Save status", type="primary"):
            if new_status == current["status"]:
                st.info("That is already the current status.")
            elif core.update_status(records, chosen, new_status):
                persist()
                st.success(f"Report #{chosen} is now {new_status}.")
            else:
                st.error("Report not found.")
        st.divider()
        show_table(records)

# ----------------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------------
elif page == "Charts":
    if not records:
        empty_state("No records to chart yet.")
    else:
        try:
            paths = core.make_charts(records)
        except RuntimeError as exc:
            st.error(str(exc))
            paths = {}
        if paths:
            st.caption(f"Charts are also saved to the {core.CHART_DIR.name}/ folder.")
            titles = {"category_chart": "By category", "status_chart": "Status distribution",
                      "daily_trend": "Reports over time"}
            tabs = st.tabs(list(titles.values()))
            for tab, (key, title) in zip(tabs, titles.items()):
                with tab:
                    data = paths[key].read_bytes()
                    stretch(st.image, data)
                    st.download_button(f"Download {title.lower()} (PNG)", data, file_name=paths[key].name,
                                       mime="image/png", key=f"dl_{key}")

# ----------------------------------------------------------------------------
# Export
# ----------------------------------------------------------------------------
elif page == "Export":
    if not records:
        empty_state("No reports to export yet.")
    else:
        st.write("Create the Markdown summary and the plain-text audit log in the project folder.")
        if st.button("Generate files", type="primary"):
            md, txt = core.export_summary(records)
            st.session_state.exports = (md, txt)
            st.success(f"Exported {core.REPORT_MD.name} and {core.REPORT_TXT.name}.")
        if "exports" in st.session_state:
            md, txt = st.session_state.exports
            d1, d2 = st.columns(2)
            d1.download_button("Download summary_report.md", md.encode("utf-8"),
                               file_name="summary_report.md", mime="text/markdown")
            d2.download_button("Download audit_log.txt", txt.encode("utf-8"),
                               file_name="audit_log.txt", mime="text/plain")
            with st.expander("Preview summary", expanded=True):
                st.markdown(md)
            with st.expander("Preview audit log"):
                st.code(txt, language=None)

# ----------------------------------------------------------------------------
# Import CSV
# ----------------------------------------------------------------------------
elif page == "Import CSV":
    st.write("Required columns: `location`, `category`, `description`. Optional: `date` (YYYY-MM-DD), "
             "`priority` (default Medium), `status` (default Pending). IDs are assigned automatically.")
    upload = st.file_uploader("Choose a CSV file", type=["csv"])
    if upload is not None:
        try:
            text = upload.getvalue().decode("utf-8-sig")
        except UnicodeDecodeError:
            st.error("This file isn't UTF-8 text. Re-save it as CSV (UTF-8) and upload it again.")
            text = None
        if text is not None:
            rows, errors = core.parse_csv_text(text)
            m1, m2 = st.columns(2)
            m1.metric("Valid rows", len(rows))
            m2.metric("Rejected rows", len(errors))
            if rows:
                st.subheader("Rows that will be imported")
                stretch(st.dataframe, pd.DataFrame(rows), hide_index=True)
            if errors:
                st.subheader("Rejected rows")
                stretch(st.dataframe, pd.DataFrame(errors, columns=["CSV row", "Reason"]), hide_index=True)
            if rows and st.button(f"Import {len(rows)} valid row(s)", type="primary"):
                added = core.append_rows(records, rows)
                persist()
                st.success(f"Imported {added} row(s). Open All reports to see them.")

# ----------------------------------------------------------------------------
# Demo data
# ----------------------------------------------------------------------------
elif page == "Demo data":
    st.write("Add example reports to explore the dashboard, charts and exports.")
    if records:
        st.warning(f"You already have {len(records)} report(s). Loading demo data adds to them.")
        confirmed = st.checkbox("Add demo data to my existing reports")
    else:
        confirmed = True

    d1, d2, d3 = st.columns(3)
    if d1.button("Load 40 random demo records", disabled=not confirmed, type="primary"):
        added = core.generate_demo(records, 40)
        persist()
        st.success(f"Added {added} demo records.")
    if d2.button("Load sample_reports.json", disabled=not confirmed):
        added, errs = core.load_sample(records, "json")
        persist()
        st.success(f"Added {added} sample record(s).")
        for _, msg in errs:
            st.warning(msg)
    if d3.button("Load sample_reports.csv", disabled=not confirmed):
        added, errs = core.load_sample(records, "csv")
        persist()
        st.success(f"Added {added} sample record(s).")
        for row, msg in errs:
            st.warning(f"Row {row}: {msg}")
