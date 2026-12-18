// Calculation notes (orange (i) on report headers) for the My Work and Team Work reports.
(function () {
	const n = sv_n, d = (v) => sv_d(v);
	window.sv_register_cols({
		"My Work": {
			row: (r) => r.task,
			cols: {
				due: { f: "The date the task was due: set when the task was handed over (for example 2 days after the payment is received).", calc: (r) => `Due ${d(r.due)}` },
				days_delayed: { f: "Days Delayed = today - Due Date, shown only when the due date has passed (otherwise 0)", calc: (r) => r.due ? `Today - ${d(r.due)} = ${n(r.days_delayed)} day(s)` : "No due date, so 0" },
				task_status: { f: "Delayed n days if the due date is before today; Due today if it is today; otherwise On time. Delayed tasks are listed first, oldest delay on top.",
					calc: (r) => r.days_delayed > 0 ? `Due ${d(r.due)}, ${n(r.days_delayed)} day(s) ago: ${r.task_status}` : `Due ${d(r.due)}: ${r.task_status}` },
			},
		},
		"Team Work": {
			row: (r) => r.person,
			cols: {
				open: { f: "Count of this person's tasks that are still open", calc: (r) => `${n(r.open)} open tasks` },
				due_today: { f: "Open tasks whose due date is today", calc: (r) => `${n(r.due_today)} of ${n(r.open)} open tasks are due today` },
				delayed: { f: "Open tasks whose due date is before today", calc: (r) => `${n(r.delayed)} of ${n(r.open)} open tasks are past their due date` },
				done_week: { f: "Tasks this person closed since the start of this week", calc: (r) => `${n(r.done_week)} tasks closed this week` },
				oldest: { f: "Oldest Delay = today - earliest due date among the person's delayed open tasks", calc: (r) => r.delayed ? `The longest-waiting task is ${n(r.oldest)} day(s) past due (${n(r.delayed)} delayed in all)` : "Nothing is delayed" },
			},
		},
	});
})();
