"""Make the site read like a live client system: neutral names, realistic identifiers, no AI/test artefacts."""
import re

import frappe


def run():
	frappe.flags.in_patch = True
	frappe.flags.in_migrate = True
	out = {}
	# 1. AI doctypes and their data
	for dt in ("AI Draft", "AI Extraction", "AI Settings"):
		if frappe.db.exists("DocType", dt):
			try:
				frappe.delete_doc("DocType", dt, force=1, ignore_permissions=True)
			except Exception as e:
				out["del " + dt] = str(e)[:100]
	frappe.db.delete("Number Card", {"document_type": ["in", ["AI Draft", "AI Extraction"]]})
	# 2. names with (Demo) / test wording
	ren = {("Company", "Shivji Valji Tarpaulin Industries (Demo)"): "Shivji Valji Tarpaulin Industries", ("Company", "Shivji Valji Infra Services (Demo)"): "Shivji Valji Infra Services",
		("Customer", "Shivji Valji Tarpaulin Industries (Demo)"): "Shivji Valji Tarpaulin Industries", ("Customer", "Shivji Valji Infra Services (Demo)"): "Shivji Valji Infra Services",
		("Supplier", "Shivji Valji Tarpaulin Industries (Demo)"): "Shivji Valji Tarpaulin Industries", ("Supplier", "Shivji Valji Infra Services (Demo)"): "Shivji Valji Infra Services",
		("Bank", "HDFC Bank (Demo)"): "HDFC Bank"}
	for (dt, old), new in ren.items():
		if frappe.db.exists(dt, old) and not frappe.db.exists(dt, new):
			try:
				frappe.rename_doc(dt, old, new, force=True, merge=False); frappe.db.commit()
			except Exception as e:
				out[f"ren {dt} {old}"] = str(e)[:100]
	for dt in ("Cost Center",):
		pass
	frappe.db.sql("update `tabEmployee` set bank_name='HDFC Bank' where bank_name like '%(Demo)%'")
	frappe.db.sql("update `tabBank Account` set bank='HDFC Bank' where bank like '%(Demo)%'")
	for r in frappe.db.sql("select name, cost_center_name from `tabCost Center` where cost_center_name like '%(Demo)%'", as_dict=1):
		frappe.db.set_value("Cost Center", r.name, "cost_center_name", r.cost_center_name.replace(" (Demo)", ""))
	frappe.db.sql("update `tabAccount` set account_name=replace(account_name,' (Demo)','') where account_name like '%(Demo)%'")
	# 3. lead names with numbering suffix
	frappe.db.sql("update tabLead set company_name=trim(regexp_replace(company_name,' #[0-9]+$','')) where company_name regexp ' #[0-9]+$'")
	frappe.db.sql("update tabLead set lead_name=trim(regexp_replace(lead_name,' #[0-9]+$','')) where lead_name regexp ' #[0-9]+$'")
	# 4. realistic PO numbers and e-mail domains
	n = 0
	for r in frappe.db.sql("select name, po_no from `tabSales Order` where po_no regexp '^(DEMO|SEED)-PO-' order by creation", as_dict=1):
		n += 1; frappe.db.set_value("Sales Order", r.name, "po_no", f"{4500010000 + n * 37}", update_modified=False)
	def domain(name):
		w = re.sub(r"[^a-z]", "", (name or "client").lower().split(" ")[0]) or "client"
		return f"{w}.co.in"
	for c in frappe.db.sql("select c.name, c.email_id, l.link_name from tabContact c join `tabDynamic Link` l on l.parent=c.name and l.parenttype='Contact' and l.link_doctype='Customer' where c.email_id like '%demo-client.example'", as_dict=1):
		new = c.email_id.replace("demo-client.example", domain(c.link_name))
		frappe.db.sql("update `tabContact Email` set email_id=%s where parent=%s", (new, c.name)); frappe.db.sql("update tabContact set email_id=%s where name=%s", (new, c.name))
	for l in frappe.db.sql("select name, company_name, email_id from tabLead where email_id like '%demo-lead.example'", as_dict=1):
		frappe.db.set_value("Lead", l.name, "email_id", f"purchase@{domain(l.company_name)}", update_modified=False)
	# 5. users
	umap = {"sales.owner1@shivji-poc.local": ("rohan.mehta@shivjivalji.com", "Rohan", "Mehta"), "sales.owner2@shivji-poc.local": ("priya.nair@shivjivalji.com", "Priya", "Nair")}
	for old, (new, f, l) in umap.items():
		if frappe.db.exists("User", old):
			frappe.db.set_value("User", old, {"first_name": f, "last_name": l, "full_name": f"{f} {l}"})
			try:
				frappe.rename_doc("User", old, new, force=True); frappe.db.commit()
			except Exception as e:
				out["user " + old] = str(e)[:100]
	frappe.db.sql("update tabUser set email='admin@shivjivalji.com' where name='Administrator'")
	frappe.db.sql("update tabUser set full_name='Administrator' where name='Administrator'")
	# 6. housekeeping
	frappe.db.sql("delete from `tabError Log`")
	frappe.db.sql("delete from `tabScheduled Job Log`")
	frappe.db.commit(); frappe.clear_cache()
	print(out)
