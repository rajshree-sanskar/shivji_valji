frappe.views.calendar["Shed"] = {
	field_map: {
		start: "start_date",
		end: "end_date",
		id: "name",
		title: "shed_name",
		allDay: "allDay",
		color: "gantt_color",
		progress: (d) => {
			const s = frappe.datetime.str_to_obj(d.start_date), e = frappe.datetime.str_to_obj(d.end_date);
			if (!s || !e || e <= s) return 0;
			return Math.round(Math.max(0, Math.min(1, (Date.now() - s) / (e - s))) * 100);
		},
	},
	gantt: true,
	filters: [
		{ fieldtype: "Link", fieldname: "customer", options: "Customer", label: __("Client") },
		{ fieldtype: "Select", fieldname: "status", options: "\nPlanned\nMobilising\nLive\nExtension\nDismantling\nClosed", label: __("Status") },
	],
	get_events_method: "frappe.desk.calendar.get_events",
};
