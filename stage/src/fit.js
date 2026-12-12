// The whole interface fits the window: nothing scrolls. One scale (--k) maps a 1440 x 700 design on to the window, the
// panels have fixed places, and a list that is longer than its panel is split into pages with a pager under it
// (nothing is cut or dropped: every row stays in the document). Below 1100 x 500 (phones, small tablets, strong
// browser zoom) the text would be too small, so the page falls back to one column that scrolls down (body.flow).
export const DESIGN = { w: 1440, h: 700 };
export const view = { k: 1, flow: false };
const shown = {}, chosen = {};  // per list: the page shown, and the selection it last followed

export function measure() {
  const w = innerWidth, h = innerHeight, root = document.documentElement.style;
  view.flow = w < 1100 || h < 500;
  view.k = view.flow ? 1 : Math.min(w / DESIGN.w, h / DESIGN.h, 2);
  root.setProperty("--k", view.k.toFixed(4)); root.setProperty("--vh", `${(h / view.k).toFixed(1)}px`);
  document.body.classList.toggle("flow", view.flow);
}

// A list's units: table rows, the children of a .units box (the block itself, or inside a note with an icon), else the block.
function units(el) {
  const out = [];
  for (const c of el.children) {
    const box = c.classList.contains("units") ? c : c.querySelector(":scope > .units");
    if (c.tagName === "TABLE") for (const r of c.tBodies[0].rows) out.push({ node: r, wrap: c, table: c });
    else if (box) for (const u of box.children) out.push({ node: u, wrap: c });
    else out.push({ node: c });
  }
  return out;
}

function fit(el) {
  const key = el.dataset.fit;
  if (el.nextElementSibling && el.nextElementSibling.classList.contains("pager")) el.nextElementSibling.remove();
  el.style.height = "";
  for (const x of el.querySelectorAll(".off")) x.classList.remove("off");
  if (view.flow || !el.clientHeight || el.scrollHeight <= el.clientHeight + 1) return;
  const bar = document.createElement("div"); bar.className = "pager"; el.after(bar);
  bar.innerHTML = `<button data-turn="-1" aria-label="Previous page">&#x2039;</button><span></span><button data-turn="1" aria-label="Next page">&#x203A;</button>`;
  const us = units(el), top = el.getBoundingClientRect().top, room = el.clientHeight * view.k;
  el.style.height = `${el.clientHeight}px`;  // the pager keeps its place from page to page
  for (const t of el.querySelectorAll(":scope > table")) for (const h of t.tHead.rows[0].cells) h.style.width = `${h.offsetWidth}px`;
  const box = us.map((u) => { const r = u.node.getBoundingClientRect(); return { a: r.top - top, b: r.bottom - top, head: u.table ? u.table.tHead.getBoundingClientRect().height : 0 }; });
  const pages = [];
  const show = (a, b) => {
    us.forEach((u, i) => u.node.classList.toggle("off", i < a || i >= b));
    for (const c of new Set(us.map((u) => u.wrap))) if (c) c.classList.toggle("off", !us.some((u, i) => u.wrap === c && i >= a && i < b));
  };
  const paint = (p) => show(...pages[p]);
  const holds = (a, b) => { show(a, b); return el.scrollHeight <= el.clientHeight + 1; };
  for (let a = 0; a < us.length;) {  // the page's length from the measured places, then corrected by trying it
    let b = a + 1; const head = a > 0 ? box[a].head : 0;  // a page that starts inside a table repeats its head
    while (b < us.length && box[b].b - box[a].a + head <= room) b++;
    while (b > a + 1 && !holds(a, b)) b--;
    while (b < us.length && holds(a, b + 1)) b++;
    pages.push([a, b]); a = b;
  }
  const on = us.findIndex((u) => u.node.classList.contains("on")), sig = on < 0 ? "" : us[on].node.dataset.g;
  if (on >= 0 && chosen[key] !== sig) shown[key] = pages.findIndex(([a, b]) => on >= a && on < b);
  chosen[key] = sig;
  const p = Math.max(0, Math.min(shown[key] || 0, pages.length - 1));
  paint(p);
  bar.querySelector("span").textContent = `${p + 1} / ${pages.length}`;
  const [prev, next] = bar.querySelectorAll("button"); prev.disabled = p === 0; next.disabled = p === pages.length - 1;
  if (pages.length < 2) bar.classList.add("off");
  bar.onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    e.stopPropagation(); shown[key] = p + +b.dataset.turn; fit(el);
    const again = el.nextElementSibling && el.nextElementSibling.querySelector(`[data-turn="${b.dataset.turn}"]:not(:disabled)`); if (again) again.focus();
  };
}
// A text as one block per sentence, so that a long one can continue on the next page (the text itself is unchanged).
export const sentences = (html) => html.split(/(?<=[.;:]\s)(?=[A-Z])/).map((s) => `<span class="u">${s}</span>`).join("");
export function fitAll(root) { for (const el of root.querySelectorAll(".fit")) fit(el); }

// A trackpad pinch (a wheel event with ctrlKey) would zoom the picture inside the window, which then needs scrolling in
// both directions. It is ignored, except to zoom back out; the keyboard zoom (Ctrl and +) still works and refits.
addEventListener("wheel", (e) => {
  const z = visualViewport ? visualViewport.scale : 1;
  if (e.ctrlKey && !view.flow && !(z > 1.001 && e.deltaY > 0)) e.preventDefault();
}, { passive: false });
