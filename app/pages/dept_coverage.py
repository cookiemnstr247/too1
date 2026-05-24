import streamlit as st
import pandas as pd
from api_client import get_dept_coverage


def render(user):
    st.markdown('<p class="main-title">Department Coverage</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Engagement across all departments in the last 6 months</p>', unsafe_allow_html=True)

    with st.spinner("Loading..."):
        try:
            result = get_dept_coverage()
        except Exception as e:
            st.error(f"Could not load coverage data: {e}")
            return

    # Enhancement 025: last refresh
    last_refresh = result.get("last_refresh")
    if last_refresh:
        st.caption(f"Data last refreshed from Workday: {last_refresh}")

    data = result.get("departments", [])
    if not data:
        st.info("No coverage data yet. Load Workday data and log some interactions first.")
        return

    df = pd.DataFrame(data)
    df["pct"] = df.apply(
        lambda r: round(r["contacted"] / r["total"] * 100, 1) if r["total"] > 0 else 0.0, axis=1
    )
    df = df.rename(columns={
        "department": "Department", "total": "Total",
        "contacted": "Contacted", "pct": "% Covered"
    }).sort_values("% Covered")

    st.dataframe(df, use_container_width=True, hide_index=True)
    st.bar_chart(df.set_index("Department")["% Covered"])
