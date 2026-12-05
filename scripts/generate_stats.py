import json
import os
import re
import urllib.request
from collections import Counter

USER = os.environ.get("GITHUB_USER", "onlykrishna")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("STATS_OUT", "stats.svg")

LANG_COLORS = {
    "Dart": "#00B4AB",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Python": "#3572A5",
    "CSS": "#B7F34A",
    "HTML": "#E34F26",
    "Java": "#ED8B00",
    "C++": "#00599C",
}


def fetch_json(url: str):
    headers = {"User-Agent": "profile-stats-updater", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_contributions(user: str):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total = m.group(1) if m else "148"
    levels = re.findall(r'data-level="(\d+)"', html)
    active_days = sum(1 for lv in levels if int(lv) > 0) or 60
    return total, active_days


def build_svg(contrib_total: str, active_days: int, public_count: int, lang_counts: list[tuple[str, int]]) -> str:
    total_lang_repos = sum(c for _, c in lang_counts) or 1

    # Build stacked bar segments across width 528
    bar_x = 640
    bar_w = 528
    segments = []
    cur_x = float(bar_x)
    for idx, (lang, cnt) in enumerate(lang_counts):
        seg_w = (cnt / total_lang_repos) * bar_w
        if idx == len(lang_counts) - 1:
            seg_w = (bar_x + bar_w) - cur_x
        color = LANG_COLORS.get(lang, "#94A3B8")
        rx = 5 if idx in (0, len(lang_counts) - 1) else 2
        segments.append(
            f'<rect x="{cur_x:.1f}" y="82" width="{max(seg_w - 2, 4):.1f}" height="10" rx="{rx}" fill="{color}">'
            f'<animate attributeName="opacity" values="0.75;1;0.75" dur="{2.4 + idx * 0.4:.1f}s" repeatCount="indefinite"/>'
            f"</rect>"
        )
        cur_x += seg_w

    # Build legend items (2 columns, up to 6 languages)
    legend_items = []
    for idx, (lang, cnt) in enumerate(lang_counts[:6]):
        col = idx % 2
        row = idx // 2
        lx = 646 + col * 268
        ly = 126 + row * 30
        pct = (cnt / total_lang_repos) * 100
        color = LANG_COLORS.get(lang, "#94A3B8")
        label = "Dart / Flutter" if lang == "Dart" else lang
        legend_items.append(
            f'<circle cx="{lx}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 12}" y="{ly}" fill="#E2E8F0" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">'
            f'{label} <tspan fill="#94A3B8">{pct:.1f}% ({cnt})</tspan></text>'
        )

    lang_summary = "  ·  ".join(f"{cnt} {('Flutter/Dart' if l == 'Dart' else l)}" for l, cnt in lang_counts[:4])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="224" viewBox="0 0 1200 224" fill="none">
  <defs>
    <linearGradient id="hudBg" x1="0" y1="0" x2="1200" y2="224" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#070B09"/>
      <stop offset="100%" stop-color="#0D1512"/>
    </linearGradient>
    <linearGradient id="hudSweep" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#B7F34A" stop-opacity="0"/>
      <stop offset="50%" stop-color="#22D3EE" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#B7F34A" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <!-- Left HUD: Live Telemetry -->
  <rect x="0" y="0" width="588" height="224" rx="16" fill="url(#hudBg)" stroke="#FFFFFF" stroke-opacity="0.10"/>
  <path d="M 14 30 V 14 H 30" stroke="#B7F34A" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M 558 14 H 574 V 30" stroke="#22D3EE" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round"/>

  <circle cx="34" cy="36" r="4" fill="#B7F34A">
    <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="48" y="40" fill="#B7F34A" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5" font-weight="700" letter-spacing="0.06em">LIVE TELEMETRY // 12-MONTH ACTIVITY</text>
  <line x1="28" y1="56" x2="560" y2="56" stroke="#FFFFFF" stroke-opacity="0.08"/>

  <text x="28" y="112" fill="#F5F7F5" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="40" font-weight="900">{contrib_total}</text>
  <text x="28" y="136" fill="#94A3B8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">Contributions</text>

  <text x="220" y="112" fill="#B7F34A" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="40" font-weight="900">{active_days}</text>
  <text x="220" y="136" fill="#94A3B8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">Active Days</text>

  <text x="404" y="112" fill="#22D3EE" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="40" font-weight="900">{public_count}</text>
  <text x="404" y="136" fill="#94A3B8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">Project Repos</text>

  <rect x="28" y="160" width="532" height="36" rx="8" fill="#0B110E" stroke="#FFFFFF" stroke-opacity="0.06"/>
  <text x="42" y="182" fill="#94A3B8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5">Active Split: <tspan fill="#CBD5E1">{lang_summary}</tspan></text>

  <!-- Right HUD: Language Matrix -->
  <rect x="612" y="0" width="588" height="224" rx="16" fill="url(#hudBg)" stroke="#FFFFFF" stroke-opacity="0.10"/>
  <path d="M 626 30 V 14 H 642" stroke="#22D3EE" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M 1170 14 H 1186 V 30" stroke="#B7F34A" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round"/>

  <text x="640" y="40" fill="#22D3EE" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5" font-weight="700" letter-spacing="0.06em">LANGUAGE MATRIX // AUTO-SYNCED</text>
  <line x1="640" y1="56" x2="1172" y2="56" stroke="#FFFFFF" stroke-opacity="0.08"/>

  {"".join(segments)}
  {"".join(legend_items)}
</svg>
'''


def main():
    repos = fetch_json(f"https://api.github.com/users/{USER}/repos?per_page=100")
    project_repos = [r for r in repos if not r.get("fork") and r.get("name") != USER]
    langs = Counter(r["language"] for r in project_repos if r.get("language"))
    contrib_total, active_days = fetch_contributions(USER)
    svg = build_svg(contrib_total, active_days, len(project_repos), langs.most_common())
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH}: contrib={contrib_total}, active_days={active_days}, repos={len(project_repos)}")


if __name__ == "__main__":
    main()
