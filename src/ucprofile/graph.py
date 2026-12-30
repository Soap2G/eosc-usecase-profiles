"""Interactive graph of how use cases connect to Nodes. Self-contained HTML: no network, no library.

A use case connects to a Node when the use case states that it uses the Node (node_use), or when
a technology the use case lists is in that Node's baseline (data/<node>/node.yaml). There is one connection per (use case, Node, category). A category is a
group of technology layers from vocab/technologies.yaml.

A technology is D (stated) for a connection only if both the use case and the Node baseline say D.
A connection is D if the use is stated, or at least one of its technologies is D on both sides,
otherwise V (to verify).
"""
import html
import json

CATEGORIES = (  # (id, label), in display order
    ("workload", "Workload and compute"),
    ("storage", "Storage"),
    ("access", "Data access"),
    ("management", "Data management and transfer"),
    ("other", "Other"),
)

LAYER_CATEGORY = {  # every layer in vocab/technologies.yaml; a test fails if one is missing
    "Identity and access": "identity",
    "Workflow orchestration": "workload",
    "Workflow language": "workload",
    "Workflow platform": "workload",
    "Batch compute": "workload",
    "Interactive analysis": "workload",
    "Software environment": "environment",
    "Software distribution": "environment",
    "Container orchestration": "environment",
    "Storage": "storage",
    "Data access protocol": "access",
    "Data access and transfer": "access",
    "Data repository and discovery": "access",
    "Data management": "management",
    "Data transfer": "management",
    "Discovery": "other",
    "Resource governance": "other",
    "Provenance and metadata": "other",
    "Publication": "other",
}

# Identity (AAI) is expected at every Node, and containers were judged not to tell Nodes apart:
# these technologies make no connection and are not listed on the graph page.
NOT_SHOWN = {"identity", "environment"}

USE_CATEGORY = {"storage": "storage", "compute": "workload"}

CONFIDENCE_WORDS = {"D": "D (stated)", "V": "V (to verify)"}


def home_node(u):
    """The Node that offers the use case, or None (offered by a user, or not stated)."""
    return (u.get("lead_node") or u["node"]) if u.get("offered_by") == "node" else None


def offered_by(u):
    """The words for who offers the use case."""
    if home_node(u):
        return f"Offered by the {home_node(u)} Node"
    return "Offered by a user" if u.get("offered_by") == "user" else "Offer not stated"


def derive_graph(vocab, ucs, node_baselines):
    """Return the graph as plain data: categories, nodes, ucs (with uncovered technologies), edges.

    ucs: list of parsed use case dicts. node_baselines: list of parsed node.yaml dicts.
    """
    techs = {t["id"]: t for t in vocab["technologies"]}

    def category(tech_id):
        return LAYER_CATEGORY.get(techs.get(tech_id, {}).get("layer"), "other")

    def name(tech_id):
        return techs.get(tech_id, {}).get("name", tech_id)

    baselines = {}  # node -> {tech id: confidence}
    for doc in node_baselines:
        have = baselines.setdefault(doc["node"], {})
        for t in doc["technologies"]:
            if have.get(t["tech"]) != "D":
                have[t["tech"]] = t["confidence"]

    out_ucs, edges = [], []
    for u in ucs:
        covered = set()
        use = {n["node"]: {USE_CATEGORY[f] for f in n["for"]} for n in u.get("node_use", [])}
        wanted = [t for t in u["technologies"] if category(t["id"]) not in NOT_SHOWN]
        for node in sorted(baselines):
            by_cat = {}
            for t in wanted:
                if t["id"] in baselines[node]:
                    covered.add(t["id"])
                    by_cat.setdefault(category(t["id"]), []).append(
                        {"id": t["id"], "name": name(t["id"]), "uc": t["confidence"],
                         "node": baselines[node][t["id"]]})
            for cat, _label in CATEGORIES:
                used = cat in use.get(node, ())
                matched = by_cat.get(cat, [])
                if used or matched:
                    stated = used or any(m["uc"] == "D" and m["node"] == "D" for m in matched)
                    edges.append({"uc": u["id"], "node": node, "cat": cat, "used": used,
                                  "confidence": "D" if stated else "V", "techs": matched})
        out_ucs.append({"id": u["id"], "title": u["title"], "node": u["node"], "offered_by": offered_by(u),
                        "home": home_node(u), "needs": [
            {"id": t["id"], "name": name(t["id"]), "uc": t["confidence"], "cat": category(t["id"])} for t in wanted],
            "uncovered": [
            {"id": t["id"], "name": name(t["id"]), "confidence": t["confidence"], "cat": category(t["id"])}
            for t in wanted if t["id"] not in covered]})
    return {"categories": [{"id": c, "label": label} for c, label in CATEGORIES],
            "nodes": [{"id": n, "techs": len(baselines[n])} for n in sorted(baselines)], "ucs": out_ucs, "edges": edges}


def derive_status(graph):
    """One entry per (use case, Node). Three independent reasons can light the path; none is required:

    declared: the use case states it uses the Node, or the Node offers it (home). An offering Node is taken
    to have what its own use case needs, whatever its baseline lists. A user-offered use case has no home Node.
    verified: the Node baseline states (D) both a compute and a storage technology that the use case names.
    possible: the Node baseline lists at least one technology that the use case names (maybe with other Nodes).
    state is "on" (declared or verified), "maybe" (only possible) or "off".
    """
    out = []
    for u in graph["ucs"]:
        edges = [e for e in graph["edges"] if e["uc"] == u["id"]]
        has = {}  # tech id -> Nodes that list it
        for e in edges:
            for t in e["techs"]:
                has.setdefault(t["id"], []).append(e["node"])
        for n in graph["nodes"]:
            mine = [e for e in edges if e["node"] == n["id"]]
            listed = {t["id"]: t for e in mine for t in e["techs"]}
            stated = {e["cat"] for e in mine if any(t["node"] == "D" for t in e["techs"])}
            uses = [c for c, cat in USE_CATEGORY.items() if any(e["used"] and e["cat"] == cat for e in mine)]
            home = n["id"] == u["home"]
            declared = bool(uses) or home
            verified = set(USE_CATEGORY.values()) <= stated
            possible = bool(listed)
            out.append({
                "uc": u["id"], "node": n["id"], "declared": declared, "home": home, "uses": uses, "verified": verified,
                "possible": possible, "nodata": not n["techs"],
                "state": "on" if declared or verified else "maybe" if possible else "off",
                "good": [{"name": t["name"], "cat": t["cat"], "uc": t["uc"], "node": listed[t["id"]]["node"]}
                         for t in u["needs"] if t["id"] in listed],
                "missing": [{"name": t["name"], "cat": t["cat"], "at": [x for x in has.get(t["id"], []) if x != n["id"]]}
                            for t in u["needs"] if t["id"] not in listed],
            })
    return out


def _esc(value):
    return html.escape(str(value), quote=True)


def _json_for_script(data):
    """JSON that cannot close the surrounding <script> element or open an HTML comment."""
    return (json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
            .replace(">", "\\u003e").replace("&", "\\u0026"))


STATE_WORDS = {"on": "Active", "maybe": "Possible", "off": "Not active"}


def _reasons(x):
    return ", ".join(w for w, ok in (("offered by this Node" if x["home"] else "declared", x["declared"]), ("verified", x["verified"]),
                                     ("possible", x["possible"])) if ok) or ("no data" if x["nodata"] else "no match")


def _table(graph, status):
    rows = "".join(
        f'<tr><td><a href="usecase/{_esc(u["id"])}.html">{_esc(u["id"])}</a> {_esc(u["title"])}</td>'
        + "".join(f'<td>{"; ".join(_esc(x["node"]) + " (" + _reasons(x) + ")" for x in status if x["uc"] == u["id"] and x["state"] == k) or "None"}</td>'
                  for k in ("on", "maybe")) + "</tr>"
        for u in graph["ucs"])
    return f"""<details class="ucg-text">
<summary>The same results as a table</summary>
<div class="ucg-scroll"><table><caption>Nodes with an active or possible path, per use case.</caption>
<thead><tr><th scope="col">Use case</th><th scope="col">Active</th><th scope="col">Possible only</th></tr></thead>
<tbody>{rows}</tbody></table></div>
</details>"""


def graph_body(vocab, ucs, node_baselines) -> str:
    """Return the HTML for the body of graph.html (it goes next to index.html and usecase/).

    vocab: the vocabulary dict from model.load. ucs: list of use case dicts, in display order.
    node_baselines: list of parsed node.yaml dicts, i.e. list(model.load(root)[2].values()).
    """
    graph = derive_graph(vocab, ucs, node_baselines)
    status = derive_status(graph)
    data = {"categories": graph["categories"], "nodes": graph["nodes"], "status": status,
            "ucs": [{"id": u["id"], "title": u["title"], "offered_by": u["offered_by"]} for u in graph["ucs"]]}
    items = "".join(
        f'<li><button type="button" class="ucg-pick" data-uc="{_esc(u["id"])}" aria-pressed="false">'
        f'<strong>{_esc(u["id"])}</strong><span>{_esc(u["title"])}</span><span><em>{_esc(u["offered_by"])}</em></span></button></li>'
        for u in graph["ucs"])

    def key(state, text):
        return (f'<span><svg width="34" height="8" aria-hidden="true"><line class="ucg-edge ucg-{state}" '
                f'x1="2" y1="4" x2="32" y2="4"/></svg> {text}</span>')

    return f"""<div class="ucg">
<style>{_CSS}</style>
<p>Select a use case and see which Nodes are active. Point at a Node for a summary, and select it to see what it has
and what is missing. This is based on the listed data only; it is not a test that the use case runs.
Identity (AAI), containers and software environment are not counted.</p>
<p class="ucg-legend">{key("on", "Active: offered by the Node, declared by the use case, or compute and storage stated by the Node")}
{key("maybe", "Possible: the Node lists some of the technologies")}
{key("off", "Not active: no match")}
{key("off ucg-nodata", "No data for this Node yet")}</p>
<div class="ucg-main">
<nav class="ucg-list" aria-label="Use cases"><ul>{items}</ul></nav>
<div class="ucg-stage"><svg role="group" aria-label="Nodes around the selected use case"></svg><div class="ucg-tip" hidden></div>
<noscript><p>The board needs JavaScript. Use the table below.</p></noscript></div>
<aside class="ucg-panel" aria-live="polite"></aside>
</div>
{_table(graph, status)}
<script type="application/json" class="ucg-data">{_json_for_script(data)}</script>
<script>{_JS}</script>
</div>"""


_CSS = """
.ucg { color: var(--text, #eeeae2); }
.ucg a { color: var(--link, var(--accent, #a9c4a0)); }
.ucg-legend { display:flex; flex-wrap:wrap; gap:.3rem 1.2rem; font-size:.83rem; color: var(--muted, #b4afa4); }
.ucg-legend svg { vertical-align:middle; }
.ucg-main { display:flex; gap:.6rem; height:min(75vh, 700px); min-height:480px; }
.ucg-list, .ucg-stage, .ucg-panel { border:1px solid var(--border, #3b3933); border-radius:12px;
  background: var(--surface, #1b1a17); }
.ucg-list { flex:0 0 190px; overflow:auto; }
.ucg-list ul { list-style:none; margin:0; padding:.3rem; }
.ucg-pick { display:block; width:100%; text-align:left; font:inherit; font-size:.8rem; cursor:pointer;
  color:inherit; background:transparent; border:1px solid transparent; border-radius:8px; padding:.4rem .5rem; }
.ucg-pick span { display:block; color: var(--muted, #b4afa4); }
.ucg-pick:hover { background: var(--raised, #24231f); }
.ucg-pick[aria-pressed="true"] { background: var(--raised, #24231f); border-color: var(--accent, #ead7ad); }
.ucg-stage { flex:1 1 0; min-width:0; overflow:hidden; position:relative; }
.ucg-stage svg { display:block; width:100%; height:100%; }
.ucg-tip { position:absolute; pointer-events:none; max-width:220px; padding:.4rem .6rem; font-size:.8rem;
  border:1px solid var(--strong, #746d61); border-radius:8px; background: var(--raised, #24231f); white-space:pre-line; }
.ucg-panel { flex:0 0 270px; box-sizing:border-box; overflow:auto; padding:.7rem .9rem; font-size:.84rem;
  overflow-wrap:anywhere; }
.ucg-panel h2 { font-size:1rem; margin:0 0 .3rem; } .ucg-panel h3 { font-size:.88rem; margin:.8rem 0 .2rem; }
.ucg-panel ul { list-style:none; margin:.1rem 0; padding:0; } .ucg-panel li { margin:.2rem 0; }
.ucg-yes::before { content:"✓ "; color: var(--ok, #2fbf71); font-weight:700; }
.ucg-no::before { content:"✗ "; color: var(--warn, #ff6a3d); font-weight:700; }
.ucg-none { color: var(--muted, #b4afa4); }
.ucg-none::before { content:"– "; font-weight:700; }
.ucg-unknown::before { content:"? "; color: var(--muted, #b4afa4); font-weight:700; }
.ucg-edge { stroke: var(--strong, #746d61); stroke-width:2; stroke-linecap:round; fill:none; }
.ucg-edge.ucg-off { opacity:.45; }
.ucg-edge.ucg-nodata { stroke-dasharray:1 7; opacity:.6; }
.ucg-edge.ucg-maybe { stroke: var(--verify, #fecb02); stroke-width:3; stroke-dasharray:8 6; }
.ucg-edge.ucg-on { stroke: var(--ok, #2fbf71); stroke-width:5; }
.ucg-halo { stroke: var(--ok, #2fbf71); stroke-width:13; opacity:.18; stroke-linecap:round; }
.ucg-node { cursor:pointer; outline:none; }
.ucg-hit { fill:transparent; }
.ucg-shape { fill: var(--strong, #746d61); stroke:transparent; stroke-width:3; }
.ucg-node.ucg-on .ucg-shape { fill: var(--ok, #2fbf71); } .ucg-node.ucg-maybe .ucg-shape { fill: var(--verify, #fecb02); }
.ucg-node:focus-visible .ucg-shape, .ucg-node:hover .ucg-shape, .ucg-node.ucg-picked .ucg-shape { stroke: var(--text, #eeeae2); }
.ucg-centre { fill: var(--accent, #ead7ad); }
.ucg-stage text { font-size:11px; fill: var(--muted, #b4afa4); text-anchor:middle; paint-order:stroke;
  stroke: var(--surface, #1b1a17); stroke-width:4px; stroke-linejoin:round; }
.ucg-stage .ucg-on text, .ucg-stage .ucg-maybe text, .ucg-stage text.ucg-title { fill: var(--text, #eeeae2); font-weight:700; font-size:12px; }
.ucg-pop { animation: ucg-pop .4s ease-out; }
@keyframes ucg-pop { from { opacity:0; } to { opacity:1; } }
@media (prefers-reduced-motion: reduce) { .ucg-pop { animation:none; } }
.ucg-text { margin-top:1rem; } .ucg-text summary { cursor:pointer; font-weight:600; }
.ucg-scroll { overflow-x:auto; }
.ucg table { border-collapse:collapse; margin:.6rem 0; font-size:.86rem; }
.ucg caption { text-align:left; padding:.3rem 0; color: var(--muted, #b4afa4); }
.ucg th, .ucg td { border:1px solid var(--border, #3b3933); padding:.3rem .5rem; text-align:left;
  vertical-align:top; background: transparent; }
@media (max-width: 900px) {
  .ucg-main { flex-direction:column; height:auto; }
  .ucg-list { flex:none; max-height:30vh; }
  .ucg-stage { flex:none; height:70vh; }
  .ucg-panel { flex:none; }
}
"""

_JS = r"""
(() => {
  const root = document.currentScript.closest(".ucg");
  const data = JSON.parse(root.querySelector(".ucg-data").textContent);
  const svg = root.querySelector(".ucg-stage svg");
  const tip = root.querySelector(".ucg-tip");
  const panel = root.querySelector(".ucg-panel");
  const label = Object.fromEntries(data.categories.map(c => [c.id, c.label]));
  let uc = null, node = null;

  const el = (tag, attrs, parent) => {
    const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const make = (tag, text, parent, cls) => {
    const e = document.createElement(tag);
    if (text !== null) e.textContent = text;
    if (cls) e.className = cls;
    parent.appendChild(e);
    return e;
  };
  const statusOf = id => data.status.find(x => x.uc === uc && x.node === id);
  const summary = x => {
    if (x.state === "on") return [x.declared && (x.home ? "offered by this Node" : "declared"), x.verified && "verified"].filter(Boolean).join(" and ");
    if (x.state === "maybe") return "possible: has " + x.good.length + " of " + (x.good.length + x.missing.length) + " technologies";
    return x.nodata ? "no data yet" : "no matching technology";
  };

  // Nodes have fixed places on a ring; the selected use case sits in the middle.
  function draw(pop) {
    const w = svg.clientWidth, h = svg.clientHeight;
    if (!w || !h) return;
    const focused = document.activeElement && document.activeElement.getAttribute("data-node");
    svg.setAttribute("viewBox", "0 0 " + w + " " + h);
    svg.textContent = "";
    tip.hidden = true;
    const cx = w / 2, cy = h / 2;
    const place = data.nodes.map((n, i) => {
      const a = 2 * Math.PI * i / data.nodes.length - Math.PI / 2;
      return [n.id, cx + Math.max(w / 2 - 55, 40) * Math.cos(a), cy + (h / 2 - 40) * Math.sin(a)];
    });
    const lines = el("g", {class: pop ? "ucg-pop" : "", "aria-hidden": "true"}, svg);
    const rank = {off: 0, maybe: 1, on: 2};
    const rows = place.map(p => [p, uc ? statusOf(p[0]) : null]);
    for (const [[, x, y], s] of [...rows].sort((a, b) => (a[1] ? rank[a[1].state] : 0) - (b[1] ? rank[b[1].state] : 0))) {
      if (!s) continue;
      const at = {x1: cx, y1: cy, x2: x, y2: y};
      if (s.state === "on") el("line", {class: "ucg-halo", ...at}, lines);
      el("line", {class: "ucg-edge ucg-" + s.state + (s.state === "off" && s.nodata ? " ucg-nodata" : ""), ...at}, lines);
    }
    for (const [[id, x, y], s] of rows) {
      const attrs = {class: "ucg-node" + (s ? " ucg-" + s.state : "") + (id === node ? " ucg-picked" : ""),
        transform: "translate(" + x + "," + y + ")", "data-node": id};
      if (s) Object.assign(attrs, {tabindex: "0", role: "button", "aria-pressed": String(id === node),
        "aria-label": "Node " + id + ": " + summary(s)});
      const g = el("g", attrs, svg);
      el("circle", {class: "ucg-hit", r: 22}, g);
      el("rect", {class: "ucg-shape", x: -9, y: -9, width: 18, height: 18, rx: 4}, g);
      el("text", {y: 24}, g).textContent = id;
      if (!s) continue;
      const show = () => {
        tip.textContent = id + "\n" + summary(s);
        tip.hidden = false;
        tip.style.left = Math.max(4, Math.min(x + 14, w - tip.offsetWidth - 4)) + "px";
        tip.style.top = Math.max(4, Math.min(y + 14, h - tip.offsetHeight - 4)) + "px";
      };
      const hide = () => { tip.hidden = true; };
      g.addEventListener("pointerenter", show); g.addEventListener("focus", show);
      g.addEventListener("pointerleave", hide); g.addEventListener("blur", hide);
      g.addEventListener("click", () => pick(id));
      g.addEventListener("keydown", ev => {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); pick(id); }
      });
      if (id === focused) g.focus();
    }
    if (!uc) { el("text", {x: cx, y: cy, class: "ucg-title"}, svg).textContent = "Select a use case"; return; }
    const g = el("g", {class: pop ? "ucg-pop" : "", transform: "translate(" + cx + "," + cy + ")"}, svg);
    el("circle", {class: "ucg-centre", r: 16}, g);
    el("text", {y: 33, class: "ucg-title"}, g).textContent = uc;
  }

  function list(title, items, parent) {
    make("h3", title, parent);
    const ul = make("ul", null, parent);
    for (const [text, cls] of items) make("li", text, ul, cls);
    if (!items.length) make("li", "None", ul);
  }

  function showPanel() {
    panel.textContent = "";
    if (!uc) { make("p", "Select a use case in the list.", panel); return; }
    const info = data.ucs.find(u => u.id === uc);
    if (!node) {
      make("h2", info.id + ": " + info.title, panel);
      make("p", info.offered_by, panel);
      const a = make("a", "Open the profile", make("p", null, panel));
      a.href = "usecase/" + encodeURIComponent(uc) + ".html";
      const mine = data.status.filter(x => x.uc === uc);
      list("Active", mine.filter(x => x.state === "on").map(x => [x.node + ": " + summary(x), "ucg-yes"]), panel);
      list("Possible", mine.filter(x => x.state === "maybe").map(x => [x.node + ": " + summary(x), "ucg-unknown"]), panel);
      make("p", "Select a Node to see what it has and what is missing.", panel);
      return;
    }
    const s = statusOf(node), unknown = s.nodata ? "ucg-unknown" : "ucg-no";
    make("h2", "Node " + node, panel);
    make("p", uc + ": " + info.title, panel);
    // Any one reason is enough, so an unmet one is neutral (no cross): it is not a fault.
    const lacks = ["compute", "storage"].filter(c => ![...s.good, ...s.missing].some(t => t.cat === (c === "compute" ? "workload" : c)));
    const signal = (met, yes, no) => met ? [yes, "ucg-yes"] : [no, "ucg-none"];
    list("Why it can run here (one reason is enough)", s.home ? [
      [node + " offers this use case, so it has the resources for it", "ucg-yes"],
      ...(s.possible ? [["The Node lists technologies of the use case", "ucg-yes"]] : []),
    ] : [
      signal(s.declared, "The use case says it runs on this Node" + (s.uses.length ? " (" + s.uses.join(", ") + ")" : ""),
        "The use case does not name this Node"),
      signal(s.verified, "The Node states the compute and storage technologies",
        lacks.length ? "Compute and storage: not assessed, the use case lists no " + lacks.join(" or ") + " technology"
          : "The Node does not state both compute and storage technologies"),
      signal(s.possible, "The Node lists technologies of the use case",
        s.nodata ? "No technology data for this Node" : "The Node lists no technology of the use case"),
    ], panel);
    list("What is good", s.good.map(t => [t.name + " (" + label[t.cat] + ", Node " + t.node + ")", "ucg-yes"]), panel);
    list(s.home ? "Not in the Node technology list" : s.nodata ? "Unknown (no data for this Node)" : "What is missing", s.missing.map(t =>
      [t.name + " (" + label[t.cat] + ")" + (t.at.length ? ", listed by " + t.at.join(", ") : ""), s.home ? "ucg-none" : unknown]), panel);
    const back = make("button", "Back to all Nodes", make("p", null, panel));
    back.type = "button";
    back.addEventListener("click", () => pick(null));
  }

  function pick(id) { node = id; draw(false); showPanel(); }
  const picks = root.querySelectorAll(".ucg-pick");
  for (const button of picks) {
    button.addEventListener("click", () => {
      uc = button.dataset.uc; node = null;
      for (const b of picks) b.setAttribute("aria-pressed", String(b === button));
      draw(true); showPanel();
    });
  }
  root.addEventListener("keydown", ev => { if (ev.key === "Escape" && node) pick(null); });
  new ResizeObserver(() => draw(false)).observe(svg);
  showPanel();
  // graph.html#CERN-UC5 or #CERN-UC5/Italy opens with that selection
  const [wantUc, wantNode] = location.hash.slice(1).split("/");
  const wanted = Array.from(picks).find(b => b.dataset.uc === wantUc);
  if (wanted) {
    wanted.click();
    if (data.nodes.some(n => n.id === wantNode)) pick(wantNode);
  }
})();
"""
