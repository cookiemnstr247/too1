import streamlit as st
from datetime import date, timedelta
from api_client import (get_stakeholders, get_profile, assign_stakeholder,
                             add_note, update_note, delete_note, log_interaction,
                             add_tag, remove_tag, get_tags, delete_interaction,
                             check_duplicate, get_auditors, grant_note_access)


def render(user):
    st.markdown('<p class="main-title">Org Browser</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">Browse the org, assign stakeholders, log interactions</p>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        search = st.text_input("Search by name or email", placeholder="Type at least 5 characters...", key="ob_search")
    with col2:
        level_filter = st.selectbox("Org level", ["All", 0, 1, 2, 3, 4, 5])
    with col3:
        dept_filter = st.text_input("Department", placeholder="All departments")

    if "ob_selected_id" not in st.session_state:
        st.session_state.ob_selected_id = None
    if "ob_page" not in st.session_state:
        st.session_state.ob_page = 1

    if st.session_state.ob_selected_id:
        if st.button("← Back to search results"):
            st.session_state.ob_selected_id = None
            st.rerun()
        _show_profile(st.session_state.ob_selected_id, user)
        return

    has_search = len(search) >= 5
    has_filter = level_filter != "All" or dept_filter

    if not has_search and not has_filter:
        st.info("Type at least 5 characters to search, or apply a filter to browse.")
        return

    with st.spinner("Loading..."):
        params = {
            "search": search if has_search else "",
            "page_size": 50,
            "page": st.session_state.ob_page
        }
        if level_filter != "All":
            params["org_level"] = level_filter
        if dept_filter:
            params["department"] = dept_filter

        try:
            result = get_stakeholders(**params)
            people = result.get("stakeholders", [])
            total = result.get("total", 0)
            last_refresh = result.get("last_refresh")
        except Exception as e:
            st.error(f"Could not load org: {e}")
            return

    if last_refresh:
        st.caption(f"Data last refreshed from Workday: {last_refresh}")

    if not people:
        st.info("No results found.")
        return

    st.caption(f"Showing {len(people)} of {total} results")

    import pandas as pd
    df = pd.DataFrame(people)[["id", "full_name", "email", "department", "org_level", "assigned_auditor", "last_contact"]]
    df["last_contact"] = pd.to_datetime(df["last_contact"], errors="coerce").dt.date

    selected = st.dataframe(
        df.drop(columns=["id"]).rename(columns={
            "full_name": "Name", "email": "Email", "department": "Department",
            "org_level": "Level", "assigned_auditor": "Assigned To", "last_contact": "Last Contact"
        }),
        use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row"
    )

    if selected and selected.selection.rows:
        idx = selected.selection.rows[0]
        st.session_state.ob_selected_id = int(df.iloc[idx]["id"])
        st.session_state.ob_page = 1
        st.rerun()

    if total > 50:
        pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
        with pcol1:
            if st.session_state.ob_page > 1:
                if st.button("← Previous"):
                    st.session_state.ob_page -= 1
                    st.rerun()
        with pcol2:
            total_pages = (total + 49) // 50
            st.caption(f"Page {st.session_state.ob_page} of {total_pages}")
        with pcol3:
            if st.session_state.ob_page < total_pages:
                if st.button("Next →"):
                    st.session_state.ob_page += 1
                    st.rerun()


def _show_profile(stakeholder_id: int, user: dict, show_back: bool = True):
    st.markdown("---")
    with st.spinner("Loading profile..."):
        try:
            p = get_profile(stakeholder_id, requesting_user_id=user["id"])
        except Exception as e:
            st.error(f"Could not load profile: {e}")
            return

    if show_back and st.button("← Back", key=f"back_{stakeholder_id}"):
        st.session_state.ob_selected_id = None
        st.session_state.pop("dash_selected_id", None)
        st.rerun()

    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown(f"### {p['full_name']}")
        status = p.get("status", "active")
        if status == "inactive":
            st.warning("⚠️ This person is no longer in the organisation (inactive)")
        st.markdown(f"**{p['department']}** · {p['team']} · Level {p['org_level']}")
        st.markdown(f"📧 {p['email']}")
        if p.get("manager_name"):
            st.markdown(f"Reports to: **{p['manager_name']}**")
    with col2:
        assigned = p.get("assigned_auditor")
        if assigned:
            st.success(f"Assigned to: {assigned}")
        else:
            st.warning("Not yet assigned")
            if st.button("Assign to me", key=f"assign_{stakeholder_id}"):
                assign_stakeholder({"stakeholder_id": stakeholder_id, "auditor_id": user["id"]})
                st.success("Assigned successfully.")

    # Tags
    st.markdown("**Tags**")
    tags = p.get("tags", [])
    if tags:
        tag_row = st.columns(min(len(tags), 6))
        for i, tag in enumerate(tags):
            with tag_row[i % 6]:
                if st.button(f"✕ {tag['label']}", key=f"rmtag_{tag['id']}_{stakeholder_id}"):
                    if st.session_state.get(f"confirm_rmtag_{tag['id']}"):
                        remove_tag(stakeholder_id, tag["id"])
                        st.session_state.pop(f"confirm_rmtag_{tag['id']}", None)
                        st.rerun()
                    else:
                        st.session_state[f"confirm_rmtag_{tag['id']}"] = True
                        st.warning(f"Click again to remove '{tag['label']}'")

    try:
        all_tags = get_tags()
        existing_labels = [t["label"] for t in tags]
        available = [t["label"] for t in all_tags if t["label"] not in existing_labels]
    except Exception:
        available = []

    tcol1, tcol2 = st.columns([2, 1])
    with tcol1:
        selected_existing = st.selectbox(
            "Select existing tag",
            ["— type new below —"] + available,
            key=f"existing_tag_{stakeholder_id}"
        ) if available else "— type new below —"
        new_tag_text = st.text_input("Or type new tag", key=f"newtag_{stakeholder_id}", placeholder="e.g. SOX SME")
    with tcol2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Add tag", key=f"addtag_{stakeholder_id}"):
            label = new_tag_text.strip() if new_tag_text.strip() else (
                selected_existing if selected_existing != "— type new below —" else None
            )
            if label:
                add_tag({"stakeholder_id": stakeholder_id, "label": label, "added_by": user["id"]})
                st.rerun()

    st.markdown("---")
    ncol, icol = st.columns(2)

    # Notes
    with ncol:
        st.markdown("**Notes**")
        for note in p.get("notes", []):
            sensitive_label = " 🔒" if note.get("is_sensitive") else ""
            with st.expander(f"{note['author']} · {str(note['created_at'])[:10]}{sensitive_label}"):
                edited = st.text_area("", value=note["note_text"], key=f"note_{note['id']}")
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Save", key=f"savenote_{note['id']}"):
                        update_note(note["id"], edited, updated_by=user["id"])
                        st.success("Saved.")
                with c2:
                    if st.button("Delete", key=f"delnote_{note['id']}"):
                        if st.session_state.get(f"confirm_del_note_{note['id']}"):
                            delete_note(note["id"], deleted_by=user["id"])
                            st.session_state.pop(f"confirm_del_note_{note['id']}", None)
                            st.rerun()
                        else:
                            st.session_state[f"confirm_del_note_{note['id']}"] = True
                            st.warning("Click Delete again to confirm.")

        # New note with sensitivity
        new_note = st.text_area("New note", key=f"newnote_{stakeholder_id}",
                                 placeholder="Add context, observations, relationship notes...")
        note_sensitive = st.checkbox("Mark as sensitive 🔒", key=f"note_sensitive_{stakeholder_id}")

        # Nominated readers for sensitive notes
        nominated = []
        if note_sensitive:
            try:
                auditors = get_auditors()
                reader_options = {a["full_name"]: a["id"] for a in auditors if a["id"] != user["id"]}
                selected_readers = st.multiselect(
                    "Who else can see this note",
                    list(reader_options.keys()),
                    key=f"note_readers_{stakeholder_id}"
                )
                nominated = [reader_options[r] for r in selected_readers]
            except Exception:
                pass

        if st.button("Add note", key=f"addnote_{stakeholder_id}"):
            if new_note.strip():
                add_note({
                    "stakeholder_id": stakeholder_id,
                    "author_id": user["id"],
                    "note_text": new_note,
                    "is_sensitive": note_sensitive,
                    "nominated_readers": nominated
                })
                st.rerun()

    # Interactions
    with icol:
        st.markdown("**Interactions**")
        for ix in p.get("interactions", []):
            sensitive_label = " 🔒" if ix.get("is_sensitive") else ""
            sentiment = f" · {ix['sentiment']}" if ix.get("sentiment") else ""
            with st.expander(f"{ix['interaction_type'].title()} · {ix['occurred_at']} · {ix['logged_by']}{sentiment}{sensitive_label}"):
                if ix.get("notes"):
                    st.caption(ix["notes"])
                if ix.get("topics_discussed"):
                    st.markdown(f"**Topics:** {ix['topics_discussed']}")
                if ix.get("commitments"):
                    st.markdown(f"**Commitments:** {ix['commitments']}")
                if ix.get("risk_signals"):
                    st.markdown(f"**Risk signals:** {ix['risk_signals']}")
                if st.button("Delete", key=f"delix_{ix['id']}"):
                    if st.session_state.get(f"confirm_del_ix_{ix['id']}"):
                        delete_interaction(ix["id"], user["id"])
                        st.session_state.pop(f"confirm_del_ix_{ix['id']}", None)
                        st.rerun()
                    else:
                        st.session_state[f"confirm_del_ix_{ix['id']}"] = True
                        st.warning("Click again to confirm deletion.")

        with st.expander("Log new interaction"):
            itype = st.selectbox("Type", ["meeting", "walkthrough", "other"], key=f"itype_{stakeholder_id}")
            idate = st.date_input("Date", key=f"idate_{stakeholder_id}",
                                   min_value=date.today() - timedelta(days=730),
                                   max_value=date.today() + timedelta(days=30))
            sentiment = st.selectbox("Overall sentiment", ["", "Productive", "Neutral", "Guarded", "Concerned"],
                                      key=f"isentiment_{stakeholder_id}")
            ix_sensitive = st.checkbox("Mark as sensitive 🔒", key=f"ix_sensitive_{stakeholder_id}")

            # Nominated readers for sensitive interactions
            ix_nominated = []
            if ix_sensitive:
                try:
                    auditors = get_auditors()
                    reader_options = {a["full_name"]: a["id"] for a in auditors if a["id"] != user["id"]}
                    selected_readers = st.multiselect(
                        "Who else can see this interaction",
                        list(reader_options.keys()),
                        key=f"ix_readers_{stakeholder_id}"
                    )
                    ix_nominated = [reader_options[r] for r in selected_readers]
                except Exception:
                    pass

            inotes = st.text_area("General notes", key=f"inotes_{stakeholder_id}")

            extra = {}
            if itype == "meeting":
                extra["topics_discussed"] = st.text_area("Topics discussed", key=f"topics_{stakeholder_id}")
                extra["key_information"] = st.text_area("Key information learned", key=f"keyinfo_{stakeholder_id}")
                extra["commitments"] = st.text_area("Commitments from management", key=f"commits_{stakeholder_id}")
                extra["risk_signals"] = st.text_area("Risk signals noted", key=f"risks_{stakeholder_id}")
                extra["next_steps"] = st.text_area("Next steps", key=f"nextsteps_{stakeholder_id}")
            elif itype == "walkthrough":
                extra["process_area"] = st.text_input("Process / control area", key=f"procarea_{stakeholder_id}")
                extra["control_owner_confirmed"] = st.checkbox("Control owner confirmed", key=f"ctrlowner_{stakeholder_id}")
                extra["documentation_reviewed"] = st.checkbox("Documentation reviewed", key=f"docrev_{stakeholder_id}")
                extra["gaps_noted"] = st.text_area("Gaps or concerns noted", key=f"gaps_{stakeholder_id}")
                extra["design_assessment"] = st.selectbox("Design assessment",
                    ["", "Effective", "Needs improvement", "Ineffective"],
                    key=f"design_{stakeholder_id}")
            else:
                extra["key_information"] = st.text_area("Key outcomes", key=f"keyinfo_other_{stakeholder_id}")
                extra["next_steps"] = st.text_area("Follow ups", key=f"nextsteps_other_{stakeholder_id}")

            if st.button("Log interaction", key=f"logix_{stakeholder_id}"):
                dup = check_duplicate(stakeholder_id, idate, itype)
                if dup.get("duplicate") and not st.session_state.get(f"dup_confirmed_{stakeholder_id}"):
                    st.session_state[f"dup_confirmed_{stakeholder_id}"] = True
                    st.warning(f"A {itype} with this person on {idate} already exists. Click Log again to confirm.")
                else:
                    st.session_state.pop(f"dup_confirmed_{stakeholder_id}", None)
                    log_interaction({
                        "stakeholder_id": stakeholder_id,
                        "logged_by": user["id"],
                        "interaction_type": itype,
                        "notes": inotes,
                        "occurred_at": str(idate),
                        "sentiment": sentiment or None,
                        "is_sensitive": ix_sensitive,
                        "nominated_readers": ix_nominated,
                        **extra
                    })
                    st.success("Interaction logged.")
