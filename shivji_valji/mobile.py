"""Supervisor mobile / offline PWA backend (R057-R063)."""
import base64
import json

import frappe
from frappe.utils import nowdate


@frappe.whitelist()
def bootstrap():
	"""Everything the supervisor app needs cached for offline use."""
	sheds = frappe.get_all("Shed", filters={"status": ["in", ["Mobilising", "Live", "Extension", "Dismantling"]]}, fields=["name", "shed_name", "plant", "customer"])
	emps = frappe.get_all("Employee", filters={"status": "Active"}, fields=["name", "employee_name", "custom_file_complete"])
	return {"csrf": frappe.sessions.get_csrf_token(), "user": frappe.session.user, "sheds": sheds, "employees": emps, "purposes": ["Survey", "Mobilisation", "Progress Check", "Measurement", "Quality Audit", "Collection Visit", "Handover", "Dismantling", "Other"],
		"stages": ["Mobilisation", "Erection", "Anchoring", "Handover", "Dismantling", "Maintenance"]}


def _save_photo(b64, name, dt, dn):
	if not b64:
		return None
	data = base64.b64decode(b64.split(",")[-1])
	f = frappe.get_doc({"doctype": "File", "file_name": name, "attached_to_doctype": dt, "attached_to_name": dn, "content": data, "is_private": 0}).insert(ignore_permissions=True)
	return f.file_url


@frappe.whitelist()
def sync(items):
	"""Idempotent sync: each item has a client_id; re-sending never duplicates."""
	items = json.loads(items) if isinstance(items, str) else items
	done = []
	for it in items:
		cid, kind, p = it.get("client_id"), it.get("type"), it.get("payload") or {}
		try:
			if frappe.db.exists("Site Sync Log", cid):
				done.append(cid)
				continue
			if kind == "diary":
				d = frappe.get_doc({"doctype": "Site Diary Entry", "shed": p["shed"], "activity": p["activity"], "logged_at": p.get("captured_at") or frappe.utils.now(), "latitude": p.get("lat"), "longitude": p.get("lng")})
				d.insert()
				url = _save_photo(p.get("photo"), f"diary-{cid}.jpg", "Site Diary Entry", d.name)
				if url:
					d.db_set("photo", url)
			elif kind == "report":
				d = frappe.get_doc({"doctype": "Site Daily Report", "shed": p["shed"], "report_date": p.get("date") or nowdate(), "area_done_today": p.get("area_today"), "cumulative_area": p.get("area_cum"), "stage": p.get("stage"),
					"remarks": p.get("remarks"), "extra_work": 1 if p.get("extra_work") else 0, "extra_work_note": p.get("extra_note"), "headcount": p.get("headcount")})
				for e in p.get("crew") or []:
					d.append("crew", {"employee": e, "present": 1, "shed": p["shed"]})
				d.insert()
				url = _save_photo(p.get("photo"), f"report-{cid}.jpg", "Site Daily Report", d.name)
				if url:
					d.append("photos", {"photo": url, "caption": "Daily photo", "latitude": p.get("lat"), "longitude": p.get("lng")})
					d.save()
				d.submit()
			elif kind == "checkin":
				d = frappe.get_doc({"doctype": "Site Visit Log", "shed": p.get("shed"), "purpose": p["purpose"], "latitude": p.get("lat"), "longitude": p.get("lng"), "check_in": p.get("captured_at") or frappe.utils.now(), "notes": p.get("notes")})
				d.insert()
			frappe.get_doc({"doctype": "Site Sync Log", "client_id": cid, "kind": kind, "ref": d.name}).insert(ignore_permissions=True)
			frappe.db.commit()
			done.append(cid)
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Supervisor sync failed {kind} {cid}")
	return {"synced": done}
