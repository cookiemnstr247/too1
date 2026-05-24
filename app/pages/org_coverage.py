import streamlit as st


def render(user):
    st.markdown('<p class="main-title">Org Coverage</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Identify unexplored pockets of the organisation</p>', unsafe_allow_html=True)
    st.info("Org coverage gap analysis coming in the next build. This will show subtree sizes, contact rates, and flagged areas with significant org changes.")
