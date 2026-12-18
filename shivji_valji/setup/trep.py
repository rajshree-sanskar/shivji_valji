import frappe, importlib, json, glob, os
def run():
    base = frappe.get_app_path("shivji_valji","shivji_valji","report")
    for d in sorted(os.listdir(base)):
        if d.startswith("__"): continue
        j = json.load(open(f"{base}/{d}/{d}.json"))
        try:
            r = frappe.get_doc("Report", j["name"]).get_data(filters={}, as_dict=True) if False else None
            mod = importlib.import_module(f"shivji_valji.shivji_valji.report.{d}.{d}")
            res = mod.execute({})
            print("OK ", j["name"], len(res[1]))
        except Exception as e:
            import traceback; print("ERR", j["name"], traceback.format_exc().splitlines()[-1][:200])
