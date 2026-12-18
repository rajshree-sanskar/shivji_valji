import frappe
from frappe.utils import add_days, getdate
from shivji_valji.setup.seed_common import *


@safe("value-added invoices")
def run():
	for code, name, hsn in (("SVC-MOB-001", "Mobilisation & Demobilisation Charges", "995411"), ("SVC-FRT-001", "Freight & Transport Charges", "996511"), ("SVC-RPR-001", "Repair & Extra Work Charges", "998599")):
		if not frappe.db.exists("Item", code):
			frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "item_group": "Services", "stock_uom": "Nos", "is_stock_item": 0, "gst_hsn_code": hsn, "custom_tracking": "Consumable"}).insert()
	n = 0
	for sh in frappe.get_all("Shed", fields=["name", "customer", "plant", "start_date", "end_date", "area_sqft"], order_by="creation"):
		if not sh.start_date or frappe.db.exists("Sales Invoice", {"custom_shed": sh.name, "custom_charge_type": "Mob/Demob"}):
			continue
		plan = [("Mob/Demob", "SVC-MOB-001", sh.area_sqft * R.choice([1.2, 1.5, 1.8]), 0)]
		if R.random() < .7: plan.append(("Transport", "SVC-FRT-001", R.randint(18, 90) * 1000, R.randint(10, 40)))
		if R.random() < .45: plan.append(("Repair", "SVC-RPR-001", R.randint(6, 40) * 1000, R.randint(45, 120)))
		for ct, item, amt, off in plan:
			d = add_days(getdate(sh.start_date), off)
			if d > TODAY: continue
			try:
				si = frappe.get_doc({"doctype": "Sales Invoice", "customer": sh.customer, "company": CO, "posting_date": d, "set_posting_time": 1, "due_date": add_days(d, 30), "custom_plant": sh.plant, "custom_shed": sh.name, "custom_charge_type": ct,
					"custom_bill_from": sh.start_date, "custom_bill_to": sh.end_date, "items": [{"item_code": item, "qty": 1, "rate": round(amt, 2)}]})
				si.flags.ignore_mandatory = True
				si.insert(); si.submit(); n += 1
				if (TODAY - d).days > 35 and R.random() < .7:
					from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
					pe = get_payment_entry("Sales Invoice", si.name); pe.custom_plant = sh.plant; pe.custom_shed = sh.name; pe.reference_no = f"UTR{R.randint(10**9, 10**10-1)}"
					pe.posting_date = pe.reference_date = min(add_days(d, R.randint(20, 50)), TODAY); pe.insert(); pe.submit()
					frappe.db.set_value("Payment Entry", pe.name, "workflow_state", "Approved")
				frappe.db.commit()
			except Exception as e:
				frappe.db.rollback(); print("  skip", sh.name, ct, str(e)[:110])
	return n
