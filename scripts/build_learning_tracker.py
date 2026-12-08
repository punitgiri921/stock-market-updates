"""Generate local interactive HTML learning trackers from learning_state.json."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STATE_PATH = ROOT_DIR / "learning_state.json"
OUTPUT_FILENAMES = ("stock_market_learning_tracker.html", "index.html")


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _badge_class(status: str) -> str:
    norm = status.upper()
    if norm in {"DONE", "CONFIRMED", "CURRENT", "ANSWERED", "CORRECT"}:
        return "badge-done"
    if norm in {"NEXT", "IN_PROGRESS", "PARTIALLY_CORRECT"}:
        return "badge-progress"
    if norm in {"OPEN", "WARNING", "OPTIONAL"}:
        return "badge-warning"
    return "badge-locked"


def _render_stages(stages: list[dict[str, Any]]) -> str:
    cards: list[str] = []
    for st in stages:
        deliverables = "".join(f"<li><code>{_esc(d)}</code></li>" for d in st.get("deliverables", []))
        evidence = "".join(f"<li>{_esc(e)}</li>" for e in st.get("evidence", []))
        evidence_html = (
            f"<ul>{evidence}</ul>"
            if evidence
            else "<p class='muted'>Pending implementation &amp; verification at this stage.</p>"
        )
        cards.append(
            f"""
            <div class="card stage-card">
                <div class="card-head">
                    <h3>{_esc(st['title'])}</h3>
                    <span class="badge {_badge_class(st['status'])}">{_esc(st['status'])}</span>
                </div>
                <p class="card-summary">{_esc(st['summary'])}</p>
                <div class="two-col">
                    <div>
                        <h4>Deliverables</h4>
                        <ul>{deliverables}</ul>
                    </div>
                    <div>
                        <h4>Verified Evidence</h4>
                        {evidence_html}
                    </div>
                </div>
            </div>
            """
        )
    return "\n".join(cards)


def _render_why_matrix(rows: list[dict[str, Any]]) -> str:
    trs = []
    for row in rows:
        trs.append(
            f"""
            <tr>
                <td><strong><code>{_esc(row['component'])}</code></strong></td>
                <td>{_esc(row['problem'])}</td>
                <td>{_esc(row['why_needed'])}</td>
                <td>{_esc(row['what_it_does'])}</td>
                <td><span class="badge {_badge_class(row['status'])}">{_esc(row['status'])}</span></td>
            </tr>
            """
        )
    return "\n".join(trs)


def _render_decisions(items: list[dict[str, Any]]) -> str:
    cards = []
    for item in items:
        cards.append(
            f"""
            <div class="card">
                <div class="card-head">
                    <h3>{_esc(item['decision_id'])}: {_esc(item['component'])}</h3>
                    <span class="badge {_badge_class(item['status'])}">{_esc(item['status'])}</span>
                </div>
                <p><strong>Chosen:</strong> {_esc(item['chosen_approach'])}</p>
                <p><strong>Alternative Considered:</strong> {_esc(item['alternative_considered'])}</p>
                <p><strong>Justification:</strong> {_esc(item['justification'])}</p>
            </div>
            """
        )
    return "\n".join(cards)


def _render_concepts(concepts: list[dict[str, Any]]) -> str:
    cards = []
    for c in concepts:
        cards.append(
            f"""
            <div class="card">
                <div class="card-head">
                    <h3>{_esc(c['id'])}: {_esc(c['title'])}</h3>
                    <span class="badge {_badge_class(c['tag'])}">{_esc(c['tag'])}</span>
                </div>
                <div class="tier-grid">
                    <div class="tier-box">
                        <span class="tier-label">Level 1 — Simple</span>
                        <p>{_esc(c['level_1_simple'])}</p>
                    </div>
                    <div class="tier-box">
                        <span class="tier-label">Level 2 — Technical</span>
                        <p>{_esc(c['level_2_technical'])}</p>
                    </div>
                    <div class="tier-box">
                        <span class="tier-label">Level 3 — Senior Engineering</span>
                        <p>{_esc(c['level_3_senior'])}</p>
                    </div>
                </div>
            </div>
            """
        )
    return "\n".join(cards)


def _render_questions(questions: list[dict[str, Any]]) -> str:
    cards = []
    for q in questions:
        answer_block = (
            f"<p><strong>Your Answer / Evaluation:</strong> {_esc(q['evaluation'])}</p>"
            if q.get("evaluation")
            else "<p class='muted'>Awaiting your answer at the stage gate (reply in chat to record &amp; evaluate).</p>"
        )
        cards.append(
            f"""
            <div class="card">
                <div class="card-head">
                    <h3>{_esc(q['id'])} (Stage {_esc(q['stage'])})</h3>
                    <span class="badge {_badge_class(q['status'])}">{_esc(q['status'])}</span>
                </div>
                <p class="question-text">{_esc(q['question'])}</p>
                {answer_block}
                <button class="btn-outline" onclick="openDeepDive('{_esc(q['id'])}')">
                    View Ideal Deep Dive
                </button>
            </div>
            """
        )
    return "\n".join(cards)


def _render_failures(failures: list[dict[str, Any]]) -> str:
    cards = []
    for f in failures:
        cards.append(
            f"""
            <div class="card">
                <div class="card-head">
                    <h3>{_esc(f['id'])}: {_esc(f['failure'])}</h3>
                    <span class="badge badge-warning">FAILURE DRILL</span>
                </div>
                <p><strong>Detected By:</strong> {_esc(f['detector'])}</p>
                <p><strong>Without Guard / Impact:</strong> {_esc(f['impact'])}</p>
                <p><strong>Affected Data:</strong> <code>{_esc(f['affected_data'])}</code></p>
                <p><strong>Recovery:</strong> {_esc(f['recovery'])}</p>
            </div>
            """
        )
    return "\n".join(cards)


def _render_discovery_and_log(state: dict[str, Any]) -> tuple[str, str, str]:
    dom = state.get("discovery_dom", {})
    controls_rows = "\n".join(
        f"<tr><td>{_esc(c['name'])}</td><td><code>{_esc(c['selector'])}</code></td><td>{_esc(c['notes'])}</td></tr>"
        for c in dom.get("controls", [])
    )
    options_rows = "\n".join(
        f"<tr><td>{_esc(o['index'])}</td><td><code>{_esc(o['text'])}</code></td><td><code>{_esc(o['value'])}</code></td><td>{_esc(o['initial_price'])}</td></tr>"
        for o in dom.get("dropdown_options", [])
    )
    changelog_rows = "\n".join(
        f"<tr><td>{_esc(e['date'])}</td><td><strong>{_esc(e['event'])}</strong></td><td>{_esc(e['detail'])}</td></tr>"
        for e in reversed(state.get("learning_changelog", []))
    )
    return controls_rows, options_rows, changelog_rows


def _render_confirmed_rules(rules: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"<tr><td><strong>{_esc(r['area'])}</strong></td><td>{_esc(r['decision'])}</td><td><span class='badge {_badge_class(r['status'])}'>{_esc(r['status'])}</span></td></tr>"
        for r in rules
    )


def render_html(state: dict[str, Any]) -> str:
    """Render complete self-contained HTML learning tracker from state dict."""
    stages = state.get("stages", [])
    done_stages = sum(1 for s in stages if s.get("status") == "DONE")
    total_core_stages = sum(1 for s in stages if s.get("status") != "OPTIONAL")
    evidence_count = sum(len(s.get("evidence", [])) for s in stages)
    open_tqs = sum(1 for q in state.get("technical_questions", []) if q.get("status") == "OPEN")
    confirmed_count = len(state.get("confirmed_decisions", []))

    controls_rows, options_rows, changelog_rows = _render_discovery_and_log(state)
    tq_json = json.dumps(
        {
            q["id"]: {"question": q["question"], "deep_dive": q["deep_dive"]}
            for q in state.get("technical_questions", [])
        }
    ).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{_esc(state['project_name'])} — Master Engineering &amp; Learning Tracker</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <script>
        document.addEventListener('DOMContentLoaded', function () {{
            if (window.mermaid) {{
                mermaid.initialize({{ startOnLoad: true, theme: 'dark', securityLevel: 'loose' }});
            }}
        }});
    </script>
    <style>
        :root {{
            --bg-base: #090d16;
            --bg-card: #111726;
            --bg-elevated: #182236;
            --border-color: #243049;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --text-muted: #64748b;
            --primary: #38bdf8;
            --accent: #818cf8;
            --success: #34d399;
            --warning: #fbbf24;
            --font-main: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            --font-mono: 'JetBrains Mono', monospace;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ background: var(--bg-base); color: var(--text-primary); font-family: var(--font-main); line-height: 1.6; }}
        header {{ background: linear-gradient(180deg, #101828 0%, var(--bg-base) 100%); border-bottom: 1px solid var(--border-color); padding: 1.5rem 2rem; }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 1.25rem 2rem 3rem; }}
        .header-container {{ max-width: 1400px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem; }}
        h1 {{ font-size: 1.45rem; font-weight: 800; }}
        h1 span {{ background: linear-gradient(135deg, #38bdf8 0%, #818cf8 60%, #c084fc 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .subtitle {{ color: var(--text-secondary); font-size: 0.85rem; margin-top: 0.25rem; }}
        .header-badges {{ display: flex; gap: 0.5rem; flex-wrap: wrap; }}
        .badge {{ display: inline-flex; align-items: center; padding: 0.22rem 0.7rem; border-radius: 9999px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }}
        .badge-done {{ background: rgba(52, 211, 153, 0.16); color: var(--success); border: 1px solid rgba(52, 211, 153, 0.35); }}
        .badge-progress {{ background: rgba(56, 189, 248, 0.15); color: var(--primary); border: 1px solid rgba(56, 189, 248, 0.35); }}
        .badge-warning {{ background: rgba(251, 191, 36, 0.15); color: var(--warning); border: 1px solid rgba(251, 191, 36, 0.35); }}
        .badge-locked {{ background: rgba(100, 116, 139, 0.15); color: var(--text-muted); border: 1px solid rgba(100, 116, 139, 0.25); }}
        .kpi-strip {{ max-width: 1400px; margin: 1.25rem auto 0; padding: 0 2rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; }}
        .kpi-card {{ background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 12px; padding: 1rem 1.2rem; }}
        .kpi-label {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); }}
        .kpi-value {{ font-size: 1.5rem; font-weight: 800; color: var(--primary); margin-top: 0.25rem; }}
        .kpi-sub {{ font-size: 0.78rem; color: var(--text-muted); margin-top: 0.2rem; }}
        .tab-bar {{ display: flex; flex-wrap: wrap; gap: 0.5rem; border-bottom: 1px solid var(--border-color); padding-bottom: 0.75rem; margin-bottom: 1.25rem; }}
        .tab-btn {{ background: var(--bg-card); color: var(--text-secondary); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.55rem 0.95rem; font-size: 0.85rem; font-weight: 600; cursor: pointer; }}
        .tab-btn.active {{ background: var(--bg-elevated); color: var(--primary); border-color: var(--primary); }}
        .tab-pane {{ display: none; }}
        .tab-pane.active {{ display: block; }}
        .card {{ background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 12px; padding: 1.2rem 1.35rem; margin-bottom: 1rem; }}
        .card-head {{ display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; flex-wrap: wrap; margin-bottom: 0.65rem; }}
        .card h3 {{ font-size: 1.02rem; color: var(--text-primary); }}
        .card h4 {{ font-size: 0.82rem; color: var(--primary); text-transform: uppercase; letter-spacing: 0.04em; margin: 0.6rem 0 0.35rem; }}
        .card p {{ color: var(--text-secondary); font-size: 0.9rem; margin-bottom: 0.45rem; }}
        .card ul {{ padding-left: 1.25rem; color: var(--text-secondary); font-size: 0.88rem; }}
        .two-col {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }}
        .tier-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.85rem; margin-top: 0.5rem; }}
        .tier-box {{ background: var(--bg-elevated); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.85rem; }}
        .tier-label {{ display: inline-block; font-size: 0.72rem; font-weight: 700; color: var(--accent); text-transform: uppercase; margin-bottom: 0.35rem; }}
        code {{ font-family: var(--font-mono); font-size: 0.82em; color: #7dd3fc; background: rgba(56, 189, 248, 0.08); padding: 0.1rem 0.35rem; border-radius: 4px; }}
        table {{ width: 100%; border-collapse: collapse; background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 10px; overflow: hidden; margin-bottom: 1rem; }}
        th, td {{ text-align: left; padding: 0.75rem 0.9rem; border-bottom: 1px solid var(--border-color); font-size: 0.87rem; vertical-align: top; }}
        th {{ background: var(--bg-elevated); color: var(--primary); font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.04em; }}
        .mermaid-wrap {{ background: var(--bg-elevated); border: 1px solid var(--border-color); border-radius: 10px; padding: 1rem; overflow-x: auto; margin-top: 0.75rem; }}
        .muted {{ color: var(--text-muted); font-style: italic; }}
        .question-text {{ color: var(--text-primary) !important; font-weight: 600; font-size: 0.96rem !important; }}
        .btn-outline {{ background: transparent; color: var(--primary); border: 1px solid var(--primary); border-radius: 7px; padding: 0.4rem 0.85rem; font-size: 0.8rem; font-weight: 600; cursor: pointer; margin-top: 0.35rem; }}
        .btn-outline:hover {{ background: rgba(56, 189, 248, 0.12); }}
        .modal-backdrop {{ display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.72); z-index: 1000; align-items: center; justify-content: center; padding: 1rem; }}
        .modal-backdrop.open {{ display: flex; }}
        .modal-box {{ max-width: 680px; width: 100%; background: var(--bg-card); border: 1px solid var(--primary); border-radius: 12px; padding: 1.4rem; }}
    </style>
</head>
<body>
    <header>
        <div class="header-container">
            <div>
                <h1><span>{_esc(state['project_name'])}</span></h1>
                <p class="subtitle">Mode: <strong>{_esc(state['coaching_mode'])}</strong> | Next Gate: {_esc(state['next_stage_name'])} | Updated: {_esc(state['last_updated'])}</p>
            </div>
            <div class="header-badges">
                <span class="badge badge-done">Local-Only HTML (.gitignore)</span>
                <span class="badge badge-progress">{_esc(state['stage_gate_status']['current_step'])}</span>
            </div>
        </div>
    </header>

    <section class="kpi-strip">
        <div class="kpi-card">
            <div class="kpi-label">Overall Progress</div>
            <div class="kpi-value">{_esc(state['overall_progress_percent'])}%</div>
            <div class="kpi-sub">{done_stages} / {total_core_stages} core stages done</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Current Stage</div>
            <div class="kpi-value">Stage {_esc(state['current_stage'])}</div>
            <div class="kpi-sub">{_esc(state['current_stage_name'])}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Confirmed Rules</div>
            <div class="kpi-value">{confirmed_count}</div>
            <div class="kpi-sub">Locked via /grill-me</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Verified Evidence</div>
            <div class="kpi-value">{evidence_count}</div>
            <div class="kpi-sub">Tests &amp; live DOM checks</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Open Tech Questions</div>
            <div class="kpi-value">{open_tqs}</div>
            <div class="kpi-sub">Check-in questions ready</div>
        </div>
    </section>

    <main class="container">
        <div class="tab-bar">
            <button class="tab-btn active" onclick="switchTab('tab-arch', event)">🏛️ Architecture &amp; Decisions</button>
            <button class="tab-btn" onclick="switchTab('tab-why', event)">📊 "Why We Built This" Matrix</button>
            <button class="tab-btn" onclick="switchTab('tab-roadmap', event)">🗺️ Stage Roadmap &amp; Gates</button>
            <button class="tab-btn" onclick="switchTab('tab-concepts', event)">🧠 Concepts (3-Tier Depth)</button>
            <button class="tab-btn" onclick="switchTab('tab-tq', event)">🎯 Technical Questions &amp; Defense</button>
            <button class="tab-btn" onclick="switchTab('tab-fail', event)">⚠️ Failure Scenarios &amp; Recovery</button>
            <button class="tab-btn" onclick="switchTab('tab-discovery', event)">🔍 Stage 0 Discovery &amp; Changelog</button>
        </div>

        <section id="tab-arch" class="tab-pane active">
            <div class="card">
                <h3>End-to-End Execution Flow (<code>--scenario all</code>: A -&gt; C -&gt; B)</h3>
                <div class="mermaid-wrap">
                    <div class="mermaid">
flowchart LR
    CFG["config/config.json"] --> CLI["main.py (RunID)"]
    CLI --> SCR["Shared Scraper + Decimal Parser"]
    SCR <--> SITE["rpachallenge.com (3s JS Timer)"]
    SCR --> SA["Scenario A (3 Reads + 30s Stale Watch)"]
    SA --> SC["Scenario C (Latest Price -> BUY / SELL / HOLD / UNMATCHED)"]
    SC --> SB["Scenario B (Dedicated Tabs, 30s Poll, Crossing + Recovery)"]
    SA --> XLS["stock_market_results.xlsx"]
    SC --> XLS
    SB --> XLS
    SB --> NOTIF["Local Log / Alerts Sheet (Stage 10: SNS/S3)"]
                    </div>
                </div>
            </div>
            <div class="card">
                <h3>Confirmed Business Rules</h3>
                <table>
                    <thead><tr><th>Area</th><th>Confirmed Decision</th><th>Status</th></tr></thead>
                    <tbody>{_render_confirmed_rules(state.get('confirmed_decisions', []))}</tbody>
                </table>
            </div>
            {_render_decisions(state.get('architecture_decisions', []))}
        </section>

        <section id="tab-why" class="tab-pane">
            <table>
                <thead>
                    <tr><th>Component</th><th>Problem</th><th>Why We Need It</th><th>What It Does</th><th>Status</th></tr>
                </thead>
                <tbody>{_render_why_matrix(state.get('why_we_built_this', []))}</tbody>
            </table>
        </section>

        <section id="tab-roadmap" class="tab-pane">
            {_render_stages(stages)}
        </section>

        <section id="tab-concepts" class="tab-pane">
            {_render_concepts(state.get('concepts', []))}
        </section>

        <section id="tab-tq" class="tab-pane">
            {_render_questions(state.get('technical_questions', []))}
        </section>

        <section id="tab-fail" class="tab-pane">
            {_render_failures(state.get('failure_scenarios', []))}
        </section>

        <section id="tab-discovery" class="tab-pane">
            <div class="card">
                <h3>Live Challenge Page Controls (<code>{_esc(state['challenge_url'])}</code>)</h3>
                <table>
                    <thead><tr><th>Control / Field</th><th>Selector</th><th>Observed Behavior</th></tr></thead>
                    <tbody>{controls_rows}</tbody>
                </table>
                <h4>Exact Dropdown Options (<code>select#country</code>)</h4>
                <table>
                    <thead><tr><th>Index</th><th>Option Text</th><th>Option Value</th><th>Initial Price</th></tr></thead>
                    <tbody>{options_rows}</tbody>
                </table>
            </div>
            <div class="card">
                <h3>Learning &amp; Project Changelog</h3>
                <table>
                    <thead><tr><th>Date</th><th>Event</th><th>Details</th></tr></thead>
                    <tbody>{changelog_rows}</tbody>
                </table>
            </div>
        </section>
    </main>

    <div id="tq-deep-dive-popup" class="modal-backdrop" onclick="if(event.target===this) closeDeepDive()">
        <div class="modal-box">
            <div class="card-head">
                <h3 id="dd-title">Deep Dive</h3>
                <button class="btn-outline" onclick="closeDeepDive()">✕ Close</button>
            </div>
            <p id="dd-question" class="question-text"></p>
            <p id="dd-body"></p>
        </div>
    </div>

    <script id="tq-data" type="application/json">{tq_json}</script>
    <script>
        const TQ_MAP = JSON.parse(document.getElementById('tq-data').textContent);
        function switchTab(tabId, ev) {{
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.remove('active'));
            if (ev && ev.currentTarget) ev.currentTarget.classList.add('active');
            const target = document.getElementById(tabId);
            if (target) target.classList.add('active');
        }}
        function openDeepDive(id) {{
            const item = TQ_MAP[id] || {{ question: '', deep_dive: '' }};
            document.getElementById('dd-title').textContent = id + ' — Senior Engineering Deep Dive';
            document.getElementById('dd-question').textContent = item.question;
            document.getElementById('dd-body').textContent = item.deep_dive;
            document.getElementById('tq-deep-dive-popup').classList.add('open');
        }}
        function closeDeepDive() {{
            document.getElementById('tq-deep-dive-popup').classList.remove('open');
        }}
    </script>
</body>
</html>
"""


def build_trackers(state_path: Path = DEFAULT_STATE_PATH, out_dir: Path = ROOT_DIR) -> list[Path]:
    """Read learning_state.json and write stock_market_learning_tracker.html and index.html."""
    state = json.loads(state_path.read_text(encoding="utf-8"))
    rendered = render_html(state)
    written: list[Path] = []
    for filename in OUTPUT_FILENAMES:
        target = out_dir / filename
        target.write_text(rendered, encoding="utf-8")
        written.append(target)
    return written


if __name__ == "__main__":
    paths = build_trackers()
    for p in paths:
        print(f"Generated: {p}")
