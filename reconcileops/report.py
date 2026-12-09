from html import escape
from pathlib import Path
import json
import os
import tempfile

def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.pending-', text=True)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def write_report(out: Path, title: str, summary: dict, rows: list[dict], metadata: dict) -> None:
    payload = {'summary': summary, 'rows': rows, 'metadata': metadata}
    atomic_write(out / 'report.json', json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + '\n')
    cols = list(dict.fromkeys(k for row in rows for k in row))
    def esc(v):
        return escape(str(v), quote=True)
    cards = ''.join(f'<article><small>{esc(k.replace("_", " ").upper())}</small><strong>{esc(v)}</strong></article>' for k,v in summary.items())
    headings = ''.join(f'<th>{esc(c.replace("_", " "))}</th>' for c in cols)
    table = ''.join('<tr>' + ''.join(f'<td>{esc(row.get(c, ""))}</td>' for c in cols) + '</tr>' for row in rows)
    meta = ''.join(f'<p><b>{esc(k)}:</b> {esc(v)}</p>' for k,v in metadata.items())
    html = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f3f6fa;color:#14263a;font:15px system-ui,sans-serif}}main{{max-width:1200px;margin:auto;padding:32px}}header{{border-bottom:2px solid #275d83;padding-bottom:20px}}h1{{font-size:32px;margin:5px 0}}h2{{font-size:19px}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:24px 0}}article{{background:white;border:1px solid #d5dfe8;border-radius:8px;padding:15px}}strong{{display:block;font-size:29px;margin-top:7px}}small{{color:#546779;font-size:11px;letter-spacing:1px}}.panel{{background:white;border:1px solid #d5dfe8;border-radius:8px;padding:18px;margin:16px 0;overflow:auto}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #e0e6ed;vertical-align:top}}th{{background:#edf2f7}}td{{overflow-wrap:anywhere}}input{{padding:10px;border:1px solid #a6b6c7;border-radius:5px;width:min(100%,400px);margin:8px 0 14px}}a{{color:#245c86}}p{{overflow-wrap:anywhere}}footer{{color:#546779;font-size:12px}} </style><main><header><small>ENGINEERING PORTFOLIO / LOCAL REPORT</small><h1>{esc(title)}</h1><a href="report.json">Open machine-readable report</a></header><section class="cards">{cards}</section><section class="panel"><h2>Detailed results</h2><label for="filter">Filter results</label><br><input id="filter" type="search" placeholder="Search any field"><table><thead><tr>{headings}</tr></thead><tbody>{table}</tbody></table></section><section class="panel"><h2>Run evidence</h2>{meta}</section><footer>Generated locally. No external scripts or network calls.</footer></main><script>document.querySelector('#filter').addEventListener('input',e=>{{let q=e.target.value.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q))}})</script></html>'''
    atomic_write(out / 'index.html', html)
