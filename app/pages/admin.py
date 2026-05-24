import streamlit as st
from api_client import (get_org_changes, review_change, get_auditors,
                              update_user_flags, admin_reset_password,
                              bulk_assign)
import os
import subprocess


def render(user):
    st.markdown('<p class="main-title">Admin</p>', unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Org Changes", "User Management", "Bulk Assignment",
        "Workday Upload", "Audit Log"
    ])

    # ── Tab 1: Org Changes ──────────────────────────────────────────────────
    with tab1:
        st.markdown("#### Unreviewed org changes")
        try:
            changes = get_org_changes(reviewed=False)
        except Exception as e:
            st.error(str(e))
            changes = []

        if not changes:
            st.success("All org changes reviewed.")
        else:
            for c in changes:
                col1, col2 = st.columns([5, 1])
                with col1:
                    name = c.get("full_name") or c["emp_id"]
                    old_new = f"({c['old_value']} → {c['new_value']})" if c.get("old_value") else ""
                    st.markdown(f"**{name}** — `{c['change_type']}` {old_new}")
                    st.caption(str(c["created_at"])[:10])
                with col2:
                    if st.button("Reviewed", key=f"rev_{c['id']}"):
                        review_change(c["id"], user["id"])
                        st.rerun()
                st.markdown("---")

    # ── Tab 2: User Management ──────────────────────────────────────────────
    with tab2:
        st.markdown("#### User management")
        st.caption("Set admin rights and sensitive content access for each auditor.")

        try:
            auditors = get_auditors()
        except Exception as e:
            st.error(str(e))
            auditors = []

        for a in auditors:
            with st.expander(f"{a['full_name']} — {a['email']}"):
                col1, col2, col3 = st.columns([2, 1, 1])
                with col1:
                    st.markdown(f"**Team:** {a.get('team', '—')}")
                with col2:
                    is_admin = st.checkbox(
                        "Admin", value=a.get("is_admin", False),
                        key=f"admin_{a['id']}"
                    )
                with col3:
                    can_see = st.checkbox(
                        "Can see sensitive", value=a.get("can_see_sensitive", False),
                        key=f"sensitive_{a['id']}"
                    )

                bcol1, bcol2 = st.columns(2)
                with bcol1:
                    if st.button("Save flags", key=f"saveflags_{a['id']}"):
                        try:
                            update_user_flags({
                                "target_user_id": a["id"],
                                "admin_user_id": user["id"],
                                "is_admin": is_admin,
                                "can_see_sensitive": can_see
                            })
                            st.success("Saved.")
                        except Exception as e:
                            st.error(str(e))
                with bcol2:
                    if st.button("Reset password", key=f"resetpw_{a['id']}"):
                        if st.session_state.get(f"confirm_reset_{a['id']}"):
                            try:
                                admin_reset_password(user["id"], a["id"])
                                st.success(f"Password reset to emp ID for {a['full_name']}.")
                                st.session_state.pop(f"confirm_reset_{a['id']}", None)
                            except Exception as e:
                                st.error(str(e))
                        else:
                            st.session_state[f"confirm_reset_{a['id']}"] = True
                            st.warning("Click again to confirm password reset.")

    # ── Tab 3: Bulk Assignment ──────────────────────────────────────────────
    with tab3:
        st.markdown("#### Bulk hierarchical assignment")
        st.caption("Search for a manager, then assign them and their reports to an auditor in one action.")

        try:
            auditors = get_auditors()
        except Exception:
            auditors = []

        # Search for manager by name
        bulk_search = st.text_input(
            "Search for manager by name",
            placeholder="Type at least 5 characters...",
            key="bulk_search"
        )

        selected_manager = None

        if bulk_search and len(bulk_search) >= 5:
            try:
                from api_client import get_stakeholders
                result = get_stakeholders(search=bulk_search, page_size=20)
                people = result.get("stakeholders", [])
            except Exception as e:
                st.error(str(e))
                people = []

            if people:
                import pandas as pd
                df = pd.DataFrame(people)[["id", "emp_id", "full_name", "department", "org_level", "assigned_auditor"]]
                st.caption(f"{len(people)} results")

                sel = st.dataframe(
                    df.drop(columns=["id", "emp_id"]).rename(columns={
                        "full_name": "Name", "department": "Department",
                        "org_level": "Level", "assigned_auditor": "Currently assigned to"
                    }),
                    use_container_width=True, hide_index=True,
                    on_select="rerun", selection_mode="single-row",
                    key="bulk_df"
                )

                if sel and sel.selection.rows:
                    idx = sel.selection.rows[0]
                    selected_manager = df.iloc[idx]
                    st.success(f"Selected: **{selected_manager['full_name']}** (Level {selected_manager['org_level']}, {selected_manager['department']})")
            elif bulk_search:
                st.info("No results found.")

        if selected_manager is not None:
            st.markdown("---")
            auditor_options = {a["full_name"]: a["id"] for a in auditors}
            selected_auditor = st.selectbox("Assign to auditor", list(auditor_options.keys()), key="bulk_auditor")
            include_subtree = st.checkbox(
                "Include full subtree (all levels below)",
                value=False,
                help="Unchecked = direct reports only. Checked = everyone below this manager.",
                key="bulk_subtree"
            )
            reason = st.text_input("Assignment reason (optional)", key="bulk_reason")

            if st.button("Run bulk assignment"):
                try:
                    result = bulk_assign({
                        "manager_emp_id": selected_manager["emp_id"],
                        "auditor_id": auditor_options[selected_auditor],
                        "include_subtree": include_subtree,
                        "assignment_reason": reason or None
                    })
                    st.success(f"Assigned {result['assigned']} stakeholders to {selected_auditor}.")
                except Exception as e:
                    st.error(f"Bulk assignment failed: {e}")

    # ── Tab 4: Workday Upload ───────────────────────────────────────────────
    with tab4:
        st.markdown("#### Load new Workday data")
        st.caption("Upload a Workday CSV file to update the org. File must be named workday_YYYY-MM-DD.csv")

        uploaded = st.file_uploader(
            "Choose Workday CSV file",
            type=["csv"],
            help="File must follow naming convention: workday_YYYY-MM-DD.csv"
        )

        if uploaded:
            # Validate filename format
            import re
            if not re.search(r"\d{4}-\d{2}-\d{2}", uploaded.name):
                st.error("Filename must contain a date in YYYY-MM-DD format, e.g. workday_2025-06-01.csv")
            else:
                st.info(f"File ready: **{uploaded.name}** ({uploaded.size:,} bytes)")

                if st.button("Run ingestion"):
                    # Save file to data directory
                    save_path = os.path.join("data", uploaded.name)
                    with open(save_path, "wb") as f:
                        f.write(uploaded.getvalue())

                    with st.spinner("Running ingestion..."):
                        try:
                            result = subprocess.run(
                                ["python", "-m", "ingestion.run", save_path],
                                capture_output=True, text=True, timeout=120
                            )
                            if result.returncode == 0:
                                st.success("Ingestion complete.")
                                st.code(result.stdout)
                            else:
                                st.error("Ingestion failed.")
                                st.code(result.stderr)
                        except subprocess.TimeoutExpired:
                            st.error("Ingestion timed out after 2 minutes.")
                        except Exception as e:
                            st.error(f"Error: {e}")

    # ── Tab 5: Audit Log ────────────────────────────────────────────────────
    with tab5:
        st.markdown("#### Audit log")
        st.caption("All write actions across the system.")

        import requests as req
        from dotenv import load_dotenv
        load_dotenv()

        try:
            from api_client import get
            logs = get("/audit-log/")
        except Exception:
            logs = []

        if not logs:
            st.info("No audit log entries yet. Actions will appear here as users interact with the system.")
        else:
            import pandas as pd
            df = pd.DataFrame(logs)
            st.dataframe(df, use_container_width=True, hide_index=True)