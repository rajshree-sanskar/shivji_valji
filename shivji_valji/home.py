import frappe
from frappe.utils import flt, getdate, nowdate


@frappe.whitelist()
def data():
	today = getdate(nowdate()); first = today.replace(day=1)
	live = frappe.db.sql("select count(*), coalesce(sum(area_sqft),0) from `tabShed` where status in ('Live','Extension')")[0]
	rev = frappe.db.sql("select coalesce(sum(base_net_total),0) from `tabSales Invoice` where docstatus=1 and is_return=0 and posting_date>=%s", first)[0][0]
	out = frappe.db.sql("select coalesce(sum(outstanding_amount),0) from `tabSales Invoice` where docstatus=1")[0][0]
	ind = frappe.db.sql("select industry, count(*) c from `tabCustomer` where ifnull(industry,'')!='' and disabled=0 group by industry order by c desc limit 14", as_dict=True)
	prod = {r.product: r.c for r in frappe.db.sql("select product, count(*) c from `tabShed` where status in ('Live','Extension') group by product", as_dict=True)}
	return {"live": live[0], "area": flt(live[1]), "rev": flt(rev), "out": flt(out), "industries": ind, "products": prod,
		"customers": frappe.db.count("Customer", {"disabled": 0}), "ending": frappe.db.count("Shed", {"status": ["in", ["Live", "Extension"]], "days_to_end": ["<=", 30]})}
