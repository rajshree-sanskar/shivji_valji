app_name = "shivji_valji"
app_title = "Shivji Valji"
app_publisher = "Sanskar Technolab"
app_description = "Shivji Valji Sheds POC - rental shed ERP"
app_email = "dev@example.com"
app_license = "mit"
required_apps = ["erpnext", "hrms", "india_compliance", "telephony"]

add_to_apps_screen = [{"name": "shivji_valji", "logo": "/assets/shivji_valji/images/shivji-logo.png", "title": "Shivji Valji Sheds", "route": "/desk/shivji-valji"}]
app_include_css = "/assets/shivji_valji/css/shivji.v10.css"
app_include_js = ["/assets/shivji_valji/js/shivji.v10.js", "/assets/shivji_valji/js/sv_logic/reports_a.v2.js", "/assets/shivji_valji/js/sv_logic/reports_b.v2.js", "/assets/shivji_valji/js/sv_logic/fields.v6.js", "/assets/shivji_valji/js/sv_logic/next_a.v4.js", "/assets/shivji_valji/js/sv_logic/next_b.v1.js", "/assets/shivji_valji/js/sv_logic/next_d.v2.js", "/assets/shivji_valji/js/sv_logic/next_f.v1.js", "/assets/shivji_valji/js/sv_logic/next_g.v1.js"]
web_include_css = "/assets/shivji_valji/css/shivji.v10.css"
app_logo_url = "/assets/shivji_valji/images/shivji-logo.png"
boot_session = "shivji_valji.desk_apps.boot_session"

doc_events = {
	"Customer": {"validate": "shivji_valji.sales.customer_validate"},
	"Contact": {"validate": "shivji_valji.sales.contact_validate"},
	"Client Plant": {"after_insert": "shivji_valji.sales.plant_after_insert"},
	"Lead": {"validate": "shivji_valji.sales.lead_validate", "after_insert": "shivji_valji.sales.lead_after_insert"},
	"Quotation": {"validate": ["shivji_valji.sales.quotation_validate", "shivji_valji.sales.require_plant"], "on_submit": "shivji_valji.sales.quotation_on_submit",
		"on_update_after_submit": "shivji_valji.sales.quotation_status_sync", "before_submit": "shivji_valji.approvals.enforce_authority"},
	"Sales Order": {"validate": ["shivji_valji.sales.so_validate", "shivji_valji.sales.require_plant", "shivji_valji.billing.auto_schedule"], "before_submit": "shivji_valji.sales.so_before_submit", "on_submit": ["shivji_valji.events.so_on_submit", "shivji_valji.handoff.on_so_submit"]},
	"Delivery Note": {"validate": "shivji_valji.sales.require_plant"},
	"Sales Invoice": {"validate": ["shivji_valji.billing.si_validate", "shivji_valji.sales.require_plant", "shivji_valji.finance.apply_cost_center"], "before_submit": "shivji_valji.billing.si_before_submit", "on_submit": ["shivji_valji.billing.si_on_submit", "shivji_valji.handoff.on_invoice_submit"]},
	"Payment Entry": {"validate": "shivji_valji.sales.require_plant", "on_submit": ["shivji_valji.billing.advance_received", "shivji_valji.approvals.enforce_authority", "shivji_valji.handoff.on_payment_entry_submit"]},
	"ToDo": {"on_update": "shivji_valji.handoff.on_todo_update"},
	"Item": {"validate": "shivji_valji.ops.item_validate"},
	"Material Request": {"validate": ["shivji_valji.ops.mr_validate", "shivji_valji.finance.apply_cost_center"]},
	"Purchase Order": {"validate": ["shivji_valji.ops.po_validate", "shivji_valji.finance.apply_cost_center"], "before_submit": "shivji_valji.approvals.enforce_authority"},
	"Purchase Invoice": {"validate": ["shivji_valji.ops.pi_validate", "shivji_valji.finance.apply_cost_center"]},
	"Purchase Receipt": {"validate": "shivji_valji.finance.apply_cost_center"},
	"Stock Entry": {"validate": ["shivji_valji.ops.stock_entry_validate", "shivji_valji.finance.apply_cost_center"], "on_submit": ["shivji_valji.ops.stock_entry_on_submit", "shivji_valji.handoff.on_stock_entry_submit"]},
	"Handover Pack": {"on_submit": "shivji_valji.handoff.on_handover_submit"},
	"Expense Claim": {"validate": ["shivji_valji.ops.expense_claim_validate", "shivji_valji.finance.apply_cost_center"]},
	"Employee Advance": {"before_submit": "shivji_valji.approvals.enforce_authority"},
	"Journal Entry": {"validate": ["shivji_valji.finance.apply_cost_center", "shivji_valji.finance.je_auto_remark"], "before_submit": "shivji_valji.approvals.enforce_authority"},
	"Employee": {"validate": "shivji_valji.hr.employee_validate"},
	"Attendance": {"validate": "shivji_valji.hr.attendance_lock_check", "on_trash": "shivji_valji.hr.attendance_lock_check"},
	"Payroll Entry": {"validate": "shivji_valji.hr.payroll_lock_check"},
	"Project": {"validate": "shivji_valji.projects.refresh"},
}

doctype_js = {"Project": "public/js/forms/project.js", "Sales Order": "public/js/forms/sales_order.js", "Rental Costing": "public/js/forms/rental_costing.js"}

scheduler_events = {"daily": ["shivji_valji.jobs.daily", "shivji_valji.projects.refresh_all", "shivji_valji.handoff.sync_proformas", "shivji_valji.handoff.remind_overdue"], "weekly": ["shivji_valji.jobs.weekly"]}

fixtures = []
