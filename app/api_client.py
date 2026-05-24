import requests
import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BASE = os.getenv("API_BASE_URL", "http://localhost:8000")


def _headers():
    token = st.session_state.get("token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def get(path, **params):
    r = requests.get(f"{BASE}{path}", params=params, headers=_headers())
    r.raise_for_status()
    return r.json()


def post(path, data):
    r = requests.post(f"{BASE}{path}", json=data, headers=_headers())
    r.raise_for_status()
    return r.json()


def put(path, data):
    r = requests.put(f"{BASE}{path}", json=data, headers=_headers())
    r.raise_for_status()
    return r.json()


def delete(path):
    r = requests.delete(f"{BASE}{path}", headers=_headers())
    r.raise_for_status()
    return r.json()


# Auth
def login(email, password):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": password})
    r.raise_for_status()
    return r.json()

def logout(token):
    return post(f"/auth/logout", {"token": token})

def change_password(user_id, current_password, new_password):
    return post("/auth/change-password", {
        "user_id": user_id,
        "current_password": current_password,
        "new_password": new_password
    })

def admin_reset_password(admin_id, target_id):
    return post("/auth/admin/reset-password", {
        "admin_user_id": admin_id,
        "target_user_id": target_id
    })

# Stakeholders
def get_stakeholders(search="", org_level=None, department="", page=1, page_size=50):
    params = {"search": search, "page": page, "page_size": page_size}
    if org_level is not None:
        params["org_level"] = org_level
    if department:
        params["department"] = department
    return get("/stakeholders/", **params)

def get_profile(sid, requesting_user_id=None):
    params = {}
    if requesting_user_id:
        params["requesting_user_id"] = requesting_user_id
    return get(f"/stakeholders/{sid}/profile", **params)

def get_my_stakeholders(uid):       return get(f"/stakeholders/my/{uid}")
def export_stakeholders():          return get("/stakeholders/export")

# Coverage
def get_my_dashboard(uid):          return get(f"/coverage/dashboard/{uid}")
def get_dept_coverage():            return get("/coverage/departments")

# Tasks
def get_tasks(uid):                 return get(f"/tasks/{uid}")
def complete_task(tid):             return post(f"/tasks/{tid}/done", {})
def dismiss_task(tid):              return post(f"/tasks/{tid}/dismiss", {})

# Org changes
def get_org_changes(reviewed=False):return get("/org-changes/", reviewed=reviewed)
def review_change(cid, uid):        return post(f"/org-changes/{cid}/review", {"reviewed_by": uid})

# Tags
def get_tags():                     return get("/tags/")
def add_tag(data):                  return post("/tags/", data)
def remove_tag(sid, tid):           return delete(f"/tags/{sid}/{tid}")

# Interactions
def get_interaction_types():        return get("/interactions/types")
def check_duplicate(sid, date, itype): return get("/interactions/check-duplicate",
                                            stakeholder_id=sid,
                                            occurred_at=str(date),
                                            interaction_type=itype)
def log_interaction(data):          return post("/interactions/", data)
def delete_interaction(iid, deleted_by): return delete(f"/interactions/{iid}?deleted_by={deleted_by}")
def grant_note_access(data):        return post("/interactions/notes/grant-access", data)

# Notes
def add_note(data):                 return post("/interactions/notes", data)
def update_note(nid, text, updated_by=None):
    params = {"note_text": text}
    url = f"/interactions/notes/{nid}"
    if updated_by:
        url += f"?updated_by={updated_by}"
    return put(url, params)
def delete_note(nid, deleted_by=None):
    url = f"/interactions/notes/{nid}"
    if deleted_by:
        url += f"?deleted_by={deleted_by}"
    return delete(url)

# Assignments
def assign_stakeholder(data):       return post("/assignments/", data)
def bulk_assign(data):              return post("/assignments/bulk", data)
def get_auditors():                 return get("/assignments/auditors")
def update_user_flags(data):        return put("/assignments/user-flags", data)
def lookup_user(email):             return get("/assignments/auditor/lookup", email=email)
