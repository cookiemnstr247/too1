import streamlit as st
import pandas as pd
import io
from api_client import get_my_dashboard, get_my_stakeholders, get_profile, export_stakeholders

def metric_card(label, value, color="#4f6ef7", subtitle=None):
    sub = f'<div style="font-size:11px;color:#8b8fa8;margin-top:4px">{subtitle}</div>' if subtitle else ""
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value" style="color:{color}">{value}</div>
        {sub}
    </div>
    """, unsafe_allow_html=True)


def render(user):
    # Enhancement 022: first time onboarding
    st.markdown(f'<p class="main-title">Welcome, {user["full_name"].split()[0]}</p>', unsafe_allow_html=True)

    try:
        data = get_my_dashboard(user["id"])
    except Exception as e:
        st.error(f"Could not load dashboard: {e}")
        return

    total = data.get("total_assigned", 0)

    # Enhancement 022: onboarding prompt for new users
    if total == 0:
        st.info("👋 Welcome to Audit CRM. Start by navigating to **Org Browser** in the sidebar to find and assign your stakeholders.")
        return

    # Enhancement 025: last refresh date
    try:
        my_data = get_my_stakeholders(user["id"])
        last_refresh = my_data.get("last_refresh")
        if last_refresh:
            st.caption(f"Data last refreshed from Workday: {last_refresh}")
    except Exception:
        pass

    # Enhancement 019: quick search
    quick_search = st.text_input("Quick search stakeholder", placeholder="Type at least 5 characters...", key="dash_search")
    if quick_search and len(quick_search) >= 5:
        if "dash_selected_id" not in st.session_state:
            st.session_state.dash_selected_id = None
        from api_client import get_stakeholders
        results = get_stakeholders(search=quick_search)
        people = results.get("stakeholders", [])
        if people:
            options = {f"{p['full_name']} — {p['department']}": p["id"] for p in people}
            chosen = st.selectbox("Select stakeholder", list(options.keys()), key="dash_search_select")
            if st.button("Open profile", key="dash_open_profile"):
                st.session_state.dash_selected_id = options[chosen]
        else:
            st.info("No results found.")

    if st.session_state.get("dash_selected_id"):
        _show_mini_profile(st.session_state.dash_selected_id, user)
        if st.button("← Back to dashboard"):
            st.session_state.dash_selected_id = None
            st.rerun()
        return

    st.markdown("---")
    st.markdown("#### Mandatory coverage — L0–L2 Key Contacts")

    pct = data.get("pct_contacted", 0)
    color = "#22c55e" if pct >= 80 else "#f59e0b" if pct >= 50 else "#ef4444"

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        metric_card("Assigned", total)
    with col2:
        metric_card("Contacted (6m)", f"{pct}%", color)
    with col3:
        metric_card("Overdue", data.get("overdue_count", 0), "#ef4444", "Had contact, now lapsed")
    with col4:
        metric_card("Never contacted", data.get("never_contacted_count", 0), "#f59e0b", "Assigned 6m+, no contact")
    with col5:
        metric_card("New assignments", data.get("new_assignments_count", 0), "#4f6ef7", "Assigned recently")

    # Extended coverage
    ext_total = data.get("extended_total", 0)
    if ext_total > 0:
        st.markdown("#### Extended coverage — L3+ Key Contacts")
        ext_pct = data.get("extended_pct", 0)
        ext_color = "#22c55e" if ext_pct >= 80 else "#f59e0b" if ext_pct >= 50 else "#ef4444"
        ecol1, ecol2, ecol3 = st.columns(3)
        with ecol1:
            metric_card("L3+ Key Contacts", ext_total)
        with ecol2:
            metric_card("Contacted (6m)", f"{ext_pct}%", ext_color)
        with ecol3:
            metric_card("Contacted count", data.get("extended_contacted", 0), "#22c55e")

    st.markdown("---")

    # Enhancement 027: notifications panel
    st.markdown("#### Notifications")
    try:
        from api_client import get_tasks
        tasks = get_tasks(user["id"])
        if tasks:
            for t in tasks[:5]:
                st.warning(f"📋 {t['description']}", icon=None)
            if len(tasks) > 5:
                st.caption(f"+ {len(tasks) - 5} more tasks — see Tasks page")
        else:
            st.success("No open notifications.")
    except Exception:
        pass

    st.markdown("---")
    st.markdown("#### My stakeholders")

    # Enhancement 024: export button
    col_title, col_export = st.columns([4, 1])
    with col_export:
        if st.button("Export CSV"):
            try:
                export_data = export_stakeholders()
                df_export = pd.DataFrame(export_data)
                csv_bytes = df_export.to_csv(index=False).encode()
                st.download_button(
                    label="Download",
                    data=csv_bytes,
                    file_name="stakeholders_export.csv",
                    mime="text/csv"
                )
            except Exception as e:
                st.error(f"Export failed: {e}")

    try:
        my_data = get_my_stakeholders(user["id"])
        stakeholders = my_data.get("stakeholders", []) if isinstance(my_data, dict) else my_data
    except Exception:
        stakeholders = []

    if not stakeholders:
        st.info("No stakeholders assigned yet.")
        return

    df = pd.DataFrame(stakeholders)
    if "last_contact" in df.columns:
        df["last_contact"] = pd.to_datetime(df["last_contact"], errors="coerce").dt.date

    # Bug 002: clickable rows
    display_df = df[["full_name", "department", "team", "org_level", "last_contact"]].rename(columns={
        "full_name": "Name", "department": "Department",
        "team": "Team", "org_level": "Level", "last_contact": "Last Contact"
    })

    selected = st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row"
    )

    if selected and selected.selection.rows:
        idx = selected.selection.rows[0]
        sid = int(df.iloc[idx]["id"])
        st.session_state.dash_selected_id = sid
        st.rerun()


def _show_mini_profile(stakeholder_id, user):
    """Render a profile view inline on the dashboard"""
    from pages.org_browser import _show_profile
    _show_profile(stakeholder_id, user, show_back=False)
