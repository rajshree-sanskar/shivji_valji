import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

SHED_LINK = dict(label="Shed", fieldtype="Link", options="Shed", fieldname="custom_shed")
PLANT_LINK = dict(label="Plant / Site", fieldtype="Link", options="Client Plant", fieldname="custom_plant")
GEO = lambda after: [dict(fieldname="custom_latitude", label="Latitude", fieldtype="Float", precision="6", insert_after=after),
	dict(fieldname="custom_longitude", label="Longitude", fieldtype="Float", precision="6", insert_after="custom_latitude")]


def with_after(d, after):
	return {**d, "insert_after": after}


def run():
	cf = {
		"Customer": [
			dict(fieldname="custom_supply_only", label="Supply-only Client", fieldtype="Check", insert_after="custom_health"),
			dict(fieldname="custom_interest_rate", label="Late-payment Interest % p.a.", fieldtype="Percent", insert_after="custom_last_contact"),
			dict(fieldname="custom_health_reason", label="Health Signals", fieldtype="Small Text", insert_after="custom_approved_by", read_only=1),
			dict(fieldname="custom_contract_ref", label="Contract Terms Allow Late Interest", fieldtype="Check", insert_after="custom_interest_rate"),
		],
		"Contact": [
			dict(fieldname="sv_sec", label="Relationship", fieldtype="Section Break", insert_after="designation"),
			dict(fieldname="custom_role", label="Role", fieldtype="Select", options="\nDecision Maker\nProcurement\nPlant Head\nAccounts\nOther", insert_after="sv_sec", in_list_view=1),
			dict(fieldname="custom_last_contact", label="Last Contact Date", fieldtype="Date", insert_after="custom_role"),
			dict(fieldname="custom_cadence_days", label="Touch Cadence (days)", fieldtype="Int", insert_after="custom_last_contact"),
			dict(fieldname="custom_left_company", label="Has Left the Company", fieldtype="Check", insert_after="custom_cadence_days"),
			dict(fieldname="custom_new_company", label="Moved To", fieldtype="Data", insert_after="custom_left_company"),
		],
		"Lead": GEO("custom_wording") + [
			dict(fieldname="custom_score", label="Lead Score", fieldtype="Int", read_only=1, insert_after="custom_tier"),
			dict(fieldname="custom_urgency", label="Urgency", fieldtype="Select", options="Low\nMedium\nHigh", default="Medium", insert_after="custom_language"),
			dict(fieldname="custom_respond_by", label="Respond By", fieldtype="Datetime", read_only=1, insert_after="custom_score"),
			dict(fieldname="custom_visit_by", label="Site Visit By", fieldtype="Date", read_only=1, insert_after="custom_respond_by"),
			dict(fieldname="custom_first_reply_sent", label="First Reply Sent", fieldtype="Check", read_only=1, insert_after="custom_visit_by"),
		],
		"Opportunity": [
			with_after(PLANT_LINK, "party_name"),
			dict(fieldname="custom_trigger", label="Created Because", fieldtype="Select", options="\nManual\nContract Ending\nNew Plant of Same Group\nSupply-only Upsell", insert_after="custom_plant"),
			dict(fieldname="custom_source_shed", label="Source Shed", fieldtype="Link", options="Shed", insert_after="custom_trigger"),
		],
		"Quotation": [
			dict(fieldname="custom_quote_status", label="Quote Status", fieldtype="Select", options="Draft\nSent\nRevised\nWon\nLost", default="Draft", insert_after="custom_version", in_standard_filter=1, read_only=1),
			dict(fieldname="custom_pricing_band", label="Pricing Band", fieldtype="Select", options="\nAt / Above Target\nBelow Target\nBelow Floor", insert_after="custom_quote_status", read_only=1, in_standard_filter=1),
			dict(fieldname="custom_pricing_reason", label="Reason for Deviation", fieldtype="Small Text", insert_after="custom_pricing_band"),
			dict(fieldname="custom_owner_user", label="Account Owner", fieldtype="Link", options="User", insert_after="custom_pricing_reason"),
		],
		"Sales Order": [
			dict(fieldname="custom_po_history", label="PO Stage History", fieldtype="Table", options="PO Stage History", insert_after="custom_pending_with"),
			dict(fieldname="custom_po_version", label="PO Version", fieldtype="Int", default="1", insert_after="custom_po_stage"),
			dict(fieldname="custom_stage_since", label="In Stage Since", fieldtype="Date", read_only=1, insert_after="custom_po_version"),
			dict(fieldname="custom_early_start", label="Early Start Approval", fieldtype="Link", options="Early Start Approval", insert_after="custom_handover_signed", read_only=1),
			dict(fieldname="custom_owner_user", label="Account Owner", fieldtype="Link", options="User", insert_after="custom_early_start"),
		],
		"Sales Invoice": [
			with_after(SHED_LINK, "custom_plant"),
			dict(fieldname="custom_bill_from", label="Billing Period From", fieldtype="Date", insert_after="custom_shed"),
			dict(fieldname="custom_bill_to", label="Billing Period To", fieldtype="Date", insert_after="custom_bill_from"),
			dict(fieldname="custom_charge_type", label="Charge Type", fieldtype="Select", options="\nRent\nMob/Demob\nOne-time Charge\nAdvance\nTransport\nRepair", insert_after="custom_bill_to"),
			dict(fieldname="custom_joint_measurement", label="Joint Measurement", fieldtype="Link", options="Joint Measurement", insert_after="custom_charge_type"),
			dict(fieldname="custom_milestone_row", label="Billing Milestone Ref", fieldtype="Data", read_only=1, insert_after="custom_joint_measurement"),
			dict(fieldname="custom_credit_reason", label="Credit Note Reason", fieldtype="Select", options="\nRate Correction\nArea Correction\nDispute Settlement\nService Failure\nDuplicate Billing\nOther", insert_after="custom_stuck_reason"),
			dict(fieldname="custom_portal_sec", label="Client Portal Submission", fieldtype="Section Break", insert_after="custom_credit_reason", collapsible=1),
			dict(fieldname="custom_portal_submissions", label="Portal Submissions", fieldtype="Table", options="Portal Submission", insert_after="custom_portal_sec"),
			dict(fieldname="custom_portal_status", label="Portal Status", fieldtype="Select", options="\nNot Submitted\nSubmitted\nAccepted\nRejected", default="Not Submitted", insert_after="custom_portal_submissions", in_standard_filter=1),
			dict(fieldname="custom_owner_user", label="Collection Owner", fieldtype="Link", options="User", insert_after="custom_portal_status"),
		],
		"Delivery Note": [with_after(PLANT_LINK, "customer"), with_after(SHED_LINK, "custom_plant")],
		"Payment Entry": [with_after(PLANT_LINK, "party"), with_after(SHED_LINK, "custom_plant")],
		"Journal Entry": [with_after(SHED_LINK, "voucher_type"), with_after(PLANT_LINK, "custom_shed")],
		"Purchase Order": [with_after(SHED_LINK, "supplier")],
		"Purchase Receipt": [with_after(SHED_LINK, "supplier")],
		"Purchase Invoice": [with_after(SHED_LINK, "supplier")],
		"Expense Claim": [with_after(SHED_LINK, "employee")],
		"Employee Advance": [with_after(SHED_LINK, "employee")],
		"Material Request": [
			with_after(SHED_LINK, "material_request_type"),
			dict(fieldname="custom_stock_checked", label="Stock Checked Across Locations", fieldtype="Check", read_only=1, insert_after="custom_shed"),
			dict(fieldname="custom_stock_check_note", label="Stock Check / Transfer Suggestions", fieldtype="Small Text", read_only=1, hidden=1, insert_after="custom_stock_checked"),
			dict(fieldname="custom_purchase_override", label="Purchase Despite Idle Stock", fieldtype="Small Text", insert_after="custom_stock_check_note"),
		],
		"Stock Entry": [
			with_after(SHED_LINK, "stock_entry_type"),
			dict(fieldname="custom_dispatch_sec", label="Dispatch / Receipt", fieldtype="Section Break", insert_after="custom_shed"),
			dict(fieldname="custom_transporter", label="Transporter", fieldtype="Data", insert_after="custom_dispatch_sec"),
			dict(fieldname="custom_vehicle_no", label="Vehicle No", fieldtype="Data", insert_after="custom_transporter"),
			dict(fieldname="custom_lr_no", label="LR No", fieldtype="Data", insert_after="custom_vehicle_no"),
			dict(fieldname="custom_eta", label="ETA", fieldtype="Datetime", insert_after="custom_lr_no"),
			dict(fieldname="custom_dispatch_cb", fieldtype="Column Break", insert_after="custom_eta"),
			dict(fieldname="custom_site_notified", label="Site Notified", fieldtype="Check", read_only=1, insert_after="custom_dispatch_cb"),
			dict(fieldname="custom_shortage_note", label="Shortage / Damage Note", fieldtype="Small Text", insert_after="custom_site_notified"),
			dict(fieldname="custom_damage_photo", label="Damage / Shortage Photo", fieldtype="Attach Image", insert_after="custom_shortage_note"),
			dict(fieldname="custom_excess_approved", label="Excess over Design Qty Approved", fieldtype="Check", insert_after="custom_damage_photo"),
			dict(fieldname="custom_excess_reason", label="Excess Reason", fieldtype="Small Text", insert_after="custom_excess_approved"),
		],
		"Item": [
			dict(fieldname="custom_offering", label="Offering Type", fieldtype="Select", options="\nSupply\nRental\nService", insert_after="custom_tracking"),
			dict(fieldname="custom_returnable", label="Returnable", fieldtype="Check", insert_after="custom_offering"),
			dict(fieldname="custom_consumption_norm", label="Consumption Norm per 1000 sq ft", fieldtype="Float", insert_after="custom_returnable"),
			dict(fieldname="custom_third_party_test_days", label="Third-party Test Every (days)", fieldtype="Int", insert_after="custom_consumption_norm"),
			dict(fieldname="custom_last_third_party_test", label="Last Third-party Test", fieldtype="Date", insert_after="custom_third_party_test_days"),
		],
		"Employee": [
			dict(fieldname="sv_sec", label="Worker File (Shivji Valji)", fieldtype="Section Break", insert_after="image"),
			dict(fieldname="custom_worker_type", label="Worker Type", fieldtype="Select", options="\nMonthly\nDaily Wage\nOutput Based", insert_after="sv_sec", in_standard_filter=1),
			dict(fieldname="custom_skill_level", label="Skill Level", fieldtype="Select", options="\nUnskilled\nSemi-skilled\nSkilled\nSupervisor", insert_after="custom_worker_type"),
			dict(fieldname="custom_daily_rate", label="Daily Rate", fieldtype="Currency", insert_after="custom_skill_level"),
			dict(fieldname="custom_ot_rate", label="Overtime Rate / hour", fieldtype="Currency", insert_after="custom_daily_rate"),
			dict(fieldname="custom_id_number", label="ID Number", fieldtype="Data", insert_after="custom_ot_rate"),
			dict(fieldname="custom_cb", fieldtype="Column Break", insert_after="custom_id_number"),
			dict(fieldname="custom_uan", label="UAN (PF)", fieldtype="Data", insert_after="custom_cb"),
			dict(fieldname="custom_esic_no", label="ESIC No", fieldtype="Data", insert_after="custom_uan"),
			dict(fieldname="custom_medical_expiry", label="Medical Fitness Valid Till", fieldtype="Date", insert_after="custom_esic_no"),
			dict(fieldname="custom_insurance_expiry", label="Insurance Valid Till", fieldtype="Date", insert_after="custom_medical_expiry"),
			dict(fieldname="custom_training_expiry", label="Safety Training Valid Till", fieldtype="Date", insert_after="custom_insurance_expiry"),
			dict(fieldname="custom_file_complete", label="Worker File Complete", fieldtype="Check", read_only=1, insert_after="custom_training_expiry", in_list_view=1),
			dict(fieldname="custom_file_gaps", label="File Gaps", fieldtype="Small Text", read_only=1, insert_after="custom_file_complete"),
		],
		"Account": [dict(fieldname="custom_cost_category", label="Shed Cost Category", fieldtype="Select", options="\nLabour\nMaterial\nTransport\nEquipment Hire\nExpense\nOther", insert_after="account_type")],
		"Client Plant": [dict(fieldname="latitude", label="Latitude", fieldtype="Float", precision="6", insert_after="distance_from_yard_km"),
			dict(fieldname="longitude", label="Longitude", fieldtype="Float", precision="6", insert_after="latitude")],
		"Salary Slip": [],
	}
	cf = {k: v for k, v in cf.items() if v}
	create_custom_fields(cf, update=True)
	frappe.db.commit()
	print("custom fields ok")
