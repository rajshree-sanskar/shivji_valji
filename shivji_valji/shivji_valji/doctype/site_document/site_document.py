import frappe
from frappe.model.document import Document
from frappe.utils import nowdate

TEMPLATES = {
	"Work Completion Certificate": "<h3>Work Completion Certificate</h3><p>This certifies that erection of {shed_name} ({area} sq ft) at {plant} for {customer} was completed on {today}.</p>",
	"Handover Certificate": "<h3>Handover Certificate</h3><p>{shed_name} ({area} sq ft) at {plant} is handed over to {customer} on {today} in good condition.</p>",
	"Balance Material Note": "<h3>Balance Material Note</h3><p>Balance material at {plant} for shed {shed_name} as on {today}: ________</p>",
	"Repair Certificate": "<h3>Repair Certificate</h3><p>Repairs carried out on {shed_name} at {plant} on {today}: ________</p>",
}


class SiteDocument(Document):
	def validate(self):
		if not self.content:
			sh = frappe.get_doc("Shed", self.shed)
			self.content = TEMPLATES[self.doc_type].format(shed_name=sh.shed_name, area=sh.area_sqft, plant=sh.plant, customer=sh.customer, today=nowdate())
		if self.status in ("Signed", "Filed") and not (self.signed_copy or self.client_sign):
			frappe.throw("Attach the signed copy (or capture client signature) before marking Signed")
		if self.status == "Signed" and not self.signed_on:
			self.signed_on = nowdate()

	def on_update(self):
		if self.status in ("Signed", "Filed") and self.doc_type in ("Handover Certificate", "Work Completion Certificate"):
			so = frappe.db.get_value("Shed", self.shed, "sales_order")
			if so:
				from shivji_valji.billing import fire_milestone_event
				fire_milestone_event(so, "On Handover" if self.doc_type == "Handover Certificate" else "Completion", "Site Document", self.name)
