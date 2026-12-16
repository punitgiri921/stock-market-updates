# Visual Developer Learning Course — Stock Market Automation

Welcome! This self-paced visual course teaches you **how professional Python automation applications are designed, connected, executed, debugged, and tested** using your actual [`stock-market-updates`](https://github.com/punitgiri921/stock-market-updates) codebase.

> **Current Phase:** **Phase B Prototype Ready for Review** (`videos/01_project_overview.mp4` + `01_project_overview.srt`) plus new **Non-Technical Flow Diagram** (`diagrams/non_technical_flow.png`). Chapters `02`–`13` await your prototype feedback.

---

## 1. Course Philosophy (3 Levels + 9-Step Sequence)

Every chapter teaches concepts in **three progressive layers**:
1. **Level 1 — Simple English:** Everyday analogies first — zero unexplained jargon.
2. **Level 2 — Code-Level Explanation:** Exact file, class/function, inputs, return values, internal behavior, and next caller.
3. **Level 3 — Senior Developer Perspective:** Why this choice was made, alternatives, trade-offs, failure modes, and what could break in production.

Every topic follows this sequence:
`Problem -> Why it matters -> Simple explanation -> Code implementation -> Runtime demonstration -> Real-world example -> Alternative approaches -> Trade-offs -> What could go wrong`

---

## 2. Course Directory Layout

| File / Folder | Purpose | Status |
|---|---|---|
| [course_outline.md](course_outline.md) | 13-chapter syllabus, durations, VS Code tracing drills, questions & separate Instructor Notes | Phase A Ready |
| [architecture_map.md](architecture_map.md) | Module responsibility table, layer boundaries, dependency injection & 11-decision alternatives table | Phase A Ready |
| [dependency_map.md](dependency_map.md) | Complete folder tree, exact import graph, call graph, class relationships & implemented vs future audit | Phase A Ready |
| [data_flow.md](data_flow.md) | Step-by-step execution trace of `--scenario all --headless`, object flow & VS Code debugging guide | Phase A Ready |
| [glossary.md](glossary.md) | 24 core engineering terms explained simply with exact codebase examples | Phase A Ready |
| [diagrams/](diagrams/) | 5 high-resolution PNG diagrams (`non_technical_flow.png`, `system_architecture.png`, `execution_flow.png`, `module_dependencies.png`, `data_flow.png`) | Phase A/B Ready |
| [video_scripts/](video_scripts/) | Narration + visual cues + highlighted code scripts for Chapters `01` through `13` | Phase A Ready |
| `videos/` | Actual playable `.mp4` + `.srt` chapters (`01_project_overview.mp4` rendered locally & `.srt` synced; `02`–`13` await approval) | Phase B Prototype Ready |

---

## 3. Honest Tooling Assessment & Video Production Workflow

Before recording any video, we audited all recording, rendering, audio, and editing tools installed on this machine:

| Tool / Library | Local Status | Role in Video Production |
|---|---|---|
| `ffmpeg` (`9.0-full_build`) & `ffprobe` | **Installed** | Encodes 1920x1080 H.264 `.mp4`, mixes voiceover audio, burns/attaches `.srt` subtitles |
| `playwright` (`1.49.1` Chromium) | **Installed** | Renders 1920x1080 syntax-highlighted code/pointer/diagram slides & records live browser runs as `.webm` |
| Windows SAPI TTS (`Microsoft David Desktop`, `Microsoft Zira Desktop`) | **Installed** | Generates clear offline `.wav` voiceover narration per slide/segment with exact measured durations |
| `OBS Studio` / `Shotcut` / `mmdc` / `dot` / `Pillow` / `moviepy` | **Not Installed** | Not required if using Playwright + SAPI + FFmpeg pipeline (or install OBS/Shotcut if you prefer manual screen recording) |

### Automated Phase B Production Workflow (Playable 1080p MP4)
1. **Visual Frames & Animated Code Tracing:** Playwright renders crisp 1920x1080 dark-theme developer slides featuring VS Code-style file tree, syntax-highlighted source blocks, animated call-stack arrows, variable state boxes, and live terminal/browser recordings (`--scenario all --dry-run`, `--inspect`, live countdown).
2. **Voiceover & Exact Timing Sync:** Windows `System.Speech.Synthesis.SpeechSynthesizer` generates `.wav` audio per cue and writes exact timestamps into `.srt` subtitle files.
3. **FFmpeg Assembly & Verification:** FFmpeg muxes rendered video frames + live browser clips + `.wav` audio + subtitles into standard playable `.mp4` (`H.264` + `AAC`), verified with `ffprobe` and audio/video playback checks.

---

## 4. How to Trace Any File Independently in VS Code

Whenever you open a file in `src/stock_market_automation/`, use these 4 habits (covered in detail inside [data_flow.md](data_flow.md) and Chapter 03):
1. **Go to Definition (`F12`):** Click any function or class name (for example `run_scenario_a` inside `main.py`) and press `F12` to jump straight to its implementation.
2. **Find All References (`Shift + F12`):** Click a class like `StockMarketScraper` to see every single place across `main.py`, `scenario_a.py`, `scenario_b.py`, `scenario_c.py`, and `tests/` that calls it.
3. **Call Hierarchy (`Alt + Shift + H`):** Inspect both *Incoming Calls* (who calls me?) and *Outgoing Calls* (what do I call?).
4. **Debugger Breakpoints (`F9` -> `F5` -> `F10` Step Over / `F11` Step Into):** Pause execution on `main.py` line 318 (`res_a = run_scenario_a(...)`) and inspect live `page`, `run_id`, `scraper`, and `store` variables in memory.
