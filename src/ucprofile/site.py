"""Static site mock-up, generated from data/ and vocab/. No backend, no network.

Three views: use case index, use case page, technology by use case matrix.
Every page carries the Mock-up banner. The site reports what the data say; it does not
grade use cases or Nodes: no score, no label, no ranking. Counts describe the sample.
"""
import html
from pathlib import Path

from . import derive

BANNER = ("Mock-up", "Static pages generated from data/ in the eosc-usecase-profiles repository. "
          "A working mock-up for the Federated Storage and Compute WG, not a WG endorsement. "
          "Nothing here is graded or ranked.")


def esc(value):
    return html.escape(str(value), quote=True)


def _page(title, active, body):
    nav = "".join(f'<a href="{href}"{" class=active" if key == active else ""}>{label}</a>'
                  for key, href, label in (("", "index.html", "Use cases"), ("matrix", "matrix.html", "Technology matrix")))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — EOSC FC WG use case profiles (mock-up)</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 0; color: #1a1a2e; }}
header {{ padding: 1rem 1.5rem 0; }}
h1 {{ font-size: 1.3rem; margin: 0 0 .5rem; }}
nav a {{ margin-right: 1rem; text-decoration: none; color: #26408b; }}
nav a.active {{ font-weight: 700; text-decoration: underline; }}
.banner {{ margin: 0 1.5rem 1rem; padding: .6rem 1rem; border: 2px dashed #b23a48;
  background: #fdf0f2; border-radius: 6px; }}
.banner strong {{ color: #b23a48; text-transform: uppercase; letter-spacing: .05em; }}
.banner p {{ margin: .2rem 0 0; font-size: .9rem; }}
main {{ padding: 0 1.5rem 2rem; }}
table {{ border-collapse: collapse; margin: .5rem 0 1rem; }}
th, td {{ border: 1px solid #cfd2d8; padding: .3rem .6rem; text-align: left; vertical-align: top;
  font-size: .92rem; }}
th {{ background: #eef1f6; }}
td.num, th.num {{ text-align: right; }}
.D {{ background: #e3f2e4; font-weight: 700; }}
.V {{ background: #fdf3e0; font-weight: 700; }}
.legend {{ font-size: .9rem; }}
.legend .D, .legend .V {{ padding: 0 .4rem; }}
.filters label {{ margin-right: 1rem; }}
.note {{ color: #555; font-size: .88rem; }}
dl {{ display: grid; grid-template-columns: max-content 1fr; gap: .25rem 1rem; }}
dt {{ font-weight: 600; }}
dd {{ margin: 0; }}
section {{ margin-bottom: 1.5rem; }}
h2 {{ font-size: 1.1rem; margin-bottom: .3rem; }}
ul {{ margin: .3rem 0; }}
</style>
</head>
<body>
<header>
<h1>{esc(title)}</h1>
<nav>{nav}</nav>
</header>
<div class="banner" id="mock-up-banner"><strong>{esc(BANNER[0])}</strong><p>{esc(BANNER[1])}</p></div>
<main>
{body}
</main>
</body>
</html>
"""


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
            f'<td><a href="{_uc_href(u)}">{esc(u["id"])}</a></td>'
            f'<td>{esc(u["title"])}</td><td>{esc(u["node"])}</td><td>{esc(u["type"])}</td>'
            f'<td>{esc(u["themes"]["primary"])}'
            + (f'<br><span class="note">secondary: {esc(u["themes"]["secondary"])}</span>'
               if u["themes"].get("secondary") else "")
            + f'</td><td>{pats}</td></tr>')
    body = f"""<p>One row per use case profile in <code>data/</code>. Open a use case for its full profile.
Filters work on the Node, the primary theme and the patterns listed as <em>now</em>.</p>
<section class="filters">
<label>Node <select id="f-node"><option value="">all</option>{options(nodes)}</select></label>
<label>Theme <select id="f-theme"><option value="">all</option>{options(themes)}</select></label>
<label>Pattern (now) <select id="f-pattern"><option value="">all</option>{options(patterns)}</select></label>
</section>
<table id="uc-table">
<tr><th>ID</th><th>Title</th><th>Node</th><th>Type</th><th>WG theme</th><th>Patterns (now)</th></tr>
{''.join(rows)}
</table>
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
        f'<td class="{esc(t["confidence"])}">{esc(t["confidence"])}</td></tr>'
        for t in u["technologies"])
    body = f"""<p><a href="../index.html">← All use cases</a></p>
<section><h2>Profile</h2>{_kv([
    ("ID", esc(u["id"])), ("Title", esc(u["title"])), ("Node", esc(u["node"])),
    ("Type", esc(u["type"])), ("Coordinator", esc(u.get("coordinator", ""))),
    ("Lead node", esc(u.get("lead_node", ""))), ("Nodes in the UC text", esc(u.get("nodes_uc_text", ""))),
    ("EOSC catalogue", cat_dd),
    ("WG theme", esc(u["themes"]["primary"]) + (f" (secondary: {esc(u['themes']['secondary'])})"
     if u["themes"].get("secondary") else "")),
    ("Target users", esc(u.get("target_users", ""))),
    ("Row confidence as entered by the Node", esc(u.get("confidence", ""))),
])}</section>
<section><h2>Data</h2>{_kv([
    ("Openness", esc(data.get("openness", "")) + f' <span class="note">{esc(data.get("openness_note", ""))}</span>'
     if data.get("openness") else ""),
    ("Sources", esc(data.get("sources", ""))),
    ("Volume", esc(data.get("volume", "")) + f' <span class="note">{esc(data.get("volume_note", ""))}</span>'
     if data.get("volume") else ""),
    ("Access", esc(", ".join(data.get("access", []))) + f' <span class="note">{esc(data.get("access_note", ""))}</span>'
     if data.get("access") else ""),
])}</section>
<section><h2>Compute</h2>{_kv([
    ("Profile", esc(compute.get("profile", ""))),
    ("Orchestration", esc(compute.get("orchestration", ""))),
    ("Software environment", esc(", ".join(compute.get("software_env", [])))
     + f' <span class="note">{esc(compute.get("software_env_note", ""))}</span>'
     if compute.get("software_env") else ""),
    ("Mode", esc(compute.get("mode", ""))),
])}</section>
<section><h2>Cross-Node patterns</h2>
<p><strong>Now:</strong></p><ul>{pat_list(u["patterns"]["now"])}</ul>
<p><strong>Later (stated future or potential step; not counted in the derived tables):</strong></p>
<ul>{pat_list(u["patterns"].get("later", []))}</ul>
<p><strong>What crosses the Node boundary:</strong> {esc(u.get("crosses_boundary", ""))}</p></section>
<section><h2>Interoperability requirements</h2>
<p><strong>Now:</strong></p><ul>{req_list(u["requirements"]["now"])}</ul>
<p><strong>Later:</strong></p><ul>{req_list(u["requirements"].get("later", []))}</ul></section>
<section><h2>Technologies</h2>
<p class="legend legend-note"><span class="D">D</span> stated in the use case text or the public catalogue;
<span class="V">V</span> expected, to verify with the coordinator.</p>
<table><tr><th>ID</th><th>Technology</th><th>Layer</th><th>Interface</th><th>D/V</th></tr>{tech_rows}</table></section>
<section><h2>Implementation status</h2><p>{esc(u.get("implementation_status", "Not stated."))}</p></section>
<section><h2>Gaps and open questions</h2><ul>{''.join(f'<li>{esc(g)}</li>' for g in u.get("gaps", [])) or "<li>None recorded.</li>"}</ul></section>"""
    return _page(f'{u["id"]} — {u["title"]}', "", body)


def _matrix(vocab, ucs):
    rows = derive.tech_matrix(vocab, ucs)
    head = "".join(f'<th><a href="usecase/{esc(c)}.html">{esc(c)}</a></th>' for c in [u["id"] for u in ucs])
    body_rows = []
    for r in rows:
        cells = "".join(f'<td class="{esc(r[c])}">{esc(r[c])}</td>' if r[c] else "<td></td>"
                        for c in [u["id"] for u in ucs])
        body_rows.append(f'<tr><td>{esc(r["Tech ID"])}</td><td>{esc(r["Technology"])}</td>'
                         f'<td>{esc(r["Layer"])}</td>{cells}'
                         f'<td class="num">{r["# UCs (D or V)"]}</td><td class="num">{r["# UCs (D)"]}</td></tr>')
    body = f"""<p>Which technology each use case uses, from <code>data/</code>.
<span class="legend"><span class="D">D</span> stated in the text or the catalogue;
<span class="V">V</span> expected, to verify.</span></p>
<table><tr><th>Tech ID</th><th>Technology</th><th>Layer</th>{head}
<th class="num"># UCs (D or V)</th><th class="num"># UCs (D)</th></tr>
{''.join(body_rows)}
</table>
<p class="note">The counts describe this sample of use cases; they are computed from the data and are not a
ranking of use cases or Nodes. Only technologies listed by the use case itself appear here.</p>"""
    return _page("Technology by use case", "matrix", body)


def build(vocab, ucs, outdir):
    """Write the site. Returns the list of files written. Reads only vocab/ and the use case dicts."""
    out = Path(outdir)
    (out / "usecase").mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in (("index.html", _index(vocab, ucs)), ("matrix.html", _matrix(vocab, ucs))):
        (out / name).write_text(text, encoding="utf-8")
        written.append(str(out / name))
    for u in ucs:
        path = out / "usecase" / f'{u["id"]}.html'
        path.write_text(_usecase(vocab, u), encoding="utf-8")
        written.append(str(path))
    return written
