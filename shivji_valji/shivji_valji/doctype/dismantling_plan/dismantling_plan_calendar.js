frappe.views.calendar["Dismantling Plan"] = {
	field_map: {
		start: "planned_start",
		end: "planned_end",
		id: "name",
		title: "shed",
		allDay: "allDay",
	},
	gantt: true,
	filters: [{ fieldtype: "Link", fieldname: "customer", options: "Customer", label: __("Client") }],
	get_events_method: "frappe.desk.calendar.get_events",
};
