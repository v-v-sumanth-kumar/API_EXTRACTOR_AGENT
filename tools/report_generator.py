import os
import json
from datetime import datetime


def generate_report(endpoints: list, repo_url: str, output_dir: str) -> tuple[str, str]:
    repo_name = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    os.makedirs(output_dir, exist_ok=True)

    json_path = os.path.join(output_dir, f"{repo_name}_{timestamp}.json")
    html_path = os.path.join(output_dir, f"{repo_name}_{timestamp}.html")

    # JSON
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"github_url": repo_url, "extracted_at": datetime.now().isoformat(),
                    "total_endpoints": len(endpoints), "endpoints": endpoints}, f, indent=2)

    # HTML
    colors = {'GET': '#48bb78', 'POST': '#4299e1', 'PUT': '#ed8936',
              'DELETE': '#f56565', 'PATCH': '#9f7aea'}

    def _fmt(s):
        if not s or s == {}:
            return '{}'
        return json.dumps(s, indent=2) if isinstance(s, dict) else str(s)

    cards = ""
    for ep in endpoints:
        method = ep.get("method", "GET").upper()
        color = colors.get(method, "#718096")
        cards += f"""
        <div style="background:#1e293b;margin-bottom:15px;border-radius:8px;border-left:5px solid {color};overflow:hidden">
          <div style="padding:15px;display:flex;align-items:center;gap:15px;background:#334155">
            <span style="background:{color};color:#fff;padding:4px 10px;border-radius:4px;font-weight:bold;min-width:70px;text-align:center">{method}</span>
            <span style="font-family:monospace;font-size:1.1em;color:#e2e8f0">{ep.get('path')}</span>
          </div>
          <div style="padding:10px 15px;color:#94a3b8;font-size:.9em;font-style:italic">{ep.get('description','')}</div>
          <div style="padding:15px;display:flex;gap:15px;background:#0f172a;border-top:1px solid #334155">
            <div style="flex:1"><strong style="color:#38bdf8;font-size:.75em;text-transform:uppercase">Request</strong>
              <pre style="color:#cbd5e1;font-size:12px;white-space:pre-wrap;background:#1e293b;padding:10px;border-radius:4px;margin-top:5px"><code>{_fmt(ep.get('request_schema'))}</code></pre></div>
            <div style="flex:1"><strong style="color:#38bdf8;font-size:.75em;text-transform:uppercase">Response</strong>
              <pre style="color:#cbd5e1;font-size:12px;white-space:pre-wrap;background:#1e293b;padding:10px;border-radius:4px;margin-top:5px"><code>{_fmt(ep.get('response_schema'))}</code></pre></div>
          </div>
        </div>"""

    html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><title>API Report: {repo_name}</title>
    <style>body{{font-family:'Segoe UI',sans-serif;background:#0f172a;color:#f1f5f9;padding:40px}}
    h1{{color:#38bdf8}}.stats{{color:#94a3b8;margin-bottom:30px;border-bottom:1px solid #334155;padding-bottom:20px}}</style>
    </head><body><h1>API Extraction Report: {repo_name}</h1>
    <div class="stats">Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | Endpoints: <strong>{len(endpoints)}</strong></div>
    {cards}</body></html>"""

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"   📄 JSON: {json_path}")
    print(f"   🌐 HTML: {html_path}")
    return json_path, html_path
