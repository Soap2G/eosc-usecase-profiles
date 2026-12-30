"""Static site mock-up, generated from data/ and vocab/. No backend, no network.

Four views: use case index, use case page, technology by use case matrix, use case to Node graph.
Every page carries the Mock-up banner. The site reports what the data say; it does not
grade use cases or Nodes: no score, no label, no ranking. Counts describe the sample.
"""
import html
from pathlib import Path
from urllib.parse import quote

from . import derive, graph

BANNER = ("Mock-up", "Static pages generated from data/ in the eosc-usecase-profiles repository. "
          "A working mock-up for the Federated Storage and Compute WG, not a WG endorsement. "
          "Nothing here is graded or ranked.")


def esc(value):
    return html.escape(str(value), quote=True)


# Visual style follows the auto-agents web UI: dark, warm grey, monospace headings, system fonts only.
# Theme variables are in :root; other pages (for example the graph) use them.
CSS = """
:root { color-scheme: dark;
  --bg: #12110f; --surface: #1b1a17; --raised: #24231f; --text: #eeeae2; --muted: #b4afa4;
  --border: #3b3933; --strong: #746d61; --accent: #ead7ad; --link: #a9c4a0; --link-line: #5d7156;
  --warn: #ff6a3d; --ok: #2fbf71; --verify: #fecb02;
  --mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
  font: 16px/1.55 var(--sans); color: var(--text); background: var(--bg); }
* { box-sizing: border-box; }
body { margin: 0; min-height: 100vh; display: flex; flex-direction: column; background: var(--bg); }
main { flex: 1; }
a { color: var(--link); text-underline-offset: 4px; text-decoration-color: var(--link-line); }
a:hover { text-decoration-color: var(--link); }
a:focus-visible, select:focus-visible, button:focus-visible, input:focus-visible, [tabindex]:focus-visible {
  outline: 2px solid var(--accent); outline-offset: 3px; }
h1, h2, h3, p, ul { margin: 0; }
h1, h2, h3 { font-family: var(--mono); font-weight: 600; line-height: 1.2; letter-spacing: -.04em; }
h1 { font-size: clamp(1.5rem, 3.5vw, 2.3rem); margin-bottom: 14px; }
h2 { font-size: 1.2rem; margin-bottom: 14px; }
h3 { font-size: 1rem; margin: 14px 0 6px; }
p { margin-block: 6px; }
ul { padding-left: 1.2rem; margin-block: 6px 12px; }
li { margin-block: 4px; }
li::marker { color: var(--strong); }
header, main, footer, .banner { width: 100%; max-width: 1120px; margin-inline: auto; padding-inline: 32px; }
.skip-link { position: absolute; top: 8px; left: 8px; transform: translateY(-200%); padding: 8px 12px;
  background: var(--text); color: var(--bg); }
.skip-link:focus { transform: none; }
header { display: flex; align-items: center; flex-wrap: wrap; gap: 12px 28px; min-height: 72px;
  border-bottom: 1px solid var(--border); }
.brand { display: flex; align-items: center; gap: 12px; margin-right: auto; font: 600 1rem var(--mono);
  color: var(--text); text-decoration: none; }
.mark { display: block; width: 30px; height: 30px; }
header nav { display: flex; flex-wrap: wrap; gap: 8px 24px; }
header nav a { font: .78rem var(--mono); color: var(--muted); text-decoration: none; padding: 4px 0;
  border-bottom: 2px solid transparent; }
header nav a:hover { color: var(--text); }
header nav a.active { color: var(--text); font-weight: 700; border-bottom-color: var(--accent); }
.banner { width: calc(100% - 64px); max-width: 1056px; margin-top: 20px; padding: 12px 16px;
  background: var(--surface); border: 2px dashed var(--warn); border-radius: 5px; }
.banner strong { font: 600 .8rem var(--mono); color: var(--warn); text-transform: uppercase;
  letter-spacing: .08em; }
.banner p { margin: 4px 0 0; font-size: .85rem; }
.page { padding-block: 32px 64px; }
.panel { margin-top: 24px; padding: 22px 26px; background: var(--surface); border: 1px solid var(--border);
  border-radius: 5px; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: .9rem; }
th, td { padding: 8px 10px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--border); }
th { font: .68rem var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .06em;
  vertical-align: bottom; }
th a { white-space: nowrap; }
tr:hover td { background: var(--raised); }
td.id { font-family: var(--mono); font-size: .82rem; white-space: nowrap; }
.num { text-align: right; font-family: var(--mono); }
th.num { min-width: 7em; }
/* D and V are told apart by the letter and by solid or dashed outline, not only by colour. */
.D, .V { display: inline-block; min-width: 1.9em; padding: 1px 7px; text-align: center; border-radius: 2px;
  font: 600 .72rem var(--mono); }
.D { background: var(--ok); color: var(--bg); border: 1px solid var(--ok); }
.V { color: var(--verify); border: 1px dashed var(--verify); }
.legend { font-size: .9rem; }
.filters { display: flex; flex-wrap: wrap; gap: 12px 24px; }
.filters label { font: .72rem var(--mono); color: var(--muted); text-transform: uppercase;
  letter-spacing: .06em; }
select, button, input { font: .85rem var(--sans); color: var(--text); background: var(--raised);
  border: 1px solid var(--strong); border-radius: 3px; padding: 4px 8px; max-width: 100%; }
.filters select { margin-left: 6px; text-transform: none; letter-spacing: 0; }
.note { color: var(--muted); font-size: .85rem; }
.back { font: .74rem var(--mono); }
dl { display: grid; grid-template-columns: 14rem minmax(0, 1fr); gap: 8px 20px; margin: 0;
  overflow-wrap: anywhere; }
dt { font: .72rem/2.2 var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
dd { margin: 0; }
footer { padding-block: 20px; border-top: 1px solid var(--border); font: .72rem var(--mono);
  color: var(--muted); }
@media (max-width: 600px) {
  header, main, footer { padding-inline: 16px; }
  .banner { width: calc(100% - 32px); }
  .panel { padding: 16px; }
  dl { grid-template-columns: minmax(0, 1fr); gap: 0; }
  dd { margin-bottom: 8px; }
}
"""


# Logo and favicon in the EOSC colours. The dark tile keeps the white bar visible on light browser tabs.
LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#12110f"/>'
        '<path fill="#fff" d="M5 7h6v18H5z"/><path fill="#008792" d="M13 7h6v18h-6z"/>'
        '<path fill="#ec5d80" d="M21 7h6v18h-6z"/></svg>')
LOGO_URI = "data:image/svg+xml," + quote(LOGO)


def _page(title, active, body, root=""):
    """Wrap a page. `root` is the relative path from the page to the site root ("../" for use case pages)."""
    nav = "".join(
        f'<a href="{root}{href}"{" class=active aria-current=page" if key == active else ""}>{label}</a>'
        for key, href, label in (("", "index.html", "Use cases"), ("matrix", "matrix.html", "Technology matrix"),
                                   ("graph", "graph.html", "Graph")))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#12110f">
<title>{esc(title)} — EOSC FC WG use case profiles (mock-up)</title>
<link rel="icon" type="image/svg+xml" href="{LOGO_URI}">
<style>{CSS}</style>
</head>
<body>
<a class="skip-link" href="#content">Skip to content</a>
<header>
<a class="brand" href="{root}index.html"><img class="mark" src="{LOGO_URI}" alt=""><span>EOSC use case profiles</span></a>
<nav aria-label="Main">{nav}</nav>
</header>
<div class="banner" id="mock-up-banner"><strong>{esc(BANNER[0])}</strong><p>{esc(BANNER[1])}</p></div>
<main class="page" id="content">
<h1>{esc(title)}</h1>
{body}
</main>
<footer>Generated from data/ and vocab/. No backend, no network.</footer>
</body>
</html>
"""


def _scroll(label, table):
    """A panel that scrolls a wide table, reachable by keyboard."""
    return f'<div class="panel" role="region" aria-label="{esc(label)}" tabindex="0">{table}</div>'


def _uc_href(uc):
    return f"usecase/{esc(uc['id'])}.html"


def _names(vocab, kind, ids):
    by_id = {e["id"]: e for e in vocab[kind]}
    return [(i, by_id[i]) for i in ids]


def _index(vocab, ucs):
    nodes = sorted({u["node"] for u in ucs})
    themes = [t for t in vocab["themes"]]
    patterns = [p["id"] for p in vocab["patterns"]]
    options = lambda values: "".join(f'<option>{esc(v)}</option>' for v in values)
    rows = []
    for u in ucs:
        pats = ", ".join(u["patterns"]["now"]) or "—"
        later = ", ".join(u["patterns"].get("later", []))
        if later:
            pats += f' <span class="note">(later: {esc(later)})</span>'
        rows.append(
            f'<tr data-node="{esc(u["node"])}" data-theme="{esc(u["themes"]["primary"])}" '
            f'data-pattern="{" ".join(u["patterns"]["now"])}">'
            f'<td class="id"><a href="{_uc_href(u)}">{esc(u["id"])}</a></td>'
            f'<td>{esc(u["title"])}</td><td>{esc(u["node"])}</td><td>{esc(graph.offered_by(u))}</td><td>{esc(u["type"])}</td>'
            f'<td>{esc(u["themes"]["primary"])}'
            + (f'<br><span class="note">secondary: {esc(u["themes"]["secondary"])}</span>'
               if u["themes"].get("secondary") else "")
            + f'</td><td>{pats}</td></tr>')
    body = f"""<p>One row per use case profile in <code>data/</code>. Open a use case for its full profile.
Filters work on the Node, the primary theme and the patterns listed as <em>now</em>.</p>
<section class="panel filters" aria-label="Filters">
<label>Node <select id="f-node"><option value="">all</option>{options(nodes)}</select></label>
<label>Theme <select id="f-theme"><option value="">all</option>{options(themes)}</select></label>
<label>Pattern (now) <select id="f-pattern"><option value="">all</option>{options(patterns)}</select></label>
</section>
{_scroll("Use cases", '<table id="uc-table"><tr><th>ID</th><th>Title</th><th>Node</th><th>Offered by</th><th>Type</th>'
                      '<th>WG theme</th><th>Patterns (now)</th></tr>' + ''.join(rows) + '</table>')}
<script>
for (const id of ["f-node", "f-theme", "f-pattern"]) {{
  document.getElementById(id).addEventListener("change", () => {{
    const node = document.getElementById("f-node").value;
    const theme = document.getElementById("f-theme").value;
    const pattern = document.getElementById("f-pattern").value;
    for (const tr of document.querySelectorAll("#uc-table tr[data-node]")) {{
      tr.style.display =
        ((!node || tr.dataset.node === node) &&
         (!theme || tr.dataset.theme === theme) &&
         (!pattern || tr.dataset.pattern.split(" ").includes(pattern))) ? "" : "none";
    }}
  }});
}}
</script>"""
    return _page("EOSC Federated Storage and Compute WG — use case profiles", "", body)


def _kv(pairs):
    rows = "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in pairs if v not in (None, "", []))
    return f"<dl>{rows}</dl>" if rows else '<p class="note">Not stated in the profile.</p>'


def _usecase(vocab, u):
    techs = {t["id"]: t for t in vocab["technologies"]}
    pats = {p["id"]: p for p in vocab["patterns"]}
    reqs = {r["id"]: r for r in vocab["requirements"]}

    def req_list(ids):
        return "".join(f"<li><strong>{esc(i)}</strong> {esc(reqs[i]['requirement'])} "
                       f'<span class="note">({esc(reqs[i]["layer"])})</span></li>' for i in ids) or "<li>None</li>"

    def pat_list(ids):
        return "".join(f"<li><strong>{esc(i)}</strong> {esc(pats[i]['name'])} — "
                       f"{esc(pats[i]['description'])}</li>" for i in ids) or "<li>None</li>"

    cat = u.get("catalogue", {})
    cat_dd = esc(cat.get("status", ""))
    if cat.get("url"):
        cat_dd += f' — <a href="{esc(cat["url"])}">{esc(cat["url"])}</a>'
    if cat.get("nodes"):
        cat_dd += f"; nodes on the page: {esc(cat['nodes'])}"
    if cat.get("note"):
        cat_dd += f' <span class="note">({esc(cat["note"])})</span>'
    data, compute = u.get("data", {}), u.get("compute", {})
    tech_rows = "".join(
        f'<tr><td>{esc(t["id"])}</td><td>{esc(techs[t["id"]]["name"])}</td>'
        f'<td>{esc(techs[t["id"]]["layer"])}</td><td>{esc(techs[t["id"]].get("interface", ""))}</td>'
        f'<td><span class="{esc(t["confidence"])}">{esc(t["confidence"])}</span></td></tr>'
        for t in u["technologies"])
    body = f"""<p class="back"><a href="../index.html">← All use cases</a></p>
<section class="panel"><h2>Profile</h2>{_kv([
    ("ID", esc(u["id"])), ("Title", esc(u["title"])), ("Node", esc(u["node"])),
    ("Type", esc(u["type"])), ("Coordinator", esc(u.get("coordinator", ""))),
    ("Offered by", esc(graph.offered_by(u))), ("Lead node", esc(u.get("lead_node", ""))), ("Nodes in the UC text", esc(u.get("nodes_uc_text", ""))),
    ("Nodes used", esc("; ".join(f"{n['node']}: {', '.join(n['for'])}" for n in u.get("node_use", [])))),
    ("EOSC catalogue", cat_dd),
    ("WG theme", esc(u["themes"]["primary"]) + (f" (secondary: {esc(u['themes']['secondary'])})"
     if u["themes"].get("secondary") else "")),
    ("Target users", esc(u.get("target_users", ""))),
    ("Row confidence as entered by the Node", esc(u.get("confidence", ""))),
])}</section>
<section class="panel"><h2>Data</h2>{_kv([
    ("Openness", esc(data.get("openness", "")) + f' <span class="note">{esc(data.get("openness_note", ""))}</span>'
     if data.get("openness") else ""),
    ("Sources", esc(data.get("sources", ""))),
    ("Volume", esc(data.get("volume", "")) + f' <span class="note">{esc(data.get("volume_note", ""))}</span>'
     if data.get("volume") else ""),
    ("Access", esc(", ".join(data.get("access", []))) + f' <span class="note">{esc(data.get("access_note", ""))}</span>'
     if data.get("access") else ""),
])}</section>
<section class="panel"><h2>Compute</h2>{_kv([
    ("Profile", esc(compute.get("profile", ""))),
    ("Orchestration", esc(compute.get("orchestration", ""))),
    ("Software environment", esc(", ".join(compute.get("software_env", [])))
     + f' <span class="note">{esc(compute.get("software_env_note", ""))}</span>'
     if compute.get("software_env") else ""),
    ("Mode", esc(compute.get("mode", ""))),
])}</section>
<section class="panel"><h2>Cross-Node patterns</h2>
<p><strong>Now:</strong></p><ul>{pat_list(u["patterns"]["now"])}</ul>
<p><strong>Later (stated future or potential step; not counted in the derived tables):</strong></p>
<ul>{pat_list(u["patterns"].get("later", []))}</ul>
<p><strong>What crosses the Node boundary:</strong> {esc(u.get("crosses_boundary", ""))}</p></section>
<section class="panel"><h2>Interoperability requirements</h2>
<p><strong>Now:</strong></p><ul>{req_list(u["requirements"]["now"])}</ul>
<p><strong>Later:</strong></p><ul>{req_list(u["requirements"].get("later", []))}</ul></section>
<section class="panel"><h2>Technologies</h2>
<p class="legend legend-note"><span class="D">D</span> stated in the use case text or the public catalogue;
<span class="V">V</span> expected, to verify with the coordinator.</p>
<table><tr><th>ID</th><th>Technology</th><th>Layer</th><th>Interface</th><th>D/V</th></tr>{tech_rows}</table></section>
<section class="panel"><h2>Implementation status</h2><p>{esc(u.get("implementation_status", "Not stated."))}</p></section>
<section class="panel"><h2>Gaps and open questions</h2><ul>{''.join(f'<li>{esc(g)}</li>' for g in u.get("gaps", [])) or "<li>None recorded.</li>"}</ul></section>"""
    return _page(f'{u["id"]} — {u["title"]}', "", body, root="../")


def _matrix(vocab, ucs):
    rows = derive.tech_matrix(vocab, ucs)
    head = "".join(f'<th><a href="usecase/{esc(c)}.html">{esc(c)}</a></th>' for c in [u["id"] for u in ucs])
    body_rows = []
    for r in rows:
        cells = "".join(f'<td><span class="{esc(r[c])}">{esc(r[c])}</span></td>' if r[c] else "<td></td>"
                        for c in [u["id"] for u in ucs])
        body_rows.append(f'<tr><td>{esc(r["Tech ID"])}</td><td>{esc(r["Technology"])}</td>'
                         f'<td>{esc(r["Layer"])}</td>{cells}'
                         f'<td class="num">{r["# UCs (D or V)"]}</td><td class="num">{r["# UCs (D)"]}</td></tr>')
    body = f"""<p>Which technology each use case uses, from <code>data/</code>.
<span class="legend"><span class="D">D</span> stated in the text or the catalogue;
<span class="V">V</span> expected, to verify.</span></p>
{_scroll("Technology by use case matrix",
         '<table><tr><th>Tech ID</th><th>Technology</th><th>Layer</th>' + head
         + '<th class="num"># UCs (D or V)</th><th class="num"># UCs (D)</th></tr>' + ''.join(body_rows) + '</table>')}
<p class="note">The counts describe this sample of use cases; they are computed from the data and are not a
ranking of use cases or Nodes. Only technologies listed by the use case itself appear here.</p>"""
    return _page("Technology by use case", "matrix", body)


def build(vocab, ucs, node_baselines, outdir):
    """Write the site. Returns the list of files written. Reads only its arguments."""
    out = Path(outdir)
    (out / "usecase").mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in (("index.html", _index(vocab, ucs)), ("matrix.html", _matrix(vocab, ucs)),
                       ("graph.html", _page("Use cases and Nodes", "graph", graph.graph_body(vocab, ucs, node_baselines)))):
        (out / name).write_text(text, encoding="utf-8")
        written.append(str(out / name))
    for u in ucs:
        path = out / "usecase" / f'{u["id"]}.html'
        path.write_text(_usecase(vocab, u), encoding="utf-8")
        written.append(str(path))
    return written
