// Offline-first supervisor app: everything is queued in IndexedDB and synced when the network returns.
const DB = "sv-supervisor";
const idb = () => new Promise((res, rej) => { const r = indexedDB.open(DB, 1); r.onupgradeneeded = () => { r.result.createObjectStore("queue", { keyPath: "client_id" }); r.result.createObjectStore("kv"); }; r.onsuccess = () => res(r.result); r.onerror = rej; });
const tx = async (store, mode, fn) => { const d = await idb(); return new Promise((res, rej) => { const t = d.transaction(store, mode); const s = t.objectStore(store); const out = fn(s); t.oncomplete = () => res(out && out.result); t.onerror = rej; }); };
const kvSet = (k, v) => tx("kv", "readwrite", (s) => s.put(v, k));
const kvGet = (k) => tx("kv", "readonly", (s) => s.get(k));
const qAdd = (i) => tx("queue", "readwrite", (s) => s.put(i));
const qAll = () => tx("queue", "readonly", (s) => s.getAll());
const qDel = (id) => tx("queue", "readwrite", (s) => s.delete(id));
const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now() + "-" + Math.random().toString(16).slice(2));
const API = "/api/method/shivji_valji.mobile.";
const LOGIN = "/login?redirect-to=" + encodeURIComponent(location.pathname);
async function api(m, body) { const get = m === "bootstrap"; const r = await fetch(API + m, { method: get ? "GET" : "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-Frappe-CSRF-Token": window.csrf || "" }, body: get ? undefined : JSON.stringify(body || {}) }); if (r.status === 401 || r.status === 403) { location = LOGIN; throw new Error("auth"); } if (!r.ok) throw new Error(r.status); return (await r.json()).message; }
const fileB64 = (f) => new Promise((res) => { if (!f) return res(null); const r = new FileReader(); r.onload = () => { const img = new Image(); img.onload = () => { const c = document.createElement("canvas"), k = Math.min(1, 1280 / Math.max(img.width, img.height)); c.width = img.width * k; c.height = img.height * k; c.getContext("2d").drawImage(img, 0, 0, c.width, c.height); res(c.toDataURL("image/jpeg", 0.7)); }; img.src = r.result; }; r.readAsDataURL(f); });
const geo = () => new Promise((res) => navigator.geolocation ? navigator.geolocation.getCurrentPosition((p) => res({ lat: p.coords.latitude, lng: p.coords.longitude }), () => res({}), { timeout: 6000, maximumAge: 60000 }) : res({}));
function setStatus() { const s = $("#status"); s.textContent = navigator.onLine ? "online" : "offline"; s.classList.toggle("off", !navigator.onLine); }
async function showQueue() { const q = await qAll(); $("#queue").textContent = q.length ? `${q.length} item(s) waiting to sync` : "All synced"; }
async function sync() { if (!navigator.onLine) return; const q = await qAll(); if (!q.length) return; try { const r = await api("sync", { items: JSON.stringify(q) }); for (const id of r.synced) await qDel(id); } catch (e) { } showQueue(); }
async function load() {
	let boot; try { boot = await api("bootstrap"); await kvSet("boot", boot); } catch (e) { boot = await kvGet("boot"); }
	window.csrf = boot && boot.csrf;
	if (!boot) return;
	const opt = (a, v, l) => a.map((x) => `<option value="${v(x)}">${l(x)}</option>`).join("");
	$$(".sheds").forEach((s) => (s.innerHTML = (s.querySelector("option") ? '<option value=""></option>' : "") + opt(boot.sheds, (x) => x.name, (x) => `${x.shed_name} (${x.plant})`)));
	$$(".stages").forEach((s) => (s.innerHTML = opt(boot.stages, (x) => x, (x) => x)));
	$$(".purposes").forEach((s) => (s.innerHTML = opt(boot.purposes, (x) => x, (x) => x)));
	$("#crew").innerHTML = boot.employees.map((e) => `<label><input type="checkbox" value="${e.name}" ${e.custom_file_complete ? "" : "disabled"}> ${e.employee_name}${e.custom_file_complete ? "" : " (file incomplete)"}</label>`).join("");
}
$$(".tabs button").forEach((b) => (b.onclick = () => { $$(".tabs button").forEach((x) => x.classList.toggle("on", x === b)); $$("form").forEach((f) => f.classList.toggle("on", f.id === b.dataset.t)); }));
$$("form").forEach((f) => (f.onsubmit = async (ev) => {
	ev.preventDefault(); const d = Object.fromEntries(new FormData(f)); const g = await geo(); const type = f.id;
	const p = { ...d, ...g, captured_at: new Date().toISOString().slice(0, 19).replace("T", " "), photo: await fileB64(f.photo && f.photo.files[0]) };
	if (type === "report") { p.crew = $$("#crew input:checked").map((x) => x.value); p.headcount = p.crew.length; p.extra_work = !!d.extra_work; delete p.crew_; }
	await qAdd({ client_id: uid(), type, payload: p }); f.reset(); await showQueue(); sync(); alert("Saved" + (navigator.onLine ? "" : " - will sync when network returns"));
}));
addEventListener("online", () => { setStatus(); sync(); }); addEventListener("offline", setStatus);
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
setStatus(); load().then(() => { showQueue(); sync(); });
