// Calculation notes (orange (i) on report headers): task age on My Work and Team Work.
(function () {
	const n = sv_n, d = (v) => sv_d(v);
	window.sv_register_cols({
		"My Work": {
			row: (r) => r.task,
			cols: {
				task_age: { f: "Task Age = today - the date the task was created (days it has been on the board)", calc: (r) => `Today - ${d(r.created)} = ${n(r.task_age)} day(s)` },
			},
		},
		"Team Work": {
			row: (r) => r.person,
			cols: {
				oldest_age: { f: "Oldest Task Age = today - creation date of the person's oldest open task", calc: (r) => `The oldest open task has been waiting ${n(r.oldest_age)} day(s)` },
			},
		},
	});
})();
