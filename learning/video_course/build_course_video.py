"""Reusable course video builder (Playwright 1080p HTML scenes + Windows SAPI TTS + FFmpeg).

Usage:
    .\.venv\Scripts\python.exe learning\video_course\build_course_video.py --chapter 01

Architecture overview:
- Reads chapter beat definitions from ``learning/video_course/chapters/chXX_*.py``.
- Reads real source code lines dynamically from the repository so displayed snippets
  and line numbers always match the live codebase.
- Synthesizes narration per beat via one batched Windows System.Speech PowerShell run,
  pads a clean breathing pause onto each WAV using Python's stdlib ``wave`` module, and
  builds a single master WAV track (preventing cumulative AAC priming A/V drift).
- Renders crisp 1920x1080 visuals in headless Playwright Chromium (plus optional live
  browser video overlays via FFmpeg) synced frame-accurately to cumulative audio time.
- Outputs the playable ``.mp4`` and matching closed-caption ``.srt`` under
  ``learning/video_course/videos/`` while storing intermediate artifacts in a scratch dir.
"""

from __future__ import annotations

import argparse
import base64
import html
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

COURSE_ROOT = Path(__file__).resolve().parent
REPO_ROOT = COURSE_ROOT.parent.parent
VIDEOS_DIR = COURSE_ROOT / "videos"
FPS = 24
WIDTH = 1920
HEIGHT = 1080


@dataclass(frozen=True)
class Beat:
    """Single narrated visual beat inside a chapter."""

    beat_id: str
    section: str
    level: str  # "LEVEL 1 • SIMPLE ENGLISH" | "LEVEL 2 • ACTUAL CODE" | "LEVEL 3 • SENIOR DESIGN" | "RUNTIME DEMO" | "CHECK-IN"
    title: str
    layout: str  # hero_cards | live_video_frame | diagram_view | vscode_trace | terminal_excel | comparison_or_quiz
    narration: str
    payload: dict[str, Any]
    tts_text: str | None = None
    pause_after: float = 0.40


# ---------------------------------------------------------------------------
# Repository code & asset helpers (verified live at build time)
# ---------------------------------------------------------------------------


def read_repo_lines(rel_path: str, start_line: int, end_line: int) -> list[tuple[int, str]]:
    """Return verified ``(line_number, text)`` pairs directly from a repository file."""
    target = REPO_ROOT / rel_path
    lines = target.read_text(encoding="utf-8").splitlines()
    start = max(1, start_line)
    end = min(len(lines), end_line)
    return [(idx, lines[idx - 1]) for idx in range(start, end + 1)]


def image_to_data_uri(path: Path) -> str:
    """Encode a local PNG/JPG image cleanly as a base64 data URI for deterministic rendering."""
    raw = path.read_bytes()
    ext = path.suffix.lower().lstrip(".") or "png"
    mime = "jpeg" if ext in {"jpg", "jpeg"} else "png"
    return f"data:image/{mime};base64,{base64.b64encode(raw).decode('ascii')}"


# ---------------------------------------------------------------------------
# Syntax highlighting (single-pass tokenizer -> zero double-escaping)
# ---------------------------------------------------------------------------

_PY_TOKEN_RE = re.compile(
    r'(?P<cmt>#[^\n]*)'
    r'|(?P<str>"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|f?"[^"\n]*"|f?\'[^\'\n]*\')'
    r'|(?P<dec>@[A-Za-z_][A-Za-z0-9_\.]*)'
    r'|(?P<kw>\b(?:def|class|return|import|from|as|if|elif|else|for|in|with|try|except|finally|raise|pass|break|continue|and|or|not|is|None|True|False|lambda|while|yield|assert)\b)'
    r'|(?P<cls>\b(?:AppConfig|BrowserSession|StockMarketScraper|ExcelResultStore|LocalNotifier|PriceRecord|ScenarioAResult|ScenarioBResult|ScenarioCResult|RunSummaryRow|Decimal|Path|StockAutomationError|ConfigurationError|NavigationError|SelectorError|PriceParseError|StaleDataError|ExcelIOError|NotificationError|_DryRunSession|_DryRunScraper|Sequence|Any|str|int|bool)\b)'
    r'|(?P<num>\b\d+(?:\.\d+)?\b)'
)

_JSON_TOKEN_RE = re.compile(
    r'(?P<jkey>"[^"\n]+")\s*:'
    r'|(?P<str>"[^"\n]*")'
    r'|(?P<kw>\b(?:true|false|null)\b)'
    r'|(?P<num>-?\b\d+(?:\.\d+)?\b)'
)


def highlight_code_line(line: str, lang: str = "python") -> str:
    """Syntax-highlight a single line of Python, JSON, or plain config cleanly into safe HTML spans."""
    if not line:
        return "&nbsp;"
    if lang == "plain":
        return html.escape(line)
    if lang == "json":
        out: list[str] = []
        pos = 0
        for m in _JSON_TOKEN_RE.finditer(line):
            out.append(html.escape(line[pos : m.start()]))
            if m.group("jkey") is not None:
                out.append(f'<span class="tok-cls">{html.escape(m.group("jkey"))}</span>:')
            else:
                kind = m.lastgroup or "str"
                out.append(f'<span class="tok-{kind}">{html.escape(m.group())}</span>')
            pos = m.end()
        out.append(html.escape(line[pos:]))
        return "".join(out)

    out = []
    pos = 0
    for m in _PY_TOKEN_RE.finditer(line):
        out.append(html.escape(line[pos : m.start()]))
        kind = m.lastgroup or "kw"
        out.append(f'<span class="tok-{kind}">{html.escape(m.group())}</span>')
        pos = m.end()
    out.append(html.escape(line[pos:]))
    return "".join(out)


# ---------------------------------------------------------------------------
# Narration TTS & exact WAV padding / master audio assembly
# ---------------------------------------------------------------------------


def default_tts_normalize(text: str) -> str:
    """Convert programmer punctuation and technical symbols into clear spoken English."""
    s = text
    replacements = [
        ("src/stock_market_automation/", "source slash stock market automation slash "),
        ("src/", "the source folder "),
        ("tests/", "the tests folder "),
        ("config/config.json", "config dot json inside config "),
        ("config/expected_prices.xlsx", "expected prices dot xlsx "),
        ("stock_market_automation.main", "stock market automation dot main"),
        ("stock_market_automation", "stock market automation"),
        ("python -m ", "python dash m "),
        ("run_scenarios", "run scenarios"),
        ("run_scenario_a", "run scenario A"),
        ("run_scenario_b", "run scenario B"),
        ("run_scenario_c", "run scenario C"),
        ("latest_valid_by_company", "latest valid by company"),
        ("latest_records", "latest records"),
        ("evaluate_alert_transition", "evaluate alert transition"),
        ("CROSSING_BELOW", "crossing below"),
        ("RunID", "Run I D"),
        ("res_a", "rez A"),
        ("res_c", "rez C"),
        ("parse_price", "parse price"),
        ("pyproject.toml", "pie project dot toml"),
        (".gitignore", "dot git ignore"),
        ("course_outline.md", "course outline dot m d"),
        ("stock_market_results.xlsx", "stock market results dot x l s x"),
        ("rpachallenge.com", "r p a challenge dot com"),
        ("automation.log", "automation dot log"),
        ("exceptions.py", "exceptions dot pie"),
        ("scenario_a.py", "scenario a dot pie"),
        ("scenario_b.py", "scenario b dot pie"),
        ("scenario_c.py", "scenario c dot pie"),
        ("config_loader.py", "config loader dot pie"),
        ("excel_handler.py", "excel handler dot pie"),
        ("price_parser.py", "price parser dot pie"),
        ("page_inspector.py", "page inspector dot pie"),
        ("notification.py", "notification dot pie"),
        ("StockAutomationError", "Stock Automation Error"),
        ("ExcelResultStore", "Excel Result Store"),
        ("StockMarketScraper", "Stock Market Scraper"),
        ("BrowserSession", "Browser Session"),
        ("ScenarioAResult", "Scenario A Result"),
        ("RunSummary", "Run Summary"),
        ("PriceReadings", "Price Readings"),
        ("ExpectedPrices", "Expected Prices"),
        ("Exenon UI Pharma", "Exenon U I Pharma"),
        ("Exenon UI  Pharma.", "Exenon U I Pharma"),
        ("WEX Academy Inc.", "Wex Academy Incorporated"),
        ("Exxon RPA Corp.", "Exxon R P A Corp"),
        ("--scenario all --headless", "dash dash scenario all, dash dash headless"),
        ("--scenario all --dry-run", "dash dash scenario all, dash dash dry run"),
        ("--check-config", "dash dash check config"),
        ("--dry-run", "dash dash dry run"),
        ("--inspect", "dash dash inspect"),
        ("--headless", "dash dash headless"),
        ("A -> C -> B", "A, then C, then B"),
        ("->", " to "),
        (">=", " greater than or equal to "),
        ("<=", " less than or equal to "),
        ("==", " equals "),
        ("CLI", "C L I"),
        ("OOP", "O O P"),
        ("DOM", "dom"),
        ("AWS", "A W S"),
        ("JSON", "jason"),
        ("CSV", "C S V"),
        ("USD", "U S dollars"),
        ("NaN", "not a number"),
        ("Exenon UI  Pharma.", "Exenon U I Pharma"),
        ("Exenon UI Pharma", "Exenon U I Pharma"),
        ("WEX Academy Inc.", "Wex Academy Incorporated"),
        ("Exxon RPA Corp.", "Exxon R P A Corp"),
        ("__enter__", "dunder enter"),
        ("__exit__", "dunder exit"),
        ("main.py", "main dot pie"),
        (".py", " dot pie"),
        (".json", " dot jason"),
        (".xlsx", " dot excel"),
        (".log", " dot log"),
        (".md", " dot markdown"),
        ("#CurDate", "hash CurDate"),
        ("#cnt", "hash count"),
        ("#result", "hash result"),
        ("select#country", "select hash country"),
        ("$70.00", "70 dollars"),
        ("$70", "70 dollars"),
        ("$69.99", "69 dollars and 99 cents"),
        ("$78.00", "78 dollars"),
        ("$65.25", "65 dollars and 25 cents"),
        ("$45.9", "45 dollars and 90 cents"),
        ("$69.35", "69 dollars and 35 cents"),
        ("Ctrl+C", "Control C"),
        ("F12", "F 12"),
        ("F10", "F 10"),
        ("F11", "F 11"),
    ]
    for src, dst in replacements:
        s = s.replace(src, dst)
    s = s.replace("`", "").replace("—", ", ")
    return s


def synthesize_wav_batch(
    beats: list[Beat],
    wav_dir: Path,
    voice_name: str = "Microsoft Zira Desktop",
    rate: int = 0,
) -> list[Path]:
    """Generate per-beat WAV files in one SAPI PowerShell invocation and pad trailing silence."""
    wav_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, str]] = []
    raw_paths: list[Path] = []

    for idx, beat in enumerate(beats):
        raw_wav = wav_dir / f"raw_{idx:03d}_{beat.beat_id}.wav"
        spoken = beat.tts_text or default_tts_normalize(beat.narration)
        manifest.append({"wav": str(raw_wav), "text": spoken})
        raw_paths.append(raw_wav)

    manifest_path = wav_dir / "tts_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    ps_script = wav_dir / "synthesize_batch.ps1"
    ps_script.write_text(
        "\n".join(
            [
                "param([string]$ManifestPath, [string]$VoiceName, [int]$Rate)",
                "Add-Type -AssemblyName System.Speech",
                "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer",
                "try { $synth.SelectVoice($VoiceName) } catch {}",
                "$synth.Rate = $Rate",
                "$synth.Volume = 100",
                "$items = Get-Content -Raw -Encoding UTF8 -Path $ManifestPath | ConvertFrom-Json",
                "foreach ($item in $items) {",
                "    $synth.SetOutputToWaveFile($item.wav)",
                "    $synth.Speak($item.text)",
                "    $synth.SetOutputToNull()",
                "}",
                "$synth.Dispose()",
            ]
        ),
        encoding="utf-8",
    )

    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps_script),
            "-ManifestPath",
            str(manifest_path),
            "-VoiceName",
            voice_name,
            "-Rate",
            str(rate),
        ],
        check=True,
    )

    padded_paths: list[Path] = []
    for idx, (beat, raw_wav) in enumerate(zip(beats, raw_paths)):
        padded_wav = wav_dir / f"pad_{idx:03d}_{beat.beat_id}.wav"
        with wave.open(str(raw_wav), "rb") as src:
            params = src.getparams()
            frames = src.readframes(src.getnframes())
        silence_frames = int(round(beat.pause_after * params.framerate))
        silence_bytes = b"\x00" * (silence_frames * params.nchannels * params.sampwidth)
        with wave.open(str(padded_wav), "wb") as dst:
            dst.setparams(params)
            dst.writeframes(frames + silence_bytes)
        padded_paths.append(padded_wav)

    return padded_paths


def merge_master_wav(padded_wavs: list[Path], master_wav: Path) -> list[tuple[float, float, int]]:
    """Concatenate padded beat WAVs losslessly into one master WAV and return timing spans."""
    spans: list[tuple[float, float, int]] = []
    cum_samples = 0
    ref_params = None

    with wave.open(str(master_wav), "wb") as dst:
        for idx, wav_path in enumerate(padded_wavs):
            with wave.open(str(wav_path), "rb") as src:
                params = src.getparams()
                if idx == 0:
                    ref_params = params
                    dst.setparams(params)
                else:
                    if (params.nchannels, params.sampwidth, params.framerate) != (
                        ref_params.nchannels,
                        ref_params.sampwidth,
                        ref_params.framerate,
                    ):
                        raise RuntimeError(f"Mismatched WAV format in {wav_path}: {params} != {ref_params}")
                nframes = src.getnframes()
                start_s = cum_samples / params.framerate
                cum_samples += nframes
                end_s = cum_samples / params.framerate
                spans.append((start_s, end_s, nframes))
                dst.writeframes(src.readframes(nframes))
    return spans


def write_srt(beats: list[Beat], spans: list[tuple[float, float, int]], srt_path: Path) -> None:
    """Write standard SubRip ``.srt`` captions synced to the exact master audio timestamps."""

    def fmt_ts(sec: float) -> str:
        ms_total = max(0, int(round(sec * 1000)))
        h = ms_total // 3_600_000
        ms_total %= 3_600_000
        m = ms_total // 60_000
        ms_total %= 60_000
        s = ms_total // 1000
        ms = ms_total % 1000
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    blocks: list[str] = []
    for idx, (beat, (start_s, end_s, _)) in enumerate(zip(beats, spans), start=1):
        # Leave tiny 80ms gap before end so player subtitle switch feels crisp
        show_end = max(start_s + 0.5, end_s - min(0.18, beat.pause_after * 0.5))
        blocks.append(f"{idx}\n{fmt_ts(start_s)} --> {fmt_ts(show_end)}\n{beat.narration}\n")
    srt_path.write_text("\n".join(blocks), encoding="utf-8")


# ---------------------------------------------------------------------------
# HTML 1080p Visual Slide & Studio Overlay Rendering
# ---------------------------------------------------------------------------

BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px;
  height: 1080px;
  overflow: hidden;
  font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
  color: #E6EDF3;
}
body.studio-bg {
  background: radial-gradient(circle at 12% 10%, #162236 0%, #0D1117 55%, #090D13 100%);
}
body.transparent-bg {
  background: transparent;
}
.frame {
  width: 1920px;
  height: 1080px;
  position: relative;
}
.progress-track {
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 4px;
  background: rgba(255,255,255,0.08);
  z-index: 40;
}
.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #38BDF8, #22D3EE, #34D399);
}
.header {
  height: 68px;
  padding: 12px 36px 0 36px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid rgba(148, 163, 184, 0.16);
  background: rgba(13, 17, 23, 0.92);
}
.hdr-left { display: flex; align-items: center; gap: 14px; }
.ch-badge {
  background: linear-gradient(135deg, #0EA5E9, #2563EB);
  color: #FFFFFF;
  font-weight: 700;
  font-size: 15px;
  letter-spacing: 0.08em;
  padding: 6px 14px;
  border-radius: 6px;
  text-transform: uppercase;
}
.sec-title {
  font-size: 20px;
  font-weight: 600;
  color: #CBD5E1;
}
.hdr-right { display: flex; align-items: center; gap: 14px; }
.lvl-badge {
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid currentColor;
}
.lvl-1 { color: #34D399; background: rgba(16, 185, 129, 0.14); }
.lvl-2 { color: #38BDF8; background: rgba(56, 189, 248, 0.14); }
.lvl-3 { color: #FBBF24; background: rgba(251, 191, 36, 0.14); }
.lvl-demo { color: #C084FC; background: rgba(192, 132, 252, 0.15); }
.lvl-quiz { color: #FB7185; background: rgba(251, 113, 133, 0.14); }
.beat-num {
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 15px;
  color: #94A3B8;
}
.stage {
  height: 878px;
  padding: 20px 36px 12px 36px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.slide-h1 {
  font-size: 32px;
  font-weight: 700;
  color: #F8FAFC;
  line-height: 1.2;
}
.slide-sub {
  font-size: 19px;
  color: #94A3B8;
  margin-top: 2px;
}
.subtitle-wrap {
  position: absolute;
  left: 0; right: 0;
  bottom: 18px;
  display: flex;
  justify-content: center;
  padding: 0 90px;
  z-index: 50;
}
.subtitle-box {
  background: rgba(8, 12, 20, 0.94);
  border: 1px solid rgba(56, 189, 248, 0.35);
  border-top: 3px solid #38BDF8;
  border-radius: 12px;
  padding: 13px 28px;
  max-width: 1620px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
  text-align: center;
}
.subtitle-text {
  font-size: 26px;
  font-weight: 600;
  color: #F8FAFC;
  line-height: 1.35;
}

/* Shared cards & tokens */
.card {
  background: rgba(22, 27, 34, 0.92);
  border: 1px solid rgba(148, 163, 184, 0.18);
  border-radius: 14px;
  padding: 22px 26px;
}
.card-accent-blue { border-left: 5px solid #38BDF8; }
.card-accent-green { border-left: 5px solid #34D399; }
.card-accent-amber { border-left: 5px solid #FBBF24; }
.card-accent-purple { border-left: 5px solid #A78BFA; }
.card-accent-rose { border-left: 5px solid #FB7185; }
.card-title {
  font-size: 22px;
  font-weight: 700;
  color: #F1F5F9;
  margin-bottom: 10px;
}
.card-body {
  font-size: 19px;
  line-height: 1.48;
  color: #CBD5E1;
}
.tag {
  display: inline-block;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 6px;
  background: rgba(56, 189, 248, 0.16);
  color: #7DD3FC;
  border: 1px solid rgba(56, 189, 248, 0.32);
}

/* Hero Cards Layout */
.hero-grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; align-items: stretch; }
.hero-grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 22px; align-items: stretch; }
.hero-wrap {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 22px;
  flex: 1;
}
.analogy-banner {
  background: linear-gradient(135deg, rgba(14, 165, 233, 0.14), rgba(16, 185, 129, 0.10));
  border: 1px solid rgba(56, 189, 248, 0.30);
  border-radius: 14px;
  padding: 18px 26px;
  font-size: 20px;
  color: #E2E8F0;
}

/* VS Code Layout */
.vscode-shell {
  display: grid;
  grid-template-columns: 270px 935px 1fr;
  gap: 16px;
  flex: 1;
  min-height: 0;
}
.ide-sidebar {
  background: #11161F;
  border: 1px solid rgba(148, 163, 184, 0.2);
  border-radius: 12px;
  padding: 14px 12px;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14.5px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.ide-sec-hdr {
  font-family: 'Segoe UI', sans-serif;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.1em;
  color: #64748B;
  text-transform: uppercase;
  margin-bottom: 6px;
}
.tree-item {
  padding: 5px 8px;
  border-radius: 6px;
  color: #94A3B8;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tree-folder { color: #7DD3FC; font-weight: 600; }
.tree-indent { padding-left: 22px; }
.tree-active {
  background: rgba(56, 189, 248, 0.22);
  color: #FFFFFF;
  font-weight: 700;
  border-left: 3px solid #38BDF8;
}
.ide-editor {
  background: #0D1117;
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.editor-tabs {
  background: #161B22;
  border-bottom: 1px solid rgba(148, 163, 184, 0.18);
  padding: 9px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
}
.tab-active {
  color: #F8FAFC;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
}
.tab-dot { width: 9px; height: 9px; border-radius: 50%; background: #38BDF8; display: inline-block; }
.tab-crumb { color: #64748B; font-size: 13px; }
.code-body {
  padding: 10px 0;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 16.5px;
  line-height: 1.48;
  flex: 1;
  overflow: hidden;
}
.code-row {
  display: flex;
  align-items: flex-start;
  padding: 1px 14px 1px 8px;
}
.code-row-dim { opacity: 0.45; }
.code-row-hi {
  background: rgba(56, 189, 248, 0.14);
  border-left: 4px solid #38BDF8;
  padding-left: 4px;
}
.code-row-warn {
  background: rgba(251, 191, 36, 0.14);
  border-left: 4px solid #FBBF24;
  padding-left: 4px;
}
.gutter {
  width: 68px;
  flex-shrink: 0;
  color: #475569;
  text-align: right;
  padding-right: 14px;
  user-select: none;
  display: flex;
  justify-content: flex-end;
  gap: 6px;
}
.bp-dot { color: #EF4444; font-weight: 900; }
.exec-ptr { color: #FBBF24; font-weight: 900; }
.code-src {
  white-space: pre-wrap;
  word-break: break-word;
  color: #E6EDF3;
  flex: 1;
}
.tok-kw { color: #FF7B72; font-weight: 600; }
.tok-cls { color: #79C0FF; font-weight: 600; }
.tok-str { color: #A5D6FF; }
.tok-cmt { color: #8B949E; font-style: italic; }
.tok-dec { color: #D2A8FF; }
.tok-num { color: #F2CC60; }

.ide-right {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}
.flow-box {
  background: #11161F;
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: 12px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.flow-title {
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #38BDF8;
  text-transform: uppercase;
}
.stack-chain {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
}
.stack-pill {
  padding: 5px 10px;
  border-radius: 6px;
  background: rgba(148, 163, 184, 0.14);
  color: #CBD5E1;
}
.stack-pill-active {
  background: rgba(16, 185, 129, 0.22);
  border: 1px solid #34D399;
  color: #6EE7B7;
  font-weight: 700;
}
.obj-step {
  border-radius: 9px;
  padding: 9px 12px;
  border: 1px solid rgba(148, 163, 184, 0.18);
  background: rgba(22, 27, 34, 0.85);
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.obj-step-hi {
  border-color: #38BDF8;
  background: rgba(14, 165, 233, 0.16);
}
.obj-kind {
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 12.5px;
  font-weight: 800;
  letter-spacing: 0.05em;
}
.kind-create { color: #34D399; }
.kind-pass { color: #38BDF8; }
.kind-call { color: #C084FC; }
.kind-return { color: #FBBF24; }
.kind-state { color: #FB7185; }
.obj-expr {
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
  color: #F1F5F9;
}
.obj-note {
  font-size: 15px;
  color: #CBD5E1;
  line-height: 1.35;
}

/* Diagram Layout */
.diag-shell {
  display: grid;
  grid-template-columns: 1220px 1fr;
  gap: 20px;
  flex: 1;
  align-items: center;
  min-height: 0;
}
.diag-canvas {
  width: 1220px;
  height: 686px;
  background: #0D1117;
  border-radius: 14px;
  border: 2px solid rgba(56, 189, 248, 0.35);
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}
.diag-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.diag-box {
  position: absolute;
  border: 4px solid #EF4444;
  background: rgba(239, 68, 68, 0.09);
  border-radius: 10px;
  box-shadow: 0 0 0 9999px rgba(9, 13, 22, 0.36);
}
.diag-box-label {
  position: absolute;
  top: -30px;
  left: 0;
  background: #EF4444;
  color: #FFFFFF;
  font-weight: 800;
  font-size: 14px;
  padding: 3px 10px;
  border-radius: 6px;
}

/* Terminal + Excel Layout */
.term-excel-shell {
  display: grid;
  grid-template-columns: 840px 1fr;
  gap: 18px;
  flex: 1;
  min-height: 0;
}
.term-win, .excel-win {
  background: #0D1117;
  border: 1px solid rgba(148, 163, 184, 0.25);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.win-bar {
  background: #161B22;
  padding: 9px 16px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.18);
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
  color: #CBD5E1;
  display: flex;
  justify-content: space-between;
}
.term-lines {
  padding: 14px 16px;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
  line-height: 1.5;
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow: hidden;
}
.term-line { white-space: pre-wrap; word-break: break-word; color: #94A3B8; }
.term-hi {
  background: rgba(56, 189, 248, 0.16);
  color: #F8FAFC;
  border-left: 3px solid #38BDF8;
  padding: 2px 8px;
  border-radius: 4px;
}
.term-warn {
  background: rgba(251, 191, 36, 0.16);
  color: #FDE68A;
  border-left: 3px solid #FBBF24;
  padding: 2px 8px;
  border-radius: 4px;
}
.excel-tabs {
  display: flex;
  gap: 8px;
  padding: 10px 14px;
  background: #11161F;
  border-bottom: 1px solid rgba(148, 163, 184, 0.16);
}
.xtab {
  font-size: 14px;
  font-weight: 600;
  padding: 6px 13px;
  border-radius: 7px;
  background: rgba(148, 163, 184, 0.12);
  color: #94A3B8;
}
.xtab-active {
  background: #10B981;
  color: #06281E;
  font-weight: 800;
}
.xtable {
  width: 100%;
  border-collapse: collapse;
  font-size: 14.5px;
}
.xtable th {
  background: #1E293B;
  color: #7DD3FC;
  text-align: left;
  padding: 10px 10px;
  border-bottom: 2px solid #334155;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 13.5px;
}
.xtable td {
  padding: 10px 10px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
  color: #E2E8F0;
}
.badge-buy { background: rgba(16, 185, 129, 0.2); color: #34D399; padding: 2px 8px; border-radius: 5px; font-weight: 700; }
.badge-sell { background: rgba(239, 68, 68, 0.2); color: #FCA5A5; padding: 2px 8px; border-radius: 5px; font-weight: 700; }
.badge-hold { background: rgba(251, 191, 36, 0.2); color: #FDE68A; padding: 2px 8px; border-radius: 5px; font-weight: 700; }
.badge-alert { background: rgba(244, 63, 94, 0.25); color: #FDA4AF; padding: 2px 8px; border-radius: 5px; font-weight: 700; }

/* Live Video Overlay Frame */
.live-shell {
  display: grid;
  grid-template-columns: 1120px 1fr;
  gap: 22px;
  flex: 1;
}
.browser-cutout-frame {
  border: 2px solid rgba(56, 189, 248, 0.55);
  border-radius: 14px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  height: 676px;
}
.browser-chrome-bar {
  height: 52px;
  background: #161B22;
  padding: 0 18px;
  display: flex;
  align-items: center;
  gap: 14px;
  border-bottom: 1px solid rgba(148, 163, 184, 0.2);
}
.dots { display: flex; gap: 8px; }
.dot { width: 12px; height: 12px; border-radius: 50%; }
.url-pill {
  flex: 1;
  background: #0D1117;
  border: 1px solid rgba(148, 163, 184, 0.25);
  border-radius: 7px;
  padding: 5px 14px;
  font-family: 'Cascadia Code', 'Consolas', monospace;
  font-size: 14px;
  color: #7DD3FC;
}
.video-hole {
  flex: 1;
  background: transparent;
}

/* Tables & Quiz */
.comp-table {
  width: 100%;
  border-collapse: collapse;
  background: rgba(22, 27, 34, 0.92);
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid rgba(148, 163, 184, 0.2);
}
.comp-table th {
  background: #1E293B;
  color: #38BDF8;
  font-size: 17px;
  padding: 14px 16px;
  text-align: left;
  border-bottom: 2px solid #334155;
}
.comp-table td {
  padding: 14px 16px;
  font-size: 17px;
  line-height: 1.4;
  border-bottom: 1px solid rgba(148, 163, 184, 0.14);
  color: #E2E8F0;
}
.quiz-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 18px;
  flex: 1;
}
.quiz-card {
  background: rgba(22, 27, 34, 0.94);
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-top: 4px solid #38BDF8;
  border-radius: 14px;
  padding: 22px 26px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.quiz-q { font-size: 21px; font-weight: 600; color: #F8FAFC; line-height: 1.4; }
"""


def _level_badge_class(level: str) -> str:
    upper = level.upper()
    if "LEVEL 1" in upper:
        return "lvl-1"
    if "LEVEL 2" in upper:
        return "lvl-2"
    if "LEVEL 3" in upper:
        return "lvl-3"
    if "RUNTIME" in upper or "DEMO" in upper:
        return "lvl-demo"
    return "lvl-quiz"


def _render_hero_cards(payload: dict[str, Any]) -> str:
    parts: list[str] = []
    if payload.get("analogy"):
        parts.append(f'<div class="analogy-banner">{html.escape(payload["analogy"])}</div>')
    cards = payload.get("cards", [])
    grid_cls = "hero-grid-2" if len(cards) in {2, 4} else "hero-grid-3"
    card_html: list[str] = []
    for card in cards:
        accent = card.get("accent", "blue")
        tag = f'<div style="margin-bottom:10px;"><span class="tag">{html.escape(card["tag"])}</span></div>' if card.get("tag") else ""
        bullets = ""
        if card.get("bullets"):
            items = "".join(f"<li style='margin-top:8px;'>{html.escape(b)}</li>" for b in card["bullets"])
            bullets = f"<ul style='padding-left:22px; color:#CBD5E1; font-size:18px; line-height:1.45;'>{items}</ul>"
        card_html.append(
            f'<div class="card card-accent-{accent}">'
            f"{tag}"
            f'<div class="card-title">{html.escape(card["title"])}</div>'
            f'<div class="card-body">{html.escape(card.get("body", ""))}</div>'
            f"{bullets}"
            f"</div>"
        )
    parts.append(f'<div class="{grid_cls}">{"".join(card_html)}</div>')
    if payload.get("footer_note"):
        parts.append(
            f'<div class="card" style="padding:14px 22px; border-color:rgba(251,191,36,0.38);">'
            f'<span style="color:#FBBF24; font-weight:700;">NOTE: </span>'
            f'<span style="color:#E2E8F0; font-size:18px;">{html.escape(payload["footer_note"])}</span>'
            f"</div>"
        )
    return f'<div class="hero-wrap">{"".join(parts)}</div>'


def _render_vscode_trace(payload: dict[str, Any]) -> str:
    # 1. File Explorer Sidebar
    active_item = payload.get("active_tree_item", "")
    tree_entries = payload.get(
        "tree",
        [
            ("config/", True, False),
            ("config.json", False, True),
            ("expected_prices.xlsx", False, True),
            ("data/", True, False),
            ("input/", True, True),
            ("output/", True, True),
            ("docs/", True, False),
            ("learning/video_course/", True, False),
            ("logs/", True, False),
            ("screenshots/", True, False),
            ("src/stock_market_automation/", True, False),
            ("main.py", False, True),
            ("config_loader.py", False, True),
            ("browser.py", False, True),
            ("scraper.py", False, True),
            ("scenario_a.py", False, True),
            ("scenario_b.py", False, True),
            ("scenario_c.py", False, True),
            ("excel_handler.py", False, True),
            ("exceptions.py", False, True),
            ("tests/", True, False),
        ],
    )
    tree_html: list[str] = ['<div class="ide-sec-hdr">EXPLORER — STOCK MARKET</div>']
    for label, is_folder, indent in tree_entries:
        classes = ["tree-item"]
        if is_folder:
            classes.append("tree-folder")
        if indent:
            classes.append("tree-indent")
        if label == active_item:
            classes.append("tree-active")
        prefix = "▾ " if is_folder else "  "
        tree_html.append(f'<div class="{" ".join(classes)}">{html.escape(prefix + label)}</div>')

    # 2. Syntax-Highlighted Live Code Panel
    file_rel = payload["file"]
    start_line = int(payload["start_line"])
    end_line = int(payload["end_line"])
    lang = payload.get("lang", "python")
    hi_lines = set(payload.get("highlight_lines", []))
    warn_lines = set(payload.get("warn_lines", []))
    bp_line = payload.get("breakpoint_line")
    exec_line = payload.get("exec_line")

    code_rows_html: list[str] = []
    for ln, raw in read_repo_lines(file_rel, start_line, end_line):
        row_cls = ["code-row"]
        if hi_lines or warn_lines:
            if ln in warn_lines:
                row_cls.append("code-row-warn")
            elif ln in hi_lines:
                row_cls.append("code-row-hi")
            else:
                row_cls.append("code-row-dim")
        bp_html = '<span class="bp-dot">●</span>' if ln == bp_line else ""
        ptr_html = '<span class="exec-ptr">▶</span>' if ln == exec_line else ""
        formatted = highlight_code_line(raw, lang=lang)
        code_rows_html.append(
            f'<div class="{" ".join(row_cls)}">'
            f'<div class="gutter">{bp_html}{ptr_html}<span>{ln}</span></div>'
            f'<div class="code-src">{formatted}</div>'
            f"</div>"
        )

    breadcrumb = payload.get("breadcrumb", file_rel.replace("/", " > "))
    editor_html = (
        f'<div class="ide-editor">'
        f'<div class="editor-tabs">'
        f'<div class="tab-active"><span class="tab-dot"></span>{html.escape(Path(file_rel).name)}</div>'
        f'<div class="tab-crumb">{html.escape(breadcrumb)}</div>'
        f"</div>"
        f'<div class="code-body">{"".join(code_rows_html)}</div>'
        f"</div>"
    )

    # 3. Right Execution / Call Stack & Object Flow Inspector
    right_cards: list[str] = []
    if payload.get("call_stack"):
        pills: list[str] = []
        stack = payload["call_stack"]
        for i, fn_name in enumerate(stack):
            cls = "stack-pill stack-pill-active" if i == len(stack) - 1 else "stack-pill"
            pills.append(f'<span class="{cls}">{html.escape(fn_name)}</span>')
            if i < len(stack) - 1:
                pills.append('<span style="color:#38BDF8; font-weight:700;">➔</span>')
        right_cards.append(
            f'<div class="flow-box"><div class="flow-title">Call Stack & Control Flow</div>'
            f'<div class="stack-chain">{"".join(pills)}</div></div>'
        )

    if payload.get("object_steps"):
        steps_html: list[str] = []
        for st in payload["object_steps"]:
            kind = st.get("kind", "call").lower()
            hi = " obj-step-hi" if st.get("active", False) else ""
            steps_html.append(
                f'<div class="obj-step{hi}">'
                f'<div class="obj-kind kind-{kind}">{html.escape(st.get("label", kind.upper()))}</div>'
                f'<div class="obj-expr">{html.escape(st["expr"])}</div>'
                f'<div class="obj-note">{html.escape(st["note"])}</div>'
                f"</div>"
            )
        right_cards.append(
            f'<div class="flow-box" style="flex:1;"><div class="flow-title">Objects, Arguments & Return Flow</div>'
            f'{"".join(steps_html)}</div>'
        )

    if payload.get("takeaway"):
        right_cards.append(
            f'<div class="card card-accent-green" style="padding:14px 18px;">'
            f'<div style="font-size:14px; font-weight:700; color:#34D399; text-transform:uppercase; margin-bottom:4px;">Why This Matters</div>'
            f'<div style="font-size:16.5px; color:#E2E8F0; line-height:1.4;">{html.escape(payload["takeaway"])}</div>'
            f"</div>"
        )

    return (
        f'<div class="vscode-shell">'
        f'<div class="ide-sidebar">{"".join(tree_html)}</div>'
        f"{editor_html}"
        f'<div class="ide-right">{"".join(right_cards)}</div>'
        f"</div>"
    )


def _render_diagram_view(payload: dict[str, Any]) -> str:
    img_path = REPO_ROOT / payload["image_path"]
    uri = image_to_data_uri(img_path)
    box_html = ""
    if payload.get("focus_box"):
        x, y, w, h, label = payload["focus_box"]
        box_html = (
            f'<div class="diag-box" style="left:{x}%; top:{y}%; width:{w}%; height:{h}%;">'
            f'<div class="diag-box-label">{html.escape(label)}</div>'
            f"</div>"
        )
    cards_html: list[str] = []
    for c in payload.get("side_cards", []):
        accent = c.get("accent", "blue")
        items = "".join(f"<li style='margin-top:6px;'>{html.escape(b)}</li>" for b in c.get("bullets", []))
        ul = f"<ul style='padding-left:20px; margin-top:6px; color:#CBD5E1; font-size:17.5px; line-height:1.42;'>{items}</ul>" if items else ""
        body = f"<div style='font-size:18px; color:#CBD5E1; line-height:1.45;'>{html.escape(c.get('body', ''))}</div>" if c.get("body") else ""
        cards_html.append(
            f'<div class="card card-accent-{accent}" style="padding:18px 20px;">'
            f'<div class="card-title" style="font-size:20px; margin-bottom:6px;">{html.escape(c["title"])}</div>'
            f"{body}{ul}</div>"
        )
    return (
        f'<div class="diag-shell">'
        f'<div class="diag-canvas"><img class="diag-img" src="{uri}" />{box_html}</div>'
        f'<div style="display:flex; flex-direction:column; gap:14px;">{"".join(cards_html)}</div>'
        f"</div>"
    )


def _render_terminal_excel(payload: dict[str, Any]) -> str:
    # Left terminal pane
    term_cmd = payload.get("terminal_cmd", "")
    term_lines = payload.get("terminal_lines", [])
    hi_idx = set(payload.get("terminal_hi", []))
    warn_idx = set(payload.get("terminal_warn", []))

    rendered_lines: list[str] = []
    if term_cmd:
        rendered_lines.append(
            f'<div class="term-line" style="color:#34D399; font-weight:700; margin-bottom:6px;">PS D:\\Stock Market Project&gt; {html.escape(term_cmd)}</div>'
        )
    for i, line in enumerate(term_lines):
        cls = "term-line"
        if i in warn_idx:
            cls += " term-warn"
        elif i in hi_idx:
            cls += " term-hi"
        rendered_lines.append(f'<div class="{cls}">{html.escape(line)}</div>')

    term_html = (
        f'<div class="term-win">'
        f'<div class="win-bar"><span>Windows PowerShell — Runtime Demo</span><span>{html.escape(payload.get("term_badge", "OFFLINE / LIVE"))}</span></div>'
        f'<div class="term-lines">{"".join(rendered_lines)}</div>'
        f"</div>"
    )

    # Right Excel pane
    sheets = payload.get("sheets", ["PriceReadings", "Alerts", "Decisions", "RunSummary"])
    active_sheet = payload.get("active_sheet", sheets[0])
    tabs_html = "".join(
        f'<div class="{"xtab xtab-active" if s == active_sheet else "xtab"}">{html.escape(s)}</div>'
        for s in sheets
    )
    headers = payload.get("table_headers", [])
    rows = payload.get("table_rows", [])
    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    tr_html_list: list[str] = []
    for row in rows:
        tds: list[str] = []
        for cell in row:
            c_str = str(cell)
            if c_str == "BUY":
                tds.append(f'<td><span class="badge-buy">{c_str}</span></td>')
            elif c_str == "SELL":
                tds.append(f'<td><span class="badge-sell">{c_str}</span></td>')
            elif c_str == "HOLD":
                tds.append(f'<td><span class="badge-hold">{c_str}</span></td>')
            elif c_str == "CROSSING_BELOW":
                tds.append(f'<td><span class="badge-alert">{c_str}</span></td>')
            elif c_str in {"OK", "SUCCESS"}:
                tds.append(f'<td><span class="badge-buy">{c_str}</span></td>')
            else:
                tds.append(f"<td>{html.escape(c_str)}</td>")
        tr_html_list.append(f"<tr>{''.join(tds)}</tr>")

    note_html = ""
    if payload.get("excel_note"):
        note_html = (
            f'<div style="padding:14px 18px; margin:14px; background:rgba(56,189,248,0.10); '
            f'border-left:4px solid #38BDF8; border-radius:8px; font-size:17px; color:#E2E8F0; line-height:1.45;">'
            f'{html.escape(payload["excel_note"])}</div>'
        )

    excel_html = (
        f'<div class="excel-win">'
        f'<div class="win-bar"><span>{html.escape(payload.get("workbook_name", "data/output/stock_market_results.xlsx"))}</span><span>Excel Persistence</span></div>'
        f'<div class="excel-tabs">{tabs_html}</div>'
        f'<div style="padding:14px; overflow:hidden; flex:1;">'
        f'<table class="xtable"><thead><tr>{th_html}</tr></thead><tbody>{"".join(tr_html_list)}</tbody></table>'
        f"{note_html}"
        f"</div></div>"
    )
    return f'<div class="term-excel-shell">{term_html}{excel_html}</div>'


def _render_live_video_overlay(payload: dict[str, Any]) -> str:
    cards_html: list[str] = []
    for c in payload.get("callouts", []):
        accent = c.get("accent", "blue")
        cards_html.append(
            f'<div class="card card-accent-{accent}" style="padding:16px 20px;">'
            f'<div class="card-title" style="font-size:19px; margin-bottom:6px;">{html.escape(c["title"])}</div>'
            f'<div style="font-size:17.5px; color:#CBD5E1; line-height:1.42;">{html.escape(c["body"])}</div>'
            f"</div>"
        )
    return (
        f'<div class="live-shell">'
        f'<div class="browser-cutout-frame">'
        f'<div class="browser-chrome-bar">'
        f'<div class="dots"><div class="dot" style="background:#EF4444;"></div>'
        f'<div class="dot" style="background:#FBBF24;"></div>'
        f'<div class="dot" style="background:#10B981;"></div></div>'
        f'<div class="url-pill">https://rpachallenge.com/assets/rpaStockMarket/index.html (LIVE RECORDING)</div>'
        f"</div>"
        f'<div class="video-hole"></div>'
        f"</div>"
        f'<div style="display:flex; flex-direction:column; gap:14px;">{"".join(cards_html)}</div>'
        f"</div>"
    )


def _render_comparison_or_quiz(payload: dict[str, Any]) -> str:
    if payload.get("questions"):
        q_html: list[str] = []
        for idx, q in enumerate(payload["questions"], start=1):
            q_html.append(
                f'<div class="quiz-card">'
                f'<div><span class="tag">QUESTION {idx} • {html.escape(q["kind"])}</span></div>'
                f'<div class="quiz-q">{html.escape(q["prompt"])}</div>'
                f'<div style="font-size:16.5px; color:#94A3B8; margin-top:auto;">{html.escape(q["hint"])}</div>'
                f"</div>"
            )
        banner = ""
        if payload.get("banner"):
            banner = (
                f'<div class="analogy-banner" style="padding:14px 22px; font-size:18.5px;">'
                f'{html.escape(payload["banner"])}</div>'
            )
        return f'{banner}<div class="quiz-grid">{"".join(q_html)}</div>'

    cols = payload["columns"]
    rows = payload["rows"]
    th = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    trs = []
    for r in rows:
        tds = "".join(f"<td>{html.escape(str(cell))}</td>" for cell in r)
        trs.append(f"<tr>{tds}</tr>")
    extra = ""
    if payload.get("note"):
        extra = (
            f'<div class="card card-accent-amber" style="padding:16px 22px;">'
            f'<div style="font-size:18.5px; color:#FDE68A; font-weight:700;">{html.escape(payload["note"])}</div>'
            f"</div>"
        )
    return f'<table class="comp-table"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>{extra}'


def render_beat_html(
    beat: Beat,
    idx: int,
    total: int,
    chapter_label: str,
    transparent: bool = False,
) -> str:
    """Build complete 1920x1080 HTML markup for a single teaching beat."""
    pct = round(((idx + 1) / total) * 100.0, 2)
    lvl_cls = _level_badge_class(beat.level)
    subtitle_display = html.escape(beat.narration)

    if beat.layout == "hero_cards":
        main_body = _render_hero_cards(beat.payload)
    elif beat.layout == "vscode_trace":
        main_body = _render_vscode_trace(beat.payload)
    elif beat.layout == "diagram_view":
        main_body = _render_diagram_view(beat.payload)
    elif beat.layout == "terminal_excel":
        main_body = _render_terminal_excel(beat.payload)
    elif beat.layout == "live_video_frame":
        main_body = _render_live_video_overlay(beat.payload)
    elif beat.layout == "comparison_or_quiz":
        main_body = _render_comparison_or_quiz(beat.payload)
    else:
        raise ValueError(f"Unsupported beat layout: {beat.layout}")

    body_cls = "transparent-bg" if transparent else "studio-bg"
    # Transparent live video overlays still keep solid studio background everywhere EXCEPT inside .video-hole
    if transparent:
        stage_wrapper_style = (
            "background: radial-gradient(circle at 12% 10%, #162236 0%, #0D1117 55%, #090D13 100%);"
        )
        # Keep frame transparent overall and paint only top/right/bottom via explicit opaque panels?
        # Even simpler and cleaner: build opaque frame PNGs and composite live video ON TOP inside FFmpeg!
        # That keeps background 100% opaque studio dark everywhere with crisp video pasted into the exact slot!
        body_cls = "studio-bg"
        stage_wrapper_style = ""
    else:
        stage_wrapper_style = ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8" /><style>{BASE_CSS}</style></head>
<body class="{body_cls}">
  <div class="frame" style="{stage_wrapper_style}">
    <div class="progress-track"><div class="progress-fill" style="width:{pct}%;"></div></div>
    <div class="header">
      <div class="hdr-left">
        <span class="ch-badge">{html.escape(chapter_label)}</span>
        <span class="sec-title">{html.escape(beat.section)}</span>
      </div>
      <div class="hdr-right">
        <span class="lvl-badge {lvl_cls}">{html.escape(beat.level)}</span>
        <span class="beat-num">Step {idx + 1:02d} / {total:02d}</span>
      </div>
    </div>
    <div class="stage">
      <div>
        <div class="slide-h1">{html.escape(beat.title)}</div>
        {f'<div class="slide-sub">{html.escape(beat.payload["subtitle"])}</div>' if beat.payload.get("subtitle") else ''}
      </div>
      {main_body}
    </div>
    <div class="subtitle-wrap">
      <div class="subtitle-box">
        <div class="subtitle-text">{subtitle_display}</div>
      </div>
    </div>
  </div>
</body>
</html>"""


# ---------------------------------------------------------------------------
# End-to-End Video Assembly Engine
# ---------------------------------------------------------------------------


def build_chapter_video(
    *,
    chapter_module_name: str,
    scratch_dir: Path,
    voice: str = "Microsoft Zira Desktop",
    rate: int = 0,
) -> tuple[Path, Path]:
    """Render narration audio, 1080p visual segments, subtitles, and final H.264/AAC MP4."""
    chapter_mod = importlib.import_module(chapter_module_name)
    meta: dict[str, Any] = chapter_mod.CHAPTER_META
    beats: list[Beat] = chapter_mod.build_beats()

    output_mp4 = VIDEOS_DIR / meta["output_filename"]
    output_srt = output_mp4.with_suffix(".srt")
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)

    work_dir = scratch_dir / meta["slug"]
    wav_dir = work_dir / "wav"
    frames_dir = work_dir / "frames"
    segs_dir = work_dir / "segments"
    work_dir.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    segs_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Synthesizing {len(beats)} narration beats via Windows SAPI ({voice})...")
    padded_wavs = synthesize_wav_batch(beats, wav_dir=wav_dir, voice_name=voice, rate=rate)

    master_wav = work_dir / "master_audio.wav"
    spans = merge_master_wav(padded_wavs, master_wav)
    total_audio_s = spans[-1][1]
    print(f"      Master audio ready: {total_audio_s:.2f}s ({total_audio_s / 60:.2f} min)")

    write_srt(beats, spans, output_srt)
    print(f"      Subtitles written: {output_srt}")

    print("[2/4] Rendering 1920x1080 slides in Playwright Chromium...")
    slide_pngs: list[Path] = []
    hole_boxes: dict[int, tuple[int, int, int, int]] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
        for idx, beat in enumerate(beats):
            html_doc = render_beat_html(
                beat=beat,
                idx=idx,
                total=len(beats),
                chapter_label=meta["chapter_label"],
                transparent=(beat.layout == "live_video_frame"),
            )
            html_file = frames_dir / f"beat_{idx:03d}_{beat.beat_id}.html"
            png_file = frames_dir / f"beat_{idx:03d}_{beat.beat_id}.png"
            html_file.write_text(html_doc, encoding="utf-8")
            page.set_content(html_doc, wait_until="load")
            if beat.layout == "live_video_frame":
                box = page.locator(".video-hole").bounding_box()
                if box:
                    hole_boxes[idx] = (
                        int(round(box["x"])),
                        int(round(box["y"])),
                        int(round(box["width"])),
                        int(round(box["height"])),
                    )
            page.screenshot(path=str(png_file))
            slide_pngs.append(png_file)
        browser.close()

    print("[3/4] Encoding frame-locked silent video segments via FFmpeg...")
    cum_frames = 0
    segment_videos: list[Path] = []
    for idx, (beat, png_path, (_, end_s, _)) in enumerate(zip(beats, slide_pngs, spans)):
        target_end_frames = max(cum_frames + 1, int(round(end_s * FPS)))
        beat_frames = target_end_frames - cum_frames
        cum_frames = target_end_frames

        seg_mp4 = segs_dir / f"seg_{idx:03d}_{beat.beat_id}.mp4"
        if beat.layout == "live_video_frame":
            clip_path = Path(beat.payload["video_path"])
            clip_start = float(beat.payload.get("video_start_sec", 0.9))
            hx, hy, hw, hh = hole_boxes.get(idx, (38, 223, 1116, 620))
            # Make dimensions even for yuv420p encoding
            hw = hw - (hw % 2)
            hh = hh - (hh % 2)
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(png_path),
                "-ss",
                f"{clip_start:.2f}",
                "-i",
                str(clip_path),
                "-filter_complex",
                (
                    f"[1:v]tpad=stop_mode=clone:stop_duration=30,"
                    f"scale={hw}:{hh}:force_original_aspect_ratio=decrease,"
                    f"pad={hw}:{hh}:(ow-iw)/2:(oh-ih)/2:color=#0D1117[vid];"
                    f"[0:v][vid]overlay=x={hx}:y={hy}:shortest=0,fps=24,format=yuv420p"
                ),
                "-frames:v",
                str(beat_frames),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "19",
                str(seg_mp4),
            ]
        else:
            cmd = [
                "ffmpeg",
                "-y",
                "-loop",
                "1",
                "-framerate",
                str(FPS),
                "-i",
                str(png_path),
                "-frames:v",
                str(beat_frames),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                str(seg_mp4),
            ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        segment_videos.append(seg_mp4)

    print("[4/4] Concatenating segments and muxing master AAC narration...")
    concat_file = work_dir / "concat_list.txt"
    concat_lines = [f"file '{p.as_posix()}'" for p in segment_videos]
    concat_file.write_text("\n".join(concat_lines), encoding="utf-8")

    silent_mp4 = work_dir / "silent_video.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(silent_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(silent_mp4),
            "-i",
            str(master_wav),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            "-shortest",
            str(output_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    print(f"DONE: Built {output_mp4} ({output_mp4.stat().st_size:,} bytes) + {output_srt.name}")
    return output_mp4, output_srt


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Stock Market Automation video course chapters.")
    parser.add_argument("--chapter", default="01", help="Chapter code to render (e.g., 01).")
    parser.add_argument(
        "--scratch-dir",
        default=str(
            Path(os.environ.get("TEMP", tempfile.gettempdir())) / "stock_market_course_build"
        ),
        help="Temporary directory for intermediate WAV, HTML, PNG, and MP4 segment files.",
    )
    parser.add_argument("--voice", default="Microsoft Zira Desktop", help="Windows SAPI voice name.")
    parser.add_argument("--rate", type=int, default=0, help="Windows SAPI speech rate (-10..10).")
    return parser.parse_args()


def main() -> int:
    sys.path.insert(0, str(COURSE_ROOT))
    args = parse_args()
    chapter_map = {
        "01": "chapters.ch01_project_overview",
    }
    if args.chapter not in chapter_map:
        raise ValueError(f"Chapter '{args.chapter}' is not yet implemented in build_course_video.py")
    build_chapter_video(
        chapter_module_name=chapter_map[args.chapter],
        scratch_dir=Path(args.scratch_dir),
        voice=args.voice,
        rate=args.rate,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
