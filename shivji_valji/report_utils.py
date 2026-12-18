import frappe


def cols(spec):
	out = []
	for s in spec:
		label, fn, ft = s[0], s[1], s[2]
		o = {"label": label, "fieldname": fn, "fieldtype": ft, "width": s[4] if len(s) > 4 else 120}
		if len(s) > 3 and s[3]:
			o["options"] = s[3]
		out.append(o)
	return out


PALETTE = ["#f7931e", "#5c636e", "#c9ccd1", "#8a8f98", "#e8c9a0", "#2b2f36"]
# Minimal colour language for every report: one brand accent, greys, and one muted red kept only for "bad".
_MAP = {"#27ae60": "#5c636e", "#2f80ed": "#8a8f98", "#1f2328": "#2b2f36", "#c73a28": "#c9ccd1", "#e8b06a": "#e8c9a0"}
_IND = {"red": "red"}


def _minimal_colors(colors, chart=None):
	sets = ((chart or {}).get("data") or {}).get("datasets") or []
	if len(sets) == 1 and (chart or {}).get("type") not in ("donut", "pie", "percentage"):
		return ["#f7931e"]
	return [_MAP.get(str(c).lower(), c) for c in (colors or [])] or PALETTE


def _minimal_summary(summary):
	for s in summary or []:
		if isinstance(s, dict):
			s["indicator"] = _IND.get(str(s.get("indicator") or "").lower(), "gray")
	return summary


def beautify(fn):
	"""Wrap a script report: add a branded chart and KPI summary when the report has none."""
	def wrapper(filters=None):
		res = fn(filters)
		try:
			columns, data = res[0], res[1]
			message = res[2] if len(res) > 2 else None
			chart = res[3] if len(res) > 3 else None
			summary = res[4] if len(res) > 4 else None
			if chart and isinstance(chart, dict):
				chart["colors"] = _minimal_colors(chart.get("colors"), chart)
				chart.setdefault("height", 300)
			rows = [r for r in (data or []) if isinstance(r, dict)]
			if rows and not chart:
				chart = _auto_chart(columns, rows)
			if rows and not summary:
				summary = _auto_summary(columns, rows)
			return columns, data, message, chart, _minimal_summary(summary)
		except Exception:
			return res
	return wrapper


def _num_cols(columns):
	return [c for c in columns if isinstance(c, dict) and c.get("fieldtype") in ("Currency", "Float", "Int") and not any(k in c["fieldname"] for k in ("idx", "year", "no"))]


def _auto_chart(columns, rows):
	lab = next((c for c in columns if isinstance(c, dict) and c.get("fieldtype") in ("Data", "Link", "Select")), None)
	nums = _num_cols(columns)
	if not lab or not nums:
		return None
	val = next((c for c in nums if c["fieldtype"] == "Currency"), nums[0])
	pts = [(str(r.get(lab["fieldname"]) or "-")[:24], float(r.get(val["fieldname"]) or 0)) for r in rows]
	pts = [p for p in pts if p[1]]
	if len(pts) < 2:
		return None
	pts = sorted(pts, key=lambda p: -abs(p[1]))[:12]
	pie = len(pts) <= 6 and all(p[1] > 0 for p in pts)
	return {"data": {"labels": [p[0] for p in pts], "datasets": [{"name": val["label"], "values": [round(p[1], 2) for p in pts]}]}, "type": "donut" if pie else "bar", "colors": PALETTE if pie else ["#f7931e"], "height": 300,
		"barOptions": {"spaceRatio": 0.35}}


def _auto_summary(columns, rows):
	out = []; colors = ["gray"]
	for i, c in enumerate(_num_cols(columns)[:3]):
		vals = [float(r.get(c["fieldname"]) or 0) for r in rows]
		out.append({"label": ("Total " if c["fieldtype"] == "Currency" else "Avg " if c["fieldtype"] == "Float" else "Sum ") + c["label"],
			"value": sum(vals) if c["fieldtype"] != "Float" else round(sum(vals) / max(len(vals), 1), 2), "datatype": c["fieldtype"], "indicator": "gray"})
	out.append({"label": "Records", "value": len(rows), "datatype": "Int", "indicator": "gray"})
	return out
