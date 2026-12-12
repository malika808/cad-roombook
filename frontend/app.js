const API = (window.ROOMBOOK_API || "").replace(/\/$/, "");
const $ = (id) => document.getElementById(id);
const say = (t) => ($("status").textContent = t);

async function call(path, options) {
  const r = await fetch(API + path, options);
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.error || r.status);
  return body;
}

async function init() {
  if (!API) {
    $("api").textContent = "No API configured yet: this page is the Practice 3 static site.";
    ["LIB-101", "LIB-102", "MAIN-305", "TOLE-BI-420"].forEach((r) => $("rooms").add(new Option(r)));
    return;
  }
  $("api").textContent = "API: " + API;
  const { rooms } = await call("/rooms");
  rooms.forEach((r) => $("rooms").add(new Option(r)));
}

$("book").onsubmit = async (e) => {
  e.preventDefault();
  const d = Object.fromEntries(new FormData(e.target));
  const slot = `${d.date}T${String(d.hour).padStart(2, "0")}`;
  try {
    const res = await call("/bookings", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ roomId: d.roomId, slot, userId: d.userId }),
    });
    say("Request accepted, checking…");
    for (let i = 0; i < 10; i++) {               // the workflow runs asynchronously: poll the result
      await new Promise((ok) => setTimeout(ok, 1000));
      try {
        const b = await call(`/bookings/${encodeURIComponent(d.roomId)}/${slot}`);
        if (b.userId === d.userId.toLowerCase()) return say(`Booked ✔ ${res.bookingId}`);
        return say("Sorry, somebody else booked this hour.");
      } catch (_) { /* not written yet */ }
    }
    say("Still processing or rejected. Check “My bookings”.");
  } catch (err) { say("Error: " + err.message); }
};

$("mine").onsubmit = async (e) => {
  e.preventDefault();
  const user = new FormData(e.target).get("user");
  const { items } = await call(`/bookings?user=${encodeURIComponent(user)}`);
  $("list").innerHTML = "";
  items.forEach((b) => { const li = document.createElement("li"); li.textContent = `${b.roomId} — ${b.slot}`; $("list").append(li); });
  if (!items.length) $("list").innerHTML = "<li>No bookings yet.</li>";
};

init().catch((err) => say("Error: " + err.message));
