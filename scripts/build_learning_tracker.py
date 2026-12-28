"""Generate local interactive HTML learning trackers from learning_state.json."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STATE_PATH = ROOT_DIR / "learning_state.json"
OUTPUT_FILENAMES = ("stock_market_learning_tracker.html", "index.html")


# Theme controls (Dark / Light switch + background darkness slider).
# --d is the slider value (-10 darker .. 0 default .. 10 lighter); every surface colour derives from it.
THEME_VARS_CSS = """
        :root {
            color-scheme: dark;
            --d: 0;
            --l: max(6 + var(--d) * 0.4, 6 + var(--d));
            --bg-base: hsl(222 42% calc(var(--l) * 1%));
            --bg-card: hsl(223 38% calc((var(--l) + 5) * 1%));
            --bg-elevated: hsl(220 38% calc((var(--l) + 9) * 1%));
            --bg-inset: hsl(222 45% calc((var(--l) + 3) * 1%));
            --bg-code: hsl(222 48% calc((var(--l) - 1) * 1%));
            --border-color: hsl(221 34% calc((var(--l) + 15) * 1%));
            --border-dashed: hsl(215 25% calc((var(--l) + 21) * 1%));
            --text-primary: #f1f5f9;
            --text-secondary: #cbd5e1;
            --text-muted: hsl(215 20% calc((60 + var(--l) * 0.9) * 1%));
            --primary: hsl(198 93% calc((58 + var(--l) * 0.35) * 1%));
            --accent: hsl(234 89% calc((70 + var(--l) * 0.75) * 1%));
            --success: #34d399;
            --warning: #fbbf24;
            --code-text: #7dd3fc;
            --pill-text: #bae6fd;
            --chip-key: #a7f3d0;
            --title-gradient: linear-gradient(135deg, #38bdf8 0%, #818cf8 60%, #c084fc 100%);
        }
        :root[data-theme="light"] {
            color-scheme: light;
            --l: 93 + var(--d) * 0.6;
            --bg-base: hsl(214 32% calc((var(--l)) * 1%));
            --bg-card: hsl(214 40% calc(min(100, var(--l) + 5) * 1%));
            --bg-elevated: hsl(214 34% calc((var(--l) + 1) * 1%));
            --bg-inset: hsl(214 36% calc(min(99, var(--l) + 2.5) * 1%));
            --bg-code: hsl(214 32% calc((var(--l) - 1) * 1%));
            --border-color: hsl(214 24% calc((var(--l) - 13) * 1%));
            --border-dashed: hsl(214 20% calc((var(--l) - 24) * 1%));
            --text-primary: #0f172a;
            --text-secondary: #334155;
            --text-muted: #475569;
            --primary: #075985;
            --accent: #4338ca;
            --success: #065f46;
            --warning: #854d0e;
            --code-text: #075985;
            --pill-text: #0c4a6e;
            --chip-key: #065f46;
            --title-gradient: linear-gradient(135deg, #075985 0%, #4338ca 60%, #7e22ce 100%);
        }
        .display-settings { width: 270px; background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 12px; padding: 0.7rem 0.9rem; font-size: 0.82rem; color: var(--text-secondary); }
        .ds-row { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
        .ds-seg { display: inline-flex; border: 1px solid var(--border-color); border-radius: 7px; overflow: hidden; }
        .ds-seg button { background: none; border: 0; color: var(--text-muted); padding: 0.22rem 0.7rem; font: inherit; cursor: pointer; }
        .ds-seg button + button { border-left: 1px solid var(--border-color); }
        .ds-seg button[aria-pressed="true"] { background: var(--bg-elevated); color: var(--primary); font-weight: 700; }
        .display-settings input[type="range"] { width: 100%; margin: 0.35rem 0 0.2rem; accent-color: var(--primary); cursor: pointer; display: block; }
        .display-settings :focus-visible { outline: 2px solid var(--primary); outline-offset: -2px; }
        .ds-scale { font-weight: 400; font-size: 0.75rem; color: var(--text-muted); }
        .ds-reset { background: none; border: 1px solid var(--border-color); border-radius: 6px; color: var(--text-secondary); font: inherit; padding: 0.1rem 0.6rem; cursor: pointer; }
"""

# Runs in <head> before first paint so a saved light theme never flashes dark.
THEME_BOOT_JS = """
        const THEME_KEY = 'stockTracker.theme';
        const shadeKey = m => 'stockTracker.darkness.' + m;
        const readPref = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
        const writePref = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* storage blocked: still works for this visit */ } };
        const currentMode = () => document.documentElement.dataset.theme === 'light' ? 'light' : 'dark';
        function savedShade(m) {
            const v = Number(readPref(shadeKey(m)));
            return Number.isFinite(v) ? Math.max(-10, Math.min(10, Math.round(v))) : 0;
        }
        document.documentElement.dataset.theme = readPref(THEME_KEY) === 'light' ? 'light' : 'dark';
        document.documentElement.style.setProperty('--d', savedShade(currentMode()));
"""

THEME_PANEL_HTML = """
            <div class="display-settings" role="group" aria-label="Display settings">
                <div class="ds-row" style="margin-bottom:0.5rem;">
                    <span id="ds-mode-label">Mode</span>
                    <div class="ds-seg" role="group" aria-labelledby="ds-mode-label">
                        <button type="button" data-mode="dark" aria-pressed="true">☾ Dark</button>
                        <button type="button" data-mode="light" aria-pressed="false">☀ Light</button>
                    </div>
                </div>
                <div class="ds-row"><label for="ds-slider">Background darkness</label><span id="ds-value">Default</span></div>
                <input type="range" id="ds-slider" min="-10" max="10" step="1" value="0">
                <div class="ds-row ds-scale"><span>Darker</span><button type="button" id="ds-reset" class="ds-reset">Reset</button><span>Lighter</span></div>
            </div>
"""

THEME_JS = """
        const dsSlider = document.getElementById('ds-slider');
        const diagrams = Array.from(document.querySelectorAll('.mermaid')).map(el => ({ el, src: el.textContent }));
        let drawnMode = null;
        let drawQueue = Promise.resolve();
        // Mermaid bakes colours into its SVG, so redraw on a mode change (only while visible, or sizes come out wrong).
        function drawDiagrams() {
            drawQueue = drawQueue.then(async () => {
                const m = currentMode();
                const visible = diagrams.length > 0 && diagrams.every(d => d.el.offsetParent !== null);
                if (!window.mermaid || !visible || m === drawnMode) return;
                mermaid.initialize({ startOnLoad: false, theme: m === 'light' ? 'default' : 'dark', securityLevel: 'loose' });
                diagrams.forEach(d => { d.el.removeAttribute('data-processed'); d.el.textContent = d.src; });
                await mermaid.run({ nodes: diagrams.map(d => d.el) });
                drawnMode = m;
            }).catch(err => console.error('Diagram redraw failed', err));
        }
        function setShade(v, save) {
            document.documentElement.style.setProperty('--d', v);
            dsSlider.value = v;
            const text = v === 0 ? 'Default' : Math.abs(v) + (v < 0 ? ' darker' : ' lighter');
            document.getElementById('ds-value').textContent = text;
            dsSlider.setAttribute('aria-valuetext', text);
            if (save) writePref(shadeKey(currentMode()), v);
        }
        function setMode(m, save) {
            document.documentElement.dataset.theme = m;
            document.querySelectorAll('.ds-seg button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.mode === m)));
            if (save) writePref(THEME_KEY, m);
            setShade(savedShade(m), false);
            drawDiagrams();
        }
        document.querySelectorAll('.ds-seg button').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode, true)));
        dsSlider.addEventListener('input', () => setShade(Number(dsSlider.value), true));
        document.getElementById('ds-reset').addEventListener('click', () => setShade(0, true));
        setMode(currentMode(), false);
"""


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _badge_class(status: str) -> str:
    norm = status.upper()
    if norm in {"DONE", "CONFIRMED", "CURRENT", "ANSWERED", "CORRECT", "PROVISIONED"}:
        return "badge-done"
    if norm in {"NEXT", "IN_PROGRESS", "PARTIALLY_CORRECT"}:
        return "badge-progress"
    if norm in {"OPEN", "WARNING", "OPTIONAL"}:
        return "badge-warning"
    return "badge-locked"


def _tech_box(text: str, label: str = "Technical Details (Code & Selectors)") -> str:
    if not text:
        return ""
    return (
        f'<div class="tech-box">'
        f'<div class="tech-label">{_esc(label)}</div>'
        f'<div class="tech-body">{_esc(text)}</div>'
        f'</div>'
    )


def _render_confirmed_rules(rules: list[dict[str, Any]]) -> str:
    rows = []
    for r in rules:
        rows.append(
            f"""
            <tr>
                <td><strong>{_esc(r['area'])}</strong></td>
                <td>
                    <div>{_esc(r['simple_english'])}</div>
                    <div class="tech-inline"><strong>Technical:</strong> {_esc(r['technical_details'])}</div>
                </td>
                <td><span class="badge {_badge_class(r['status'])}">{_esc(r['status'])}</span></td>
            </tr>
            """
        )
    return "\n".join(rows)


def _render_decisions(items: list[dict[str, Any]]) -> str:
    cards = []
    for item in items:
        cards.append(
            f"""
            <div class="card">
                <div class="card-head">
                    <h3>{_esc(item['component'])}</h3>
                    <span class="badge {_badge_class(item['status'])}">{_esc(item['status'])}</span>
                </div>
                <p class="plain-lead">{_esc(item['simple_english'])}</p>
                {_tech_box(item['technical_details'], f"Technical Note ({item['decision_id']})")}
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
                <td><strong>{_esc(row['component'])}</strong></td>
                <td>{_esc(row['simple_problem'])}</td>
                <td>{_esc(row['why_needed'])}</td>
                <td>
                    <div>{_esc(row['what_it_does'])}</div>
                    <div class="tech-inline"><strong>Code / File:</strong> <code>{_esc(row['technical_name'])}</code></div>
                </td>
                <td><span class="badge {_badge_class(row['status'])}">{_esc(row['status'])}</span></td>
            </tr>
            """
        )
    return "\n".join(trs)


def _render_stages(stages: list[dict[str, Any]]) -> str:
    cards: list[str] = []
    for st in stages:
        evidence = "".join(f"<li>{_esc(e)}</li>" for e in st.get("evidence", []))
        evidence_html = (
            f"<h4>What We Verified So Far</h4><ul>{evidence}</ul>"
            if evidence
            else "<p class='muted'>Not built yet — waiting for earlier stages to finish.</p>"
        )
        cards.append(
            f"""
            <div class="card stage-card">
                <div class="card-head">
                    <h3>{_esc(st['title'])}</h3>
                    <span class="badge {_badge_class(st['status'])}">{_esc(st['status'])}</span>
                </div>
                <p class="plain-lead">{_esc(st['simple_summary'])}</p>
                {evidence_html}
                {_tech_box(st['technical_details'], "Technical Deliverables & Files")}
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
                    <h3>{_esc(c['title'])}</h3>
                    <span class="badge {_badge_class(c['tag'])}">{_esc(c['tag'])}</span>
                </div>
                <div class="simple-callout">
                    <span class="tier-label-simple">Plain English (Start Here)</span>
                    <p>{_esc(c['level_1_simple'])}</p>
                </div>
                <div class="tier-grid">
                    <div class="tier-box">
                        <span class="tier-label">Technical Explanation (How Code Does It)</span>
                        <p>{_esc(c['level_2_technical'])}</p>
                    </div>
                    <div class="tier-box">
                        <span class="tier-label">Senior Engineering Note (Production &amp; Edge Cases)</span>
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
            f"<p><strong>Your Answer &amp; Feedback:</strong> {_esc(q['evaluation'])}</p>"
            if q.get("evaluation")
            else "<p class='muted'>Waiting for your answer in chat — explain it in your own plain words!</p>"
        )
        cards.append(
            f"""
            <div class="card">
                <div class="card-head">
                    <h3>Check-In Question {_esc(q['id'])} (Stage {_esc(q['stage'])})</h3>
                    <span class="badge {_badge_class(q['status'])}">{_esc(q['status'])}</span>
                </div>
                <p class="question-text">{_esc(q['simple_question'])}</p>
                {answer_block}
                {_render_visual_diagram(q.get('visual_diagram'))}
                {_tech_box(q.get('technical_context', ''), "Technical Reference (Optional)")}
                <button class="btn-outline" onclick="openDeepDive('{_esc(q['id'])}')">
                    Show Answer &amp; Explanation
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
                    <h3>{_esc(f['simple_failure'])}</h3>
                    <span class="badge badge-warning">Safety Net ({_esc(f['id'])})</span>
                </div>
                <p><strong>How We Catch It:</strong> {_esc(f['how_detected'])}</p>
                <p><strong>What Would Happen Without This Check:</strong> {_esc(f['without_guard'])}</p>
                <p><strong>How the Robot Recovers:</strong> {_esc(f['recovery'])}</p>
                {_tech_box(f['technical_details'], "Technical Implementation")}
            </div>
            """
        )
    return "\n".join(cards)


def _render_discovery_and_log(state: dict[str, Any]) -> tuple[str, str, str, str]:
    dom = state.get("discovery_dom", {})
    simple_summary = _esc(dom.get("simple_summary", ""))
    controls_rows = "\n".join(
        f"<tr><td>{_esc(c['name'])}</td><td><code>{_esc(c['selector'])}</code></td><td>{_esc(c['notes'])}</td></tr>"
        for c in dom.get("controls", [])
    )
    options_rows = "\n".join(
        f"<tr><td>{_esc(o['index'])}</td><td><code>{_esc(o['text'])}</code></td><td><code>{_esc(o['value'])}</code></td><td>{_esc(o['initial_price'])}</td></tr>"
        for o in dom.get("dropdown_options", [])
    )
    changelog_rows = "\n".join(
        f"<tr><td>{_esc(e['date'])}</td><td><strong>{_esc(e['event'])}</strong></td><td><div>{_esc(e['simple_detail'])}</div><div class='tech-inline'><strong>Technical:</strong> {_esc(e['technical_detail'])}</div></td></tr>"
        for e in reversed(state.get("learning_changelog", []))
    )
    return simple_summary, controls_rows, options_rows, changelog_rows


def _render_aws_steps(steps: list[Any]) -> str:
    """Render AWS provisioning steps cleanly as Option A numbered cards separating actions, clicks, values, and code."""
    if not steps:
        return ""
    cards: list[str] = []
    for idx, item in enumerate(steps, start=1):
        num_label = f"{idx:02d}"
        if isinstance(item, dict):
            action_html = f'<div class="step-action">{_esc(item.get("action", ""))}</div>'

            clicks = item.get("clicks") or []
            clicks_html = ""
            if clicks:
                pills = '<span class="ui-arrow">→</span>'.join(
                    f'<span class="ui-pill">{_esc(c)}</span>' for c in clicks
                )
                clicks_html = f'<div class="click-path"><span class="meta-tag">Clicks</span>{pills}</div>'

            values = item.get("values") or []
            values_html = ""
            if values:
                chips = "".join(
                    f'<span class="val-chip"><span class="val-key">{_esc(v.get("label", ""))}:</span> '
                    f'<code class="val-val">{_esc(v.get("value", ""))}</code></span>'
                    for v in values
                )
                values_html = f'<div class="value-chips"><span class="meta-tag">Set Values</span>{chips}</div>'

            cmd = item.get("command", "")
            cmd_html = f'<pre class="code-snippet"><code>{_esc(cmd)}</code></pre>' if cmd else ""

            note = item.get("note", "")
            note_html = f'<div class="step-note">{_esc(note)}</div>' if note else ""

            body_html = f"{action_html}{clicks_html}{values_html}{cmd_html}{note_html}"
        else:
            body_html = f'<div class="step-action">{_esc(item)}</div>'

        cards.append(
            f'<div class="step-card">'
            f'<div class="step-num">{num_label}</div>'
            f'<div class="step-body">{body_html}</div>'
            f'</div>'
        )
    return f'<div class="step-cards">{"".join(cards)}</div>'


def _render_command_breakdown(breakdowns: list[dict[str, Any]]) -> str:
    """Render statement-by-statement command and pipe explanations in dedicated visual cards."""
    if not breakdowns:
        return ""
    groups: list[str] = []
    for grp in breakdowns:
        part_cards: list[str] = []
        for part in grp.get("parts", []):
            snippet = part.get("snippet", "")
            snippet_html = (
                f'<pre class="cmd-part-snippet"><code>{_esc(snippet)}</code></pre>' if snippet else ""
            )
            part_cards.append(
                f'<div class="cmd-part-card">'
                f'<span class="cmd-part-role">{_esc(part.get("role", ""))}</span>'
                f'{snippet_html}'
                f'<p class="cmd-part-exp">{_esc(part.get("explanation", ""))}</p>'
                f'</div>'
            )
        groups.append(
            f'<div class="cmd-breakdown-group">'
            f'<div class="cmd-breakdown-title">{_esc(grp.get("title", "Command Breakdown"))}</div>'
            f'<div class="cmd-parts-grid">{"".join(part_cards)}</div>'
            f'</div>'
        )
    return "".join(groups)


def _render_visual_diagram(diagram: dict[str, Any] | None) -> str:
    """Render an optional reference image/diagram card (AWS steps, check-in questions, top of AWS tab)."""
    if not diagram or not diagram.get("src"):
        return ""
    title = diagram.get("title", "Visual Flow Reference")
    src = diagram["src"]
    alt = diagram.get("alt", title)
    caption = diagram.get("caption", "")
    max_width = diagram.get("max_width_px")
    frame_style = f' style="max-width:{int(max_width)}px; margin:0 auto;"' if max_width else ""
    img_html = f'<img src="{_esc(src)}" alt="{_esc(alt)}" />'
    if max_width:  # shrunken diagrams open full size on click
        img_html = f'<a href="{_esc(src)}" target="_blank" rel="noopener" title="Open full size">{img_html}</a>'
    caption_html = f'<p class="step-note" style="margin-top:0.55rem;">{_esc(caption)}</p>' if caption else ""
    return (
        f'<div class="visual-diagram-card">'
        f'<div class="visual-diagram-head">'
        f'<span class="tier-label-simple" style="margin-bottom:0;">Visual Flow Reference</span>'
        f'<span class="visual-diagram-title">{_esc(title)}</span>'
        f'</div>'
        f'<div class="visual-diagram-frame"{frame_style}>'
        f'{img_html}'
        f'</div>'
        f'{caption_html}'
        f'</div>'
    )


def _render_reference_toggles(toggles: list[dict[str, Any]]) -> str:
    """Render collapsible <details> explanation/reference tables inside an AWS resource step."""
    if not toggles:
        return ""
    blocks: list[str] = []
    for tog in toggles:
        title = _esc(tog.get("title", "Reference Details"))
        badge = tog.get("badge", "")
        badge_html = f'<span class="aws-toggle-badge">{_esc(badge)}</span>' if badge else ""
        plain = tog.get("plain_english", "")
        plain_html = (
            f'<div class="simple-callout" style="margin-bottom:0.75rem;">'
            f'<span class="tier-label-simple">Plain English Purpose</span>'
            f'<p>{_esc(plain)}</p></div>'
            if plain
            else ""
        )
        cols = tog.get("columns") or []
        ths = "".join(f"<th>{_esc(c)}</th>" for c in cols)
        code_cols = tog.get("code_columns")
        trs_list: list[str] = []
        for row in tog.get("rows") or []:
            cells: list[str] = []
            active_code_cols = set(code_cols) if code_cols is not None else {0, len(row) - 1}
            for idx, cell in enumerate(row):
                if idx in active_code_cols:
                    if code_cols is not None:
                        cells.append(f"<td><strong>{_esc(cell)}</strong></td>")
                    else:
                        cells.append(f"<td><code>{_esc(cell)}</code></td>")
                else:
                    cells.append(f"<td>{_esc(cell)}</td>")
            trs_list.append(f"<tr>{''.join(cells)}</tr>")
        table_html = (
            f'<table class="aws-toggle-table"><thead><tr>{ths}</tr></thead>'
            f'<tbody>{"".join(trs_list)}</tbody></table>'
            if cols
            else ""
        )
        bullets = tog.get("bullets") or []
        bullets_html = ""
        if bullets:
            items: list[str] = []
            for b in bullets:
                if isinstance(b, dict):
                    lead = b.get("lead", "")
                    body = b.get("body", "")
                    lead_part = f"<strong>{_esc(lead)}</strong> " if lead else ""
                    items.append(f"<li>{lead_part}{_esc(body)}</li>")
                else:
                    items.append(f"<li>{_esc(b)}</li>")
            bullets_html = f'<ul class="aws-toggle-bullets">{"".join(items)}</ul>'
        open_attr = " open" if tog.get("default_open") else ""
        blocks.append(
            f'<details class="aws-toggle"{open_attr}>'
            f'<summary class="aws-toggle-summary">'
            f'<span class="aws-toggle-left"><span class="aws-toggle-chevron">▸</span>'
            f'<span class="aws-toggle-title">{title}</span>{badge_html}</span>'
            f'<span class="aws-toggle-hint">Click to expand / minimize</span>'
            f'</summary>'
            f'<div class="aws-toggle-body">{plain_html}{table_html}{bullets_html}</div>'
            f'</details>'
        )
    return f'<div class="aws-toggles">{"".join(blocks)}</div>'


def _render_aws_provisioning(aws_data: dict[str, Any]) -> str:
    if not aws_data:
        return "<div class='card'><p class='muted'>Stage 10 AWS Console provisioning has not started yet.</p></div>"

    overview = _esc(aws_data.get("simple_overview", ""))
    meta_rows = "".join(
        f"<tr><td><strong>{_esc(k)}</strong></td><td><code>{_esc(v)}</code></td></tr>"
        for k, v in aws_data.get("environment_summary", {}).items()
    )

    method_labels = {
        "console": "🖥️ AWS Console UI",
        "cli": "⌨️ AWS CLI",
        "sdk": "🐍 Python SDK (boto3)",
        "cdk": "🏗️ AWS CDK (Python)",
    }

    step_rows: list[str] = []
    for st in aws_data.get("steps", []):
        step_no = st["step_no"]
        methods = st.get("methods")
        if methods:
            btns: list[str] = []
            panes: list[str] = []
            for m_key in ("console", "cli", "sdk", "cdk"):
                m_obj = methods.get(m_key)
                if not m_obj:
                    continue
                active_cls = " active" if len(btns) == 0 else ""
                pane_id = f"aws-s{step_no}-{m_key}"
                label = method_labels.get(m_key, m_key.upper())
                btns.append(
                    f'<button class="method-btn{active_cls}" '
                    f"onclick=\"switchAwsMethod('{_esc(step_no)}', '{_esc(m_key)}', event)\">{_esc(label)}</button>"
                )
                steps_html = _render_aws_steps(m_obj.get("steps", []))
                code_str = m_obj.get("code", "")
                code_html = f"<pre class='code-snippet'><code>{_esc(code_str)}</code></pre>" if code_str else ""
                breakdown_html = _render_command_breakdown(m_obj.get("command_breakdown", []))
                note_str = m_obj.get("when_to_use", "")
                note_html = (
                    f"<div class='simple-callout' style='margin-top:0.6rem;'><span class='tier-label-simple'>When Engineers Pick This Method</span><p>{_esc(note_str)}</p></div>"
                    if note_str
                    else ""
                )
                panes.append(
                    f'<div id="{_esc(pane_id)}" class="method-pane aws-step-{_esc(step_no)}-pane{active_cls}">'
                    f"{note_html}{steps_html}{code_html}{breakdown_html}</div>"
                )
            method_block = (
                f'<div class="method-bar">{"".join(btns)}</div>'
                f'<div class="method-panes">{"".join(panes)}</div>'
            )
        else:
            method_block = _render_aws_steps(st.get("console_steps", []))

        example_html = (
            f"<div class='tier-box'><span class='tier-label'>🌍 Real-World Example</span>"
            f"<p>{_esc(st['real_world_example'])}</p></div>"
            if st.get("real_world_example")
            else ""
        )
        usecase_html = (
            f"<div class='tier-box'><span class='tier-label'>📈 Actual Use Case in This Project</span>"
            f"<p>{_esc(st['project_use_case'])}</p></div>"
            if st.get("project_use_case")
            else ""
        )
        context_grid = (
            f"<div class='tier-grid' style='margin:0.65rem 0 0.75rem;'>{example_html}{usecase_html}</div>"
            if (example_html or usecase_html)
            else ""
        )

        visual_html = _render_visual_diagram(st.get("visual_diagram"))
        concept_guides_html = _render_reference_toggles(st.get("concept_guides", []))
        toggles_html = _render_reference_toggles(st.get("reference_toggles", []))

        notes_list = st.get("provisioning_notes", [])
        notes_html = ""
        if notes_list:
            note_items = "".join(f"<li>{_esc(n)}</li>" for n in notes_list)
            notes_html = (
                f"<div class='tech-box' style='border-style:solid; border-color:rgba(56,189,248,0.45);'>"
                f"<div class='tech-label' style='color:var(--primary);'>📋 What We Provisioned &amp; Verification Notes</div>"
                f"<ul style='margin-top:0.4rem; margin-bottom:0;'>{note_items}</ul>"
                f"</div>"
            )

        is_active = str(st.get("status", "")).upper() in {"IN_PROGRESS", "NEXT"}
        open_attr = " open" if is_active else ""

        step_rows.append(
            f"""
            <details class="card aws-step-card"{open_attr} ontoggle="syncAwsToggleAllLabel()">
                <summary class="aws-step-summary">
                    <span class="aws-step-left">
                        <span class="aws-step-chevron">▸</span>
                        <span class="aws-step-title">Step {_esc(step_no)}: {_esc(st['service'])} — {_esc(st['resource_label'])}</span>
                    </span>
                    <span class="badge {_badge_class(st['status'])}">{_esc(st['status'])}</span>
                </summary>
                <div class="aws-step-body">
                    <div class="simple-callout">
                        <span class="tier-label-simple">🎯 Resource Purpose (Plain English)</span>
                        <p>{_esc(st['simple_purpose'])}</p>
                    </div>
                    {context_grid}
                    {visual_html}
                    {concept_guides_html}
                    {method_block}
                    {toggles_html}
                    {notes_html}
                    {_tech_box(st['exact_configuration'], "Configuration & Status Record")}
                </div>
            </details>
            """
        )

    return f"""
        <div class="card">
            <div class="card-head">
                <h3>Stage 10: AWS Provisioning Guide &amp; Configuration Log (Console, CLI, SDK &amp; CDK)</h3>
                <button type="button" id="aws-toggle-all-btn" class="btn-outline" style="margin-top:0;" onclick="toggleAllAwsSteps()">⊞ Expand All Steps</button>
            </div>
            <p class="plain-lead">{overview}</p>
            <table>
                <thead><tr><th>Environment Setting</th><th>Target Value</th></tr></thead>
                <tbody>{meta_rows}</tbody>
            </table>
        </div>
        {"".join(step_rows)}
    """


def render_html(state: dict[str, Any]) -> str:
    """Render complete self-contained HTML learning tracker from state dict."""
    stages = state.get("stages", [])
    done_stages = sum(1 for s in stages if s.get("status") == "DONE")
    total_core_stages = sum(1 for s in stages if s.get("status") != "OPTIONAL")
    evidence_count = sum(len(s.get("evidence", [])) for s in stages)
    open_tqs = sum(1 for q in state.get("technical_questions", []) if q.get("status") == "OPEN")
    confirmed_count = len(state.get("confirmed_decisions", []))

    simple_dom_summary, controls_rows, options_rows, changelog_rows = _render_discovery_and_log(state)
    tq_json = json.dumps(
        {
            q["id"]: {
                "question": q["simple_question"],
                "simple_deep_dive": q["simple_deep_dive"],
                "technical_deep_dive": q.get("technical_deep_dive", ""),
            }
            for q in state.get("technical_questions", [])
        }
    ).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{_esc(state['project_name'])} — Learning Guide &amp; Progress Tracker</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <script>{THEME_BOOT_JS}</script>
    <style>
{THEME_VARS_CSS}
        :root {{
            --font-main: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            --font-mono: 'JetBrains Mono', monospace;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ background: var(--bg-base); color: var(--text-primary); font-family: var(--font-main); line-height: 1.65; }}
        header {{ background: linear-gradient(180deg, var(--bg-card) 0%, var(--bg-base) 100%); border-bottom: 1px solid var(--border-color); padding: 1.5rem 2rem; }}
        .container {{ max-width: 1360px; margin: 0 auto; padding: 1.25rem 2rem 3rem; }}
        .header-container {{ max-width: 1360px; margin: 0 auto; display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem; }}
        h1 {{ font-size: 1.5rem; font-weight: 800; }}
        h1 span {{ background: var(--title-gradient); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
        .subtitle {{ color: var(--text-secondary); font-size: 0.92rem; margin-top: 0.25rem; }}
        .header-badges {{ margin-top: 0.75rem; display: flex; gap: 0.5rem; flex-wrap: wrap; }}
        .badge {{ display: inline-flex; align-items: center; padding: 0.22rem 0.72rem; border-radius: 9999px; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; }}
        .badge-done {{ background: rgba(52, 211, 153, 0.16); color: var(--success); border: 1px solid rgba(52, 211, 153, 0.35); }}
        .badge-progress {{ background: rgba(56, 189, 248, 0.15); color: var(--primary); border: 1px solid rgba(56, 189, 248, 0.35); }}
        .badge-warning {{ background: rgba(251, 191, 36, 0.15); color: var(--warning); border: 1px solid rgba(251, 191, 36, 0.35); }}
        .badge-locked {{ background: rgba(100, 116, 139, 0.15); color: var(--text-muted); border: 1px solid rgba(100, 116, 139, 0.25); }}
        .kpi-strip {{ max-width: 1360px; margin: 1.25rem auto 0; padding: 0 2rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; }}
        .kpi-card {{ background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 12px; padding: 1rem 1.2rem; }}
        .kpi-label {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted); }}
        .kpi-value {{ font-size: 1.5rem; font-weight: 800; color: var(--primary); margin-top: 0.2rem; }}
        .kpi-sub {{ font-size: 0.82rem; color: var(--text-secondary); margin-top: 0.2rem; }}
        .tab-bar {{ display: flex; flex-wrap: wrap; gap: 0.5rem; border-bottom: 1px solid var(--border-color); padding-bottom: 0.75rem; margin-bottom: 1.25rem; }}
        .tab-btn {{ background: var(--bg-card); color: var(--text-secondary); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.55rem 0.95rem; font-size: 0.86rem; font-weight: 600; cursor: pointer; }}
        .tab-btn.active {{ background: var(--bg-elevated); color: var(--primary); border-color: var(--primary); }}
        .tab-pane {{ display: none; }}
        .tab-pane.active {{ display: block; }}
        .card {{ background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 12px; padding: 1.25rem 1.4rem; margin-bottom: 1rem; }}
        .card-head {{ display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; flex-wrap: wrap; margin-bottom: 0.65rem; }}
        .card h3 {{ font-size: 1.05rem; color: var(--text-primary); }}
        .card h4 {{ font-size: 0.82rem; color: var(--success); text-transform: uppercase; letter-spacing: 0.04em; margin: 0.65rem 0 0.35rem; }}
        .card p {{ color: var(--text-secondary); font-size: 0.94rem; margin-bottom: 0.5rem; }}
        .plain-lead {{ color: var(--text-primary) !important; font-size: 0.98rem !important; }}
        .card ul {{ padding-left: 1.25rem; color: var(--text-secondary); font-size: 0.92rem; margin-bottom: 0.5rem; }}
        .simple-callout {{ background: rgba(52, 211, 153, 0.07); border: 1px solid rgba(52, 211, 153, 0.28); border-radius: 9px; padding: 0.9rem 1rem; margin-bottom: 0.85rem; }}
        .simple-callout p {{ color: var(--text-primary); font-size: 0.96rem; margin-bottom: 0; }}
        .tier-label-simple {{ display: inline-block; font-size: 0.74rem; font-weight: 800; color: var(--success); text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 0.25rem; }}
        .tech-box {{ background: var(--bg-inset); border: 1px dashed var(--border-dashed); border-radius: 8px; padding: 0.7rem 0.9rem; margin-top: 0.65rem; }}
        .tech-label {{ font-size: 0.72rem; font-weight: 700; color: var(--accent); text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 0.2rem; }}
        .tech-body {{ font-size: 0.84rem; color: var(--text-muted); font-family: var(--font-mono); }}
        .tech-inline {{ margin-top: 0.35rem; font-size: 0.8rem; color: var(--text-muted); }}
        .tier-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 0.85rem; }}
        .tier-box {{ background: var(--bg-elevated); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.85rem; }}
        .tier-box p {{ font-size: 0.86rem; color: var(--text-muted); margin-bottom: 0; }}
        .tier-label {{ display: inline-block; font-size: 0.72rem; font-weight: 700; color: var(--accent); text-transform: uppercase; margin-bottom: 0.3rem; }}
        code {{ font-family: var(--font-mono); font-size: 0.84em; color: var(--code-text); background: rgba(56, 189, 248, 0.08); padding: 0.1rem 0.35rem; border-radius: 4px; }}
        table {{ width: 100%; border-collapse: collapse; background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 10px; overflow: hidden; margin-bottom: 1rem; }}
        th, td {{ text-align: left; padding: 0.78rem 0.95rem; border-bottom: 1px solid var(--border-color); font-size: 0.9rem; vertical-align: top; }}
        th {{ background: var(--bg-elevated); color: var(--primary); font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.04em; }}
        .mermaid-wrap {{ background: var(--bg-elevated); border: 1px solid var(--border-color); border-radius: 10px; padding: 1rem; overflow-x: auto; margin-top: 0.75rem; }}
        .muted {{ color: var(--text-muted); font-style: italic; }}
        .question-text {{ color: var(--text-primary) !important; font-weight: 600; font-size: 1rem !important; }}
        .btn-outline {{ background: transparent; color: var(--primary); border: 1px solid var(--primary); border-radius: 7px; padding: 0.45rem 0.9rem; font-size: 0.82rem; font-weight: 600; cursor: pointer; margin-top: 0.65rem; }}
        .btn-outline:hover {{ background: rgba(56, 189, 248, 0.12); }}
        .modal-backdrop {{ display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.75); z-index: 1000; align-items: center; justify-content: center; padding: 1rem; }}
        .modal-backdrop.open {{ display: flex; }}
        .modal-box {{ max-width: 700px; width: 100%; background: var(--bg-card); border: 1px solid var(--primary); border-radius: 12px; padding: 1.4rem; }}
        .method-bar {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin: 0.75rem 0 0.65rem; }}
        .method-btn {{ background: var(--bg-elevated); color: var(--text-secondary); border: 1px solid var(--border-color); border-radius: 7px; padding: 0.4rem 0.78rem; font-size: 0.8rem; font-weight: 600; cursor: pointer; }}
        .method-btn.active {{ background: rgba(56, 189, 248, 0.16); color: var(--primary); border-color: var(--primary); }}
        .method-pane {{ display: none; }}
        .method-pane.active {{ display: block; }}
        .code-snippet {{ background: var(--bg-code); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.85rem 1rem; overflow-x: auto; margin-top: 0.55rem; line-height: 1.5; }}
        .code-snippet code {{ background: transparent; padding: 0; color: var(--text-primary); font-size: 0.82rem; white-space: pre; }}
        .step-cards {{ display: flex; flex-direction: column; gap: 0.65rem; margin: 0.65rem 0; }}
        .step-card {{ background: var(--bg-elevated); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.82rem 1rem; display: flex; gap: 0.85rem; align-items: flex-start; }}
        .step-num {{ min-width: 2rem; height: 2rem; border-radius: 8px; background: rgba(56, 189, 248, 0.14); border: 1px solid rgba(56, 189, 248, 0.35); color: var(--primary); font-family: var(--font-mono); font-size: 0.8rem; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; margin-top: 0.08rem; }}
        .step-body {{ flex: 1; min-width: 0; }}
        .step-action {{ color: var(--text-primary); font-size: 0.94rem; font-weight: 600; line-height: 1.45; }}
        .click-path, .value-chips {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.38rem; margin-top: 0.48rem; }}
        .meta-tag {{ font-size: 0.69rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); margin-right: 0.15rem; }}
        .ui-pill {{ background: rgba(56, 189, 248, 0.13); border: 1px solid rgba(56, 189, 248, 0.35); color: var(--pill-text); font-size: 0.79rem; font-weight: 600; padding: 0.16rem 0.56rem; border-radius: 6px; }}
        .ui-arrow {{ color: var(--text-muted); font-size: 0.82rem; font-weight: 700; }}
        .val-chip {{ background: rgba(52, 211, 153, 0.09); border: 1px solid rgba(52, 211, 153, 0.3); padding: 0.16rem 0.56rem; border-radius: 6px; font-size: 0.8rem; display: inline-flex; align-items: center; gap: 0.32rem; }}
        .val-key {{ color: var(--chip-key); font-weight: 600; }}
        .val-val {{ background: transparent; padding: 0; color: var(--text-primary); font-size: 0.8rem; }}
        .step-note {{ font-size: 0.84rem; color: var(--text-secondary); margin-top: 0.42rem; line-height: 1.45; }}
        .cmd-breakdown-group {{ margin-top: 0.85rem; background: var(--bg-inset); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.9rem 1rem; }}
        .cmd-breakdown-title {{ font-size: 0.86rem; font-weight: 700; color: var(--primary); margin-bottom: 0.6rem; }}
        .cmd-parts-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 0.65rem; }}
        .cmd-part-card {{ background: var(--bg-elevated); border: 1px solid var(--border-color); border-radius: 8px; padding: 0.72rem 0.85rem; }}
        .cmd-part-role {{ display: inline-block; font-size: 0.72rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em; color: var(--accent); margin-bottom: 0.35rem; }}
        .cmd-part-snippet {{ background: var(--bg-code); border: 1px solid var(--border-color); border-radius: 6px; padding: 0.45rem 0.6rem; margin-bottom: 0.45rem; overflow-x: auto; }}
        .cmd-part-snippet code {{ background: transparent; padding: 0; color: var(--code-text); font-size: 0.78rem; white-space: pre-wrap; word-break: break-all; }}
        .cmd-part-exp {{ font-size: 0.84rem !important; color: var(--text-secondary) !important; margin-bottom: 0 !important; line-height: 1.45; }}
        .aws-toggles {{ display: flex; flex-direction: column; gap: 0.6rem; margin-top: 0.85rem; }}
        .aws-toggle {{ background: var(--bg-inset); border: 1px solid var(--border-color); border-radius: 10px; overflow: hidden; }}
        .aws-toggle[open] {{ border-color: rgba(56, 189, 248, 0.45); }}
        .aws-toggle-summary {{ list-style: none; cursor: pointer; padding: 0.75rem 1rem; display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; flex-wrap: wrap; background: var(--bg-elevated); }}
        .aws-toggle-summary::-webkit-details-marker {{ display: none; }}
        .aws-toggle-left {{ display: flex; align-items: center; gap: 0.55rem; flex-wrap: wrap; }}
        .aws-toggle-chevron {{ color: var(--primary); font-size: 0.9rem; font-weight: 800; transition: transform 0.15s ease; display: inline-block; }}
        .aws-toggle[open] .aws-toggle-chevron {{ transform: rotate(90deg); }}
        .aws-toggle-title {{ color: var(--text-primary); font-size: 0.9rem; font-weight: 700; }}
        .aws-toggle-badge {{ background: rgba(56, 189, 248, 0.14); border: 1px solid rgba(56, 189, 248, 0.35); color: var(--primary); font-size: 0.7rem; font-weight: 700; padding: 0.12rem 0.5rem; border-radius: 9999px; text-transform: uppercase; }}
        .aws-toggle-hint {{ color: var(--text-muted); font-size: 0.76rem; font-weight: 600; }}
        .aws-toggle-body {{ padding: 0.85rem 1rem 0.5rem; border-top: 1px solid var(--border-color); }}
        .aws-toggle-table {{ margin-bottom: 0.4rem; }}
        .aws-toggle-table td {{ font-size: 0.84rem; }}
        .aws-toggle-bullets {{ padding-left: 1.25rem; margin-top: 0.35rem; margin-bottom: 0.45rem; color: var(--text-secondary); font-size: 0.88rem; }}
        .aws-toggle-bullets li {{ margin-bottom: 0.45rem; line-height: 1.5; }}
        .visual-diagram-card {{ background: var(--bg-inset); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.9rem 1rem; margin-bottom: 0.85rem; }}
        .visual-diagram-head {{ display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 0.65rem; }}
        .visual-diagram-title {{ font-size: 0.92rem; font-weight: 700; color: var(--text-primary); }}
        .visual-diagram-frame {{ background: #ffffff; border-radius: 8px; padding: 0.4rem; border: 1px solid var(--border-color); }}
        .visual-diagram-frame img {{ width: 100%; height: auto; display: block; border-radius: 6px; }}
        .aws-step-card {{ padding: 0; overflow: hidden; }}
        .aws-step-card[open] {{ border-color: rgba(56, 189, 248, 0.38); }}
        .aws-step-summary {{ list-style: none; cursor: pointer; padding: 1.05rem 1.4rem; display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; flex-wrap: wrap; }}
        .aws-step-summary::-webkit-details-marker {{ display: none; }}
        .aws-step-summary:hover {{ background: var(--bg-elevated); }}
        .aws-step-left {{ display: flex; align-items: center; gap: 0.6rem; min-width: 0; }}
        .aws-step-chevron {{ color: var(--primary); font-size: 0.95rem; font-weight: 800; transition: transform 0.15s ease; display: inline-block; flex-shrink: 0; }}
        .aws-step-card[open] .aws-step-chevron {{ transform: rotate(90deg); }}
        .aws-step-title {{ font-size: 1.05rem; font-weight: 700; color: var(--text-primary); }}
        .aws-step-body {{ padding: 0.95rem 1.4rem 1.25rem; border-top: 1px solid var(--border-color); }}
    </style>
</head>
<body>
    <header>
        <div class="header-container">
            <div>
                <h1><span>{_esc(state['project_name'])}</span></h1>
                <p class="subtitle">{_esc(state.get('project_subtitle', ''))}</p>
                <div class="header-badges">
                    <span class="badge badge-done">Synced with GitHub (index.html)</span>
                    <span class="badge badge-progress">{_esc(state['stage_gate_status']['current_step'])}</span>
                </div>
            </div>
{THEME_PANEL_HTML}        </div>
    </header>

    <section class="kpi-strip">
        <div class="kpi-card">
            <div class="kpi-label">Progress</div>
            <div class="kpi-value">{_esc(state['overall_progress_percent'])}%</div>
            <div class="kpi-sub">{done_stages} of {total_core_stages} core stages done</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Where We Are</div>
            <div class="kpi-value">Stage {_esc(state['current_stage'])}</div>
            <div class="kpi-sub">Next: {_esc(state['next_stage_name'])}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Agreed Rules</div>
            <div class="kpi-value">{confirmed_count}</div>
            <div class="kpi-sub">All business rules confirmed</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Verified Checks</div>
            <div class="kpi-value">{evidence_count}</div>
            <div class="kpi-sub">Real page &amp; test checks passed</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Check-In Questions</div>
            <div class="kpi-value">{open_tqs}</div>
            <div class="kpi-sub">Ready for your review</div>
        </div>
    </section>

    <main class="container">
        <div class="tab-bar">
            <button class="tab-btn active" onclick="switchTab('tab-arch', event)">🏛️ How It Works &amp; Rules</button>
            <button class="tab-btn" onclick="switchTab('tab-why', event)">📊 Why Each Piece Exists</button>
            <button class="tab-btn" onclick="switchTab('tab-roadmap', event)">🗺️ Step-by-Step Roadmap</button>
            <button class="tab-btn" onclick="switchTab('tab-concepts', event)">🧠 Learn Step by Step</button>
            <button class="tab-btn" onclick="switchTab('tab-tq', event)">🎯 Check-In Questions</button>
            <button class="tab-btn" onclick="switchTab('tab-fail', event)">⚠️ What Could Go Wrong</button>
            <button class="tab-btn" onclick="switchTab('tab-discovery', event)">🔍 What We Found &amp; Log</button>
            <button class="tab-btn" onclick="switchTab('tab-aws', event)">☁️ AWS Provisioning Log</button>
        </div>

        <section id="tab-arch" class="tab-pane active">
            <div class="card">
                <h3>The Big Picture (In Plain English)</h3>
                <p class="plain-lead">When you run the robot, it reads your settings, opens the stock website, collects 3 fresh prices per company (Part A), compares the latest prices to your Excel targets to suggest BUY / SELL / HOLD (Part C), and then keeps watching prices every 30 seconds to alert you if any drop below $70 (Part B).</p>
                <div style="margin: 0.75rem 0;">
                    <img src="docs/scenarios_visual_guide.png" alt="Visual Guide to Scenarios A, B and C" style="width: 100%; border-radius: 10px; border: 1px solid var(--border-color);" />
                </div>
                <div class="mermaid-wrap">
                    <div class="mermaid">
flowchart LR
    CFG["1. Read Your Settings"] --> SCR["2. Open Website &amp; Read Live Prices"]
    SCR --> SA["3. Part A: Save 3 Prices per Company"]
    SA --> SC["4. Part C: Compare vs Target (BUY / SELL / HOLD)"]
    SC --> SB["5. Part B: Watch Every 30s for Drops Below $70"]
    SA --> XLS["Save Everything to Excel"]
    SC --> XLS
    SB --> XLS
                    </div>
                </div>
                {_tech_box("CLI entrypoint: python -m stock_market_automation.main --scenario all | Output workbook: data/output/stock_market_results.xlsx", "Technical Flow Reference")}
            </div>
            <div class="card">
                <h3>Rules We Agreed On</h3>
                <table>
                    <thead><tr><th>Topic</th><th>What We Agreed (Simple English + Technical Note)</th><th>Status</th></tr></thead>
                    <tbody>{_render_confirmed_rules(state.get('confirmed_decisions', []))}</tbody>
                </table>
            </div>
            {_render_decisions(state.get('architecture_decisions', []))}
        </section>

        <section id="tab-why" class="tab-pane">
            <table>
                <thead>
                    <tr><th>Piece</th><th>Problem It Solves</th><th>Why We Need It</th><th>What It Does (+ Code Name)</th><th>Status</th></tr>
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
                <h3>What We Observed on the Live Website</h3>
                <p class="plain-lead">{simple_dom_summary}</p>
                <h4>Technical Reference — Page Controls &amp; Dropdown Options</h4>
                <table>
                    <thead><tr><th>Control</th><th>Web Selector</th><th>Notes</th></tr></thead>
                    <tbody>{controls_rows}</tbody>
                </table>
                <table>
                    <thead><tr><th>#</th><th>Shown Text</th><th>HTML Value</th><th>Starting Price</th></tr></thead>
                    <tbody>{options_rows}</tbody>
                </table>
            </div>
            <div class="card">
                <h3>Project &amp; Learning Changelog</h3>
                <table>
                    <thead><tr><th>Date</th><th>Milestone</th><th>What Happened</th></tr></thead>
                    <tbody>{changelog_rows}</tbody>
                </table>
            </div>
        </section>

        <section id="tab-aws" class="tab-pane">
            {_render_visual_diagram(state.get('aws_architecture_diagram'))}
            {_render_aws_provisioning(state.get('aws_provisioning', {}))}
        </section>
    </main>

    <div id="tq-deep-dive-popup" class="modal-backdrop" onclick="if(event.target===this) closeDeepDive()">
        <div class="modal-box">
            <div class="card-head">
                <h3 id="dd-title">Answer &amp; Explanation</h3>
                <button class="btn-outline" onclick="closeDeepDive()">✕ Close</button>
            </div>
            <p id="dd-question" class="question-text"></p>
            <div class="simple-callout">
                <span class="tier-label-simple">Simple English Answer</span>
                <p id="dd-simple"></p>
            </div>
            <div class="tech-box">
                <div class="tech-label">Technical Explanation</div>
                <div id="dd-tech" class="tech-body"></div>
            </div>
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
            drawDiagrams();
        }}
        function openDeepDive(id) {{
            const item = TQ_MAP[id] || {{ question: '', simple_deep_dive: '', technical_deep_dive: '' }};
            document.getElementById('dd-title').textContent = id + ' — Answer & Explanation';
            document.getElementById('dd-question').textContent = item.question;
            document.getElementById('dd-simple').textContent = item.simple_deep_dive;
            document.getElementById('dd-tech').textContent = item.technical_deep_dive;
            document.getElementById('tq-deep-dive-popup').classList.add('open');
        }}
        function closeDeepDive() {{
            document.getElementById('tq-deep-dive-popup').classList.remove('open');
        }}
        function switchAwsMethod(stepNo, methodKey, ev) {{
            document.querySelectorAll('.aws-step-' + stepNo + '-pane').forEach(el => el.classList.remove('active'));
            if (ev && ev.currentTarget && ev.currentTarget.parentElement) {{
                ev.currentTarget.parentElement.querySelectorAll('.method-btn').forEach(b => b.classList.remove('active'));
                ev.currentTarget.classList.add('active');
            }}
            const target = document.getElementById('aws-s' + stepNo + '-' + methodKey);
            if (target) target.classList.add('active');
        }}
        function syncAwsToggleAllLabel() {{
            const btn = document.getElementById('aws-toggle-all-btn');
            if (!btn) return;
            const cards = Array.from(document.querySelectorAll('#tab-aws details.aws-step-card'));
            const allOpen = cards.length > 0 && cards.every(d => d.open);
            btn.textContent = allOpen ? '⊟ Collapse All Steps' : '⊞ Expand All Steps';
        }}
        function toggleAllAwsSteps() {{
            const cards = Array.from(document.querySelectorAll('#tab-aws details.aws-step-card'));
            const allOpen = cards.length > 0 && cards.every(d => d.open);
            const shouldOpen = !allOpen;
            cards.forEach(d => {{ d.open = shouldOpen; }});
            syncAwsToggleAllLabel();
        }}
        document.addEventListener('DOMContentLoaded', syncAwsToggleAllLabel);
{THEME_JS}    </script>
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
