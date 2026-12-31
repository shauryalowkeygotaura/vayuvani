// Shared by index.html and reports.html: language, formatting, safe HTML.
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const getJSON = u => fetch(u, { cache: "no-store" }).then(r => { if (!r.ok) throw new Error(`${u} ${r.status}`); return r.json(); });
const maybe = u => getJSON(u).catch(() => null);

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* private window */ } },
};
const asked = new URLSearchParams(location.search).get("lang");
let lang = ["en", "hi"].includes(asked) ? asked
  : store.get("kaun-lang") || ((navigator.language || "").startsWith("hi") ? "hi" : "en");
const L = (en, hi) => (lang === "hi" ? hi : en);

// Static text carries both languages: <p data-hi="...">English</p>
function applyLang(render) {
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-hi]").forEach(el => {
    if (el.dataset.en === undefined) el.dataset.en = el.textContent;
    el.textContent = L(el.dataset.en, el.dataset.hi);
  });
  const b = document.getElementById("lang");
  b.textContent = L("हिन्दी में देखें", "View in English");
  b.lang = L("hi", "en");
  b.onclick = () => { lang = L("hi", "en"); store.set("kaun-lang", lang); applyLang(render); };
  render();
}

const loc = () => L("en-IN", "hi-IN");
const when = (iso, o = { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) =>
  new Date(iso).toLocaleString(loc(), { timeZone: "Asia/Kolkata", ...o });
const span = (a, b) => (a === b ? when(a, { day: "numeric", month: "short" })
  : `${when(a)} ${L("to", "से")} ${when(b, when(a, { day: "numeric" }) === when(b, { day: "numeric" }) ? { hour: "numeric", minute: "2-digit" } : undefined)}`);

const SOURCE = {
  traffic: ["Traffic exhaust", "गाड़ियों का धुआं", "#3a78d8"],
  biomass_burning: ["Garbage or wood burning", "कचरा या लकड़ी जलाना", "#c8402a"],
  industry: ["Industry or power (SO2)", "उद्योग या बिजलीघर", "#8a4fb0"],
  dust: ["Construction or road dust", "निर्माण या सड़क की धूल", "#b07a10"],
  regional_background: ["Region-wide pollution", "पूरे इलाके का प्रदूषण", "#8796a5"],
  transported_smoke: ["Smoke from distant fires", "दूर की आग का धुआं", "#6d4c41"],
  secondary: ["Particles formed in damp, still air", "नम, ठहरी हवा में बने कण", "#12907f"],
};
const sourceName = k => (SOURCE[k] ? L(SOURCE[k][0], SOURCE[k][1]) : k);
const sourceColor = k => (SOURCE[k] ? SOURCE[k][2] : "#8796a5");

const CATEGORY = {
  Good: ["Good", "अच्छी", "--good"], Satisfactory: ["Satisfactory", "संतोषजनक", "--satisfactory"],
  Moderate: ["Moderate", "मध्यम", "--moderate"], Poor: ["Poor", "खराब", "--poor"],
  "Very Poor": ["Very poor", "बहुत खराब", "--verypoor"], Severe: ["Severe", "गंभीर", "--severe"],
};
const catName = c => (CATEGORY[c] ? L(CATEGORY[c][0], CATEGORY[c][1]) : "");
const catColor = c => (CATEGORY[c] ? `var(${CATEGORY[c][2]})` : "var(--line)");
const unverified = k => L(`${sourceName(k)} (unverified guess)`, `${sourceName(k)} (बिना जाँचा अनुमान)`);
const confidence = c => ({ low: L("low", "कम"), medium: L("medium", "मध्यम"), high: L("high", "अधिक") }[c] || c);
const place = n => String(n ?? "").replace(/,?\s*(New\s+)?Delhi\s*-\s*\w+$/i, "").replace(/\s+-\s+(DPCC|CPCB|IMD|UPPCB|HSPCB|IITM)$/i, "");

const km = (a, b, c, d) => {
  const r = Math.PI / 180, x = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(x));
};

async function share(title, url, button) {
  try {
    if (navigator.share) return await navigator.share({ title, url });
    await navigator.clipboard.writeText(`${title} ${url}`);
    const old = button.textContent;
    button.textContent = L("Link copied", "लिंक कॉपी हुआ");
    setTimeout(() => { button.textContent = old; }, 1800);
  } catch { /* the reader closed the share sheet */ }
}

// The feeds are files: when the hourly job stops, "ok" and "stale: false" stay in them for ever.
// 8 matches DOWN_HOURS in attribution/publish/today.py; 6 is its STALE_HOURS plus two hours between runs.
const hoursOld = iso => (iso ? (Date.now() - new Date(iso)) / 3.6e6 : Infinity);
const OLD_HOURS = 8, LATE_HOURS = 6;
function liveHealth(h) {
  if (!h || h.status === "down") return h;
  const age = hoursOld(h.latest_measured);
  return age > OLD_HOURS ? { ...h, status: "down" } : age > LATE_HOURS ? { ...h, status: "delayed" } : h;
}

function outageHTML(health) {
  health = liveHealth(health);
  if (!health || health.status === "ok") return "";
  const t = health.latest_measured ? when(health.latest_measured) : L("unknown", "अज्ञात");
  return health.status === "down"
    ? `<p><b>${esc(L("Station readings have stopped arriving.", "स्टेशनों की रीडिंग आना बंद है।"))}</b> ${esc(L(
        `The last measured hour is ${t}. Everything measured below is from then. Our source is OpenAQ, which relays the government monitors.`,
        `आखिरी मापा गया घंटा ${t} है। नीचे की मापी गई जानकारी तभी की है। हमारा स्रोत OpenAQ है, जो सरकारी स्टेशनों का डेटा देता है।`))}</p>`
    : `<p>${esc(L(`Station readings are running late. The last measured hour is ${t}.`, `स्टेशनों की रीडिंग देर से आ रही है। आखिरी मापा गया घंटा ${t} है।`))}</p>`;
}
