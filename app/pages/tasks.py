import streamlit as st
from api_client import get_tasks, complete_task, dismiss_task


def render(user):
    st.markdown('<p class="main-title">My Tasks</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Follow-ups generated from org changes and coverage gaps</p>', unsafe_allow_html=True)

    try:
        tasks = get_tasks(user["id"])
    except Exception as e:
        st.error(f"Could not load tasks: {e}")
        return

    if not tasks:
        st.success("No open tasks. You're all caught up.")
        return

    for t in tasks:
        with st.container():
            col1, col2, col3 = st.columns([4, 1, 1])
            with col1:
                st.markdown(f"**{t['description']}**")
                st.caption(f"{t['source_type'].replace('_',' ').title()} · {str(t['created_at'])[:10]}")
            with col2:
                if st.button("Done", key=f"done_{t['id']}"):
                    complete_task(t["id"])
                    st.rerun()
            with col3:
                if st.button("Dismiss", key=f"dismiss_{t['id']}"):
                    dismiss_task(t["id"])
                    st.rerun()
            st.markdown("---")
