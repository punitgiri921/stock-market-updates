"""Chapter 01: Project Overview (Phase B Prototype Benchmark) beat definitions."""

from __future__ import annotations

from pathlib import Path

from build_course_video import Beat

CHAPTER_META = {
    "slug": "ch01_project_overview",
    "chapter_label": "CHAPTER 01 • PROJECT OVERVIEW",
    "output_filename": "01_project_overview.mp4",
}

LIVE_CLIP_PATH = Path(
    r"C:\Users\lenovo\.gemini\antigravity\brain\754f2ce6-f16c-4fc8-bc02-e0651e7ac674\scratch\live_site_clip.webm"
)


def build_beats() -> list[Beat]:
    """Return the chronologically ordered visual and narrated teaching beats for Chapter 01."""
    return [
        # ===================================================================
        # SECTION 1: Welcome & The Problem We Are Solving (~1:15)
        # ===================================================================
        Beat(
            beat_id="s1_welcome",
            section="1. Problem & Course Goal",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="Stock Market Automation — How Real Python Apps Work",
            layout="hero_cards",
            narration=(
                "Welcome to Chapter 1 of our visual developer course on Stock Market Automation. "
                "Instead of treating this repository like black-box magic, we will trace how real modules collaborate inside Python."
            ),
            payload={
                "subtitle": "From a live webpage to verified Excel workbooks — taught at three clear levels",
                "analogy": "Our teaching goal: by the end of this course, you can open any file in this repo, trace what calls it, and debug or extend it independently.",
                "cards": [
                    {
                        "tag": "LEVEL 1 • PLAIN ENGLISH",
                        "accent": "green",
                        "title": "Start With Intuition",
                        "body": "Every module has a simple real-world job before we introduce any technical terms or design patterns.",
                    },
                    {
                        "tag": "LEVEL 2 • REAL CODE",
                        "accent": "blue",
                        "title": "Trace Actual Lines",
                        "body": "We read real functions inside src/, track objects passed between them, and follow return values back to main.py.",
                    },
                    {
                        "tag": "LEVEL 3 • SENIOR MINDSET",
                        "accent": "amber",
                        "title": "Trade-Offs & Failures",
                        "body": "Learn why engineers split files, use Decimal instead of float, guard against stale pages, and test safely offline.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s1_problem",
            section="1. Problem & Course Goal",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="The Manual Problem: Checking Stocks by Hand",
            layout="hero_cards",
            narration=(
                "Imagine watching stock prices manually all morning: opening the dropdown, clicking Search every four seconds, "
                "typing prices into Excel, comparing targets, and staring constantly for a seventy dollar drop."
            ),
            payload={
                "subtitle": "Why doing repetitive browser work manually breaks down fast",
                "cards": [
                    {
                        "tag": "PAIN POINT 1",
                        "accent": "rose",
                        "title": "Slow & Repetitive Clicks",
                        "body": "Selecting three companies manually every few seconds introduces typos, skipped timestamps, and missed ticks.",
                    },
                    {
                        "tag": "PAIN POINT 2",
                        "accent": "amber",
                        "title": "Monitoring Fatigue",
                        "body": "Waiting at your desk for Exenon UI Pharma to cross strictly below $70.00 is impractical without automation.",
                    },
                    {
                        "tag": "OUR SOLUTION",
                        "accent": "green",
                        "title": "Automated Python + Audit Trail",
                        "body": "One command drives Chrome via Playwright, checks strict Decimal math, alerts once on crossings, and saves Excel rows immediately.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s1_live_site",
            section="1. Problem & Course Goal",
            level="RUNTIME DEMO",
            title="Live Website Behaviour: What the Bot Actually Sees",
            layout="live_video_frame",
            narration=(
                "Here is the live challenge site running in Chrome right now. Notice what happens when our script picks Exenon UI Pharma and clicks Search."
            ),
            payload={
                "subtitle": "Real recording of https://rpachallenge.com/assets/rpaStockMarket/index.html",
                "video_path": str(LIVE_CLIP_PATH),
                "video_start_sec": 1.0,
                "callouts": [
                    {
                        "accent": "blue",
                        "title": "1. Dropdown (select#country)",
                        "body": "Lists companies dynamically plus a placeholder '----- Select -----'. Notice Exenon has two spaces in its option text.",
                    },
                    {
                        "accent": "purple",
                        "title": "2. Search Trigger",
                        "body": "Clicking Search loads Exenon at $78.00 and restarts JavaScript's 3-second tick timer.",
                    },
                    {
                        "accent": "green",
                        "title": "3. Output DOM Fields",
                        "body": "#result shows the company name, #cnt shows the current number, and #CurDate updates on every 3-second tick.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s1_live_gotcha",
            section="1. Problem & Course Goal",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Live Website Quirk: Why Discovery Came First",
            layout="live_video_frame",
            narration=(
                "Look closely at the browser clock field right after clicking Search. It briefly flashes an old October 2021 date before ticking to today."
            ),
            payload={
                "subtitle": "Stage 0 live discovery caught subtle JavaScript quirks before we wrote scenarios",
                "video_path": str(LIVE_CLIP_PATH),
                "video_start_sec": 3.5,
                "callouts": [
                    {
                        "accent": "amber",
                        "title": "Stale 2021 Timestamp Quirk",
                        "body": "Right after Search clicks, #CurDate shows 'Oct 29, 2021' until the first 3s JavaScript tick runs.",
                    },
                    {
                        "accent": "rose",
                        "title": "Counter Reset & NaN Bug",
                        "body": "Clicking Search resets Exenon back to $78.00! Letting counter fall below 32 produces literal 'NaN' text.",
                    },
                    {
                        "accent": "green",
                        "title": "Why We Built Defenses",
                        "body": "Because we inspected the real page first, scraper.py waits past 2021 clocks and rejects 'NaN' cleanly.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s1_three_jobs",
            section="1. Problem & Course Goal",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="Three Jobs Working Together From One Pipeline",
            layout="hero_cards",
            narration=(
                "The application automates three distinct scenarios during a run: collecting historical readings, comparing targets against Excel, "
                "and monitoring continuously for threshold crossings."
            ),
            payload={
                "subtitle": "Every reading and decision flows into a structured four-tab workbook",
                "analogy": "Think of a team of three specialists sharing one camera (StockMarketScraper) and one permanent ledger (ExcelResultStore).",
                "cards": [
                    {
                        "tag": "SCENARIO A • COLLECT",
                        "accent": "blue",
                        "title": "Multiple Readings",
                        "body": "Reads every discovered company 3 times at 4-second intervals, logging timestamps and detecting frozen pages.",
                    },
                    {
                        "tag": "SCENARIO C • COMPARE",
                        "accent": "green",
                        "title": "Target Decisions",
                        "body": "Joins latest actual prices with config/expected_prices.xlsx to label BUY, SELL, HOLD, or UNMATCHED.",
                    },
                    {
                        "tag": "SCENARIO B • MONITOR",
                        "accent": "amber",
                        "title": "Continuous Alerts",
                        "body": "Polls companies in dedicated tabs every 30s and alerts once when a stock drops strictly below $70.00.",
                    },
                ],
                "footer_note": "Important: Scenario C's BUY, SELL, and HOLD rules come strictly from the challenge spec — never real financial advice.",
            },
        ),
        # ===================================================================
        # SECTION 2: Repository Folder Structure (~1:15)
        # ===================================================================
        Beat(
            beat_id="s2_why_split",
            section="2. Folder Structure",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="Why Keep Code in Separate Files and Folders?",
            layout="hero_cards",
            narration=(
                "Beginners often put an entire automation inside one huge script. When Excel formatting breaks, editing line nine hundred risks breaking browser login too."
            ),
            payload={
                "subtitle": "Separation of concerns turns fragile scripts into maintainable software",
                "cards": [
                    {
                        "tag": "MONOLITH SCRIPT (RISKY)",
                        "accent": "rose",
                        "title": "One 1,800-Line File",
                        "body": "Mixes Playwright selectors, threshold rules, Excel formatting, and CLI flags together. Hard to test offline without launching Chrome.",
                    },
                    {
                        "tag": "MODULAR PACKAGE (SAFE)",
                        "accent": "green",
                        "title": "Small Focused Modules",
                        "body": "Each file owns one responsibility. You can test Decimal math in milliseconds and change Excel headers in one place.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s2_folders_core",
            section="2. Folder Structure",
            level="LEVEL 2 • ACTUAL CODE",
            title="Inside the Repository: Package & Config Layout",
            layout="vscode_trace",
            narration=(
                "In VS Code, all production Python modules sit under src/stock_market_automation/, while editable business rules stay neatly inside config."
            ),
            payload={
                "subtitle": "Changing thresholds or URLs happens in config/config.json without editing Python",
                "active_tree_item": "config.json",
                "file": "config/config.json",
                "lang": "json",
                "start_line": 1,
                "end_line": 28,
                "highlight_lines": [4, 10, 11, 16, 20, 24],
                "call_stack": ["config/config.json", "data/", "src/stock_market_automation/"],
                "object_steps": [
                    {
                        "kind": "create",
                        "label": "FOLDER • config/",
                        "expr": "config.json + expected_prices.xlsx",
                        "note": "Non-code rules operators can update safely: base_url, 4s readings, $70 threshold, target prices.",
                        "active": True,
                    },
                    {
                        "kind": "pass",
                        "label": "FOLDER • data/",
                        "expr": "input/expected_prices_template.xlsx -> output/",
                        "note": "Clean input backup template plus runtime Excel output workbook (excluded from Git pushes).",
                    },
                ],
                "takeaway": "Operators change JSON config values safely without risking syntax errors inside Python code.",
            },
        ),
        Beat(
            beat_id="s2_folders_code",
            section="2. Folder Structure",
            level="LEVEL 2 • ACTUAL CODE",
            title="The Remaining Config Sections: Scenario C, Execution & Logs",
            layout="vscode_trace",
            narration=(
                "The bottom half of config.json wires Scenario C's workbook path, the default execution order A then C then B, output file, and rotating logs."
            ),
            payload={
                "subtitle": "Every output filename and rule is declared cleanly upfront",
                "active_tree_item": "config.json",
                "file": "config/config.json",
                "lang": "json",
                "start_line": 29,
                "end_line": 56,
                "highlight_lines": [31, 35, 37, 40, 44, 54],
                "call_stack": ["ScenarioCConfig", "ExecutionConfig", "Output & Logging"],
                "object_steps": [
                    {
                        "kind": "state",
                        "label": "RULE • execution.all_order",
                        "expr": '["A", "C", "B"]',
                        "note": "Runs A first to harvest latest prices, then C immediately, then continuous monitoring B.",
                        "active": True,
                    },
                    {
                        "kind": "call",
                        "label": "RULE • safety defaults",
                        "expr": "auto_register_unmatched=true, channel='local'",
                        "note": "Unseen companies register safely as Inactive rather than guessing targets; alerts stay local until AWS approval.",
                    },
                ],
                "takeaway": "Central configuration avoids hidden constants buried inside multiple Python files.",
            },
        ),
        Beat(
            beat_id="s2_pyproject",
            section="2. Folder Structure",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Packaging & Hygiene: pyproject.toml and .gitignore",
            layout="vscode_trace",
            narration=(
                "Two tiny root files glue the repository together: pyproject.toml tells Python and pytest to import from src, while .gitignore protects secrets."
            ),
            payload={
                "subtitle": "Preventing import headaches and accidental secret leaks on GitHub",
                "active_tree_item": "tests/",
                "file": "pyproject.toml",
                "lang": "plain",
                "start_line": 1,
                "end_line": 19,
                "highlight_lines": [11, 12, 14, 15, 18],
                "call_stack": ["pytest", "pyproject.toml", "src/stock_market_automation"],
                "object_steps": [
                    {
                        "kind": "create",
                        "label": "PACKAGING • src layout",
                        "expr": 'where = ["src"], pythonpath = ["src"]',
                        "note": "Forces imports to go cleanly through package 'stock_market_automation', never accidental root scripts.",
                        "active": True,
                    },
                    {
                        "kind": "state",
                        "label": "SECURITY • .gitignore",
                        "expr": ".env, logs/*.log, data/output/*.xlsx, *.html",
                        "note": "Keeps private credentials, runtime logs, generated Excel results, and local HTML trackers off GitHub.",
                    },
                ],
                "takeaway": "Clean project layout ensures your code runs identically on another developer's laptop.",
            },
        ),
        Beat(
            beat_id="s2_recap",
            section="2. Folder Structure",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="Mental Map of Our Folder Responsibilities",
            layout="hero_cards",
            narration=(
                "Whenever you feel lost in the workspace, remember four buckets: code lives in src, rules live in config, "
                "automated proof lives in tests, and outputs land in data output and logs."
            ),
            payload={
                "subtitle": "Four predictable homes for every file in the project",
                "cards": [
                    {
                        "tag": "CODE • src/",
                        "accent": "blue",
                        "title": "13 Python Modules",
                        "body": "Core engine: entry point, config validation, browser wrapper, scraper, scenarios A/B/C, Excel handler, errors, logs.",
                    },
                    {
                        "tag": "RULES • config/",
                        "accent": "green",
                        "title": "Settings & Expected Sheet",
                        "body": "config.json and expected_prices.xlsx. Edit thresholds, intervals, or targets here first.",
                    },
                    {
                        "tag": "PROOF • tests/ & docs/",
                        "accent": "purple",
                        "title": "Tests & Verification Docs",
                        "body": "Stage 1–9 test suite (73 total tests) plus discovery, architecture, and acceptance reports.",
                    },
                    {
                        "tag": "OUTPUT • data/ & logs/",
                        "accent": "amber",
                        "title": "Runtime Artifacts",
                        "body": "Generated Excel results, rotating RunID log files, and diagnostic failure PNG screenshots.",
                    },
                ],
            },
        ),
        # ===================================================================
        # SECTION 3: 4-Layer System Architecture (~1:30)
        # ===================================================================
        Beat(
            beat_id="s3_arch_full",
            section="3. System Architecture",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="The Big Picture: Four Clean Architecture Layers",
            layout="diagram_view",
            narration=(
                "Our system architecture diagram reads cleanly from left to right. Configuration rules and error types sit on the far left, "
                "and finished Excel workbooks come out on the right."
            ),
            payload={
                "subtitle": "Each layer talks only to clear interfaces — zero tangled spaghetti imports",
                "image_path": "learning/video_course/diagrams/system_architecture.png",
                "side_cards": [
                    {
                        "accent": "blue",
                        "title": "How to Read This Map",
                        "body": "Move left to right along the execution path: Foundation -> Runtime Core -> Shared Scraper -> Scenarios -> Outputs.",
                    },
                    {
                        "accent": "green",
                        "title": "Why Arrows Point One Way",
                        "body": "Data flows forward cleanly. ExcelResultStore never imports main.py, and scenarios never launch Chromium themselves.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s3_arch_col1",
            section="3. System Architecture",
            level="LEVEL 2 • ACTUAL CODE",
            title="Layer 1 — Config & Exceptions (The Safety Foundation)",
            layout="diagram_view",
            narration=(
                "Layer 1 holds config_loader.py and exceptions.py. At startup, config_loader validates every field into read-only dataclasses before a browser ever opens."
            ),
            payload={
                "subtitle": "Fail-fast configuration + specific error types prevent silent disasters",
                "image_path": "learning/video_course/diagrams/system_architecture.png",
                "focus_box": [2, 18, 22, 74, "LAYER 1 • CONFIG & ERRORS"],
                "side_cards": [
                    {
                        "accent": "blue",
                        "title": "config_loader.py",
                        "bullets": [
                            "Reads config/config.json once",
                            "Converts $70.00 to exact Decimal",
                            "Locks settings in frozen dataclasses",
                        ],
                    },
                    {
                        "accent": "amber",
                        "title": "exceptions.py",
                        "bullets": [
                            "Defines StockAutomationError base class",
                            "Separates retryable web issues from fatal Excel locks",
                        ],
                    },
                ],
            },
        ),
        Beat(
            beat_id="s3_arch_col2",
            section="3. System Architecture",
            level="LEVEL 2 • ACTUAL CODE",
            title="Layer 2 — Runtime Core: Orchestration & Browser Control",
            layout="diagram_view",
            narration=(
                "Layer 2 contains main.py, logger.py, browser.py, and page_inspector.py. Think of main.py as the coordinator and BrowserSession as the Chrome driver."
            ),
            payload={
                "subtitle": "Owns CLI startup, RunID stamping, Playwright lifecycle, and DOM selector constants",
                "image_path": "learning/video_course/diagrams/system_architecture.png",
                "focus_box": [25, 18, 24, 74, "LAYER 2 • CORE & BROWSER"],
                "side_cards": [
                    {
                        "accent": "blue",
                        "title": "main.py & logger.py",
                        "body": "main.py parses CLI flags and stamps one RunID across every log line via RunIdFilter.",
                    },
                    {
                        "accent": "green",
                        "title": "browser.py & page_inspector.py",
                        "body": "Opens Chromium safely inside a context manager and stores CSS selectors in one shared place.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s3_arch_col3",
            section="3. System Architecture",
            level="LEVEL 2 • ACTUAL CODE",
            title="Layer 3 — One Reusable Scraper Feeding Three Scenarios",
            layout="diagram_view",
            narration=(
                "Layer 3 is the heart of reuse. StockMarketScraper and price_parser.py handle clicking, waiting, and validating text so Scenarios A, B, and C share identical logic."
            ),
            payload={
                "subtitle": "Zero duplicated selector code across Scenarios A, B, and C",
                "image_path": "learning/video_course/diagrams/system_architecture.png",
                "focus_box": [50, 18, 25, 74, "LAYER 3 • SCRAPER & SCENARIOS"],
                "side_cards": [
                    {
                        "accent": "purple",
                        "title": "scraper.py & price_parser.py",
                        "body": "Every scenario uses StockMarketScraper.get_price_record(), which delegates validation strictly to parse_price().",
                    },
                    {
                        "accent": "blue",
                        "title": "scenario_a / c / b.py",
                        "body": "Pure scenario workflows focusing on interval timing, threshold transitions, and target comparison rules.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s3_arch_col4",
            section="3. System Architecture",
            level="LEVEL 2 • ACTUAL CODE",
            title="Layer 4 — Persistence, Alerts & Diagnostic Outputs",
            layout="diagram_view",
            narration=(
                "Finally, Layer 4 writes permanent records. ExcelResultStore appends every single reading, alert, decision, and run summary immediately to disk."
            ),
            payload={
                "subtitle": "Immediate incremental saves protect data even if a run stops partway",
                "image_path": "learning/video_course/diagrams/system_architecture.png",
                "focus_box": [76, 18, 22, 74, "LAYER 4 • STORAGE & LOGS"],
                "side_cards": [
                    {
                        "accent": "green",
                        "title": "excel_handler.py",
                        "body": "Manages PriceReadings, Alerts, Decisions, and RunSummary sheets plus ExpectedPrices joins.",
                    },
                    {
                        "accent": "amber",
                        "title": "notification.py",
                        "body": "Dispatches local console and log alerts today, with explicit guards against unapproved SMTP or AWS SNS calls.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s3_senior_di",
            section="3. System Architecture",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Senior Principle: Why main.py Injects Helpers Downward",
            layout="hero_cards",
            narration=(
                "Notice a key architectural pattern: scenarios do not construct ExcelResultStore or launch Playwright themselves. "
                "Instead, main.py creates helpers once and passes them in."
            ),
            payload={
                "subtitle": "Dependency injection makes testing, dry-runs, and debugging effortless",
                "analogy": "Imagine handing a carpenter tools from your toolbox rather than telling them to drive to the hardware store inside every task.",
                "cards": [
                    {
                        "tag": "BENEFIT 1 • REUSE",
                        "accent": "blue",
                        "title": "Single Shared Workbook Lock",
                        "body": "Scenario A, C, and B all write sequentially through one ExcelResultStore pointing at the exact configured workbook.",
                    },
                    {
                        "tag": "BENEFIT 2 • OFFLINE DRY-RUN",
                        "accent": "green",
                        "title": "Swappable Fake Helpers",
                        "body": "Passing --dry-run lets main.py swap BrowserSession and StockMarketScraper cleanly while testing real scenario math.",
                    },
                    {
                        "tag": "BENEFIT 3 • FAST UNIT TESTS",
                        "accent": "purple",
                        "title": "No Chrome Needed for Math",
                        "body": "Unit tests inject MagicMock scrapers and tmp_path Excel stores to verify edge cases in milliseconds.",
                    },
                ],
            },
        ),
        # ===================================================================
        # SECTION 4: Entry Point & Startup Code Walkthrough (~1:30)
        # ===================================================================
        Beat(
            beat_id="s4_main_entry",
            section="4. Entry Point (main.py)",
            level="LEVEL 2 • ACTUAL CODE",
            title="Where Execution Begins: main() Startup & CLI Parsing",
            layout="vscode_trace",
            narration=(
                "When you type python -m stock_market_automation.main, execution starts at the bottom line raising SystemExit of main.py."
            ),
            payload={
                "subtitle": "First three jobs inside main(): load environment secrets, parse CLI flags, and validate config",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 447,
                "end_line": 465,
                "highlight_lines": [447, 449, 450, 451, 454],
                "exec_line": 454,
                "call_stack": ["Terminal CLI", "main(argv)"],
                "object_steps": [
                    {
                        "kind": "call",
                        "label": "STEP 1 • load_dotenv()",
                        "expr": "Reads optional .env secrets",
                        "note": "Keeps API or email credentials out of Git while loading them cleanly at startup.",
                    },
                    {
                        "kind": "create",
                        "label": "STEP 2 • build_parser()",
                        "expr": "args = parser.parse_args(argv)",
                        "note": "Parses --scenario, --headless, --dry-run, --inspect, and --check-config.",
                    },
                    {
                        "kind": "create",
                        "label": "STEP 3 • load_config()",
                        "expr": "config: AppConfig",
                        "note": "Parses JSON and returns an immutable AppConfig dataclass tree.",
                        "active": True,
                    },
                ],
                "takeaway": "Nothing touches Chrome or Excel until CLI arguments and config.json pass strict validation.",
            },
        ),
        Beat(
            beat_id="s4_fail_fast",
            section="4. Entry Point (main.py)",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Fail-Fast Config Guard & CLI Overrides",
            layout="vscode_trace",
            narration=(
                "Notice lines 455 to 460: CLI flags like headless or threshold overrides apply via dataclasses dot replace, and any invalid config immediately returns exit code 2."
            ),
            payload={
                "subtitle": "Frozen configs stay read-only; intentional CLI overrides return clean modified copies",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 452,
                "end_line": 470,
                "highlight_lines": [455, 456, 457, 458, 459, 460],
                "warn_lines": [458, 460],
                "exec_line": 458,
                "call_stack": ["main(argv)", "load_config()", "dataclasses.replace()"],
                "object_steps": [
                    {
                        "kind": "state",
                        "label": "IMMUTABLE PATTERN",
                        "expr": "config = replace(config, scenario_b=sb_cfg)",
                        "note": "Instead of mutating config objects in place, Python's replace() builds a new checked copy.",
                        "active": True,
                    },
                    {
                        "kind": "return",
                        "label": "EXIT CODE 2 • FAIL FAST",
                        "expr": "except (StockAutomationError, ValueError): return 2",
                        "note": "Negative intervals or malformed money strings stop right here before wasting time opening Chromium.",
                    },
                ],
                "takeaway": "Catching configuration mistakes in milliseconds saves debugging painful downstream failures.",
            },
        ),
        Beat(
            beat_id="s4_runid_logging",
            section="4. Entry Point (main.py)",
            level="LEVEL 2 • ACTUAL CODE",
            title="Check-Config, Unique RunID & Rotating Logs",
            layout="vscode_trace",
            narration=(
                "If --check-config was requested, main prints the validated summary and exits zero. Otherwise, it stamps a fresh RunID and wires up logging."
            ),
            payload={
                "subtitle": "One RunID ties logs, screenshots, and every Excel sheet row together",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 462,
                "end_line": 480,
                "highlight_lines": [462, 469, 471, 472, 475, 476],
                "exec_line": 471,
                "call_stack": ["main(argv)", "generate_run_id()", "configure_logging()"],
                "object_steps": [
                    {
                        "kind": "create",
                        "label": "TRACE KEY • generate_run_id()",
                        "expr": "run-20261216T040044-d58f4f",
                        "note": "Combines current timestamp plus 6 hex characters so two consecutive runs never collide.",
                        "active": True,
                    },
                    {
                        "kind": "call",
                        "label": "LOGS • configure_logging()",
                        "expr": "RotatingFileHandler(maxBytes=2MB, backupCount=5)",
                        "note": "RunIdFilter injects run_id automatically into every log line written across all 13 modules.",
                    },
                ],
                "takeaway": "With 50 runs stored in one log file, RunID lets you isolate one run cleanly with a quick search.",
            },
        ),
        Beat(
            beat_id="s4_dispatch",
            section="4. Entry Point (main.py)",
            level="LEVEL 2 • ACTUAL CODE",
            title="Routing Commands: --inspect vs --scenario",
            layout="vscode_trace",
            narration=(
                "Lines 479 through 504 route the command cleanly: --inspect opens the page just to audit selectors, while --scenario launches run_scenarios."
            ),
            payload={
                "subtitle": "Clean routing keeps diagnostic inspection separate from data-writing automation",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 479,
                "end_line": 504,
                "highlight_lines": [479, 481, 490, 491, 493, 499],
                "exec_line": 493,
                "call_stack": ["main()", "run_scenarios(...)"],
                "object_steps": [
                    {
                        "kind": "call",
                        "label": "BRANCH 1 • --inspect",
                        "expr": "run_inspect(base_url, headless, timeout)",
                        "note": "Audits live DOM dropdown options and prices without modifying Excel.",
                    },
                    {
                        "kind": "pass",
                        "label": "BRANCH 2 • --scenario",
                        "expr": "run_scenarios(config, scenario_arg, run_id, headless, dry_run, max_retries)",
                        "note": "Hands validated config and run_id into the main scenario coordinator and returns its integer exit code.",
                        "active": True,
                    },
                ],
                "takeaway": "Keeping main() under 60 lines makes the whole application startup readable at a single glance.",
            },
        ),
        Beat(
            beat_id="s4_live_inspect_demo",
            section="4. Entry Point (main.py)",
            level="RUNTIME DEMO",
            title="Live Startup Verification: --check-config & --inspect",
            layout="terminal_excel",
            narration=(
                "Here is actual output captured from running --check-config and --inspect against the live page, confirming all three companies and selectors."
            ),
            payload={
                "subtitle": "Captured from real project execution in Windows PowerShell",
                "term_badge": "LIVE VERIFIED",
                "terminal_cmd": r".\.venv\Scripts\python.exe -m stock_market_automation.main --check-config && --inspect --headless",
                "terminal_lines": [
                    "Config OK: url=https://rpachallenge.com/assets/rpaStockMarket/index.html",
                    "  | A(readings=3, interval=4s, stale_watch=30s)",
                    "  | B(scope=all_discovered, companies=['Exenon UI Pharma'], default_threshold=$70.00)",
                    "  | C(equal=HOLD, scope=latest_valid_per_company, auto_register=True)",
                    "--- Live Page Inspection ---",
                    "Page Title          : RPA Stock Market",
                    "Dropdown Selector   : select#country",
                    "Search Trigger      : .navbar2 input[type='image'] (visible=True)",
                    "Displayed Price     : 70.65 (#cnt) | Last Updated: Oct 29, 2021 ... (#CurDate)",
                    "Companies Found (3) : 'Exenon UI  Pharma.', 'WEX Academy Inc.', 'Exxon RPA Corp.'",
                    "Diagnostic Screenshot: screenshots\\inspect_20261215T230516Z.png",
                ],
                "terminal_hi": [0, 6, 7, 9],
                "workbook_name": "Discovery Snapshot (page_inspector.py)",
                "sheets": ["DiscoveredDOM", "ExpectedPrices"],
                "active_sheet": "DiscoveredDOM",
                "table_headers": ["Element", "CSS Selector", "Live Discovered Value"],
                "table_rows": [
                    ["Company Dropdown", "select#country", "3 companies + placeholder"],
                    ["Search Trigger", ".navbar2 input[type='image']", "Visible clickable button"],
                    ["Company Heading", "#result", "Exenon UI Pharma"],
                    ["Stock Price", "#cnt", "70.65"],
                    ["Clock Field", "#CurDate", "EST live timestamp string"],
                ],
                "excel_note": "Note: Exenon UI  Pharma. has two spaces inside the website option value — that is why normalize_company_name() is essential!",
            },
        ),
        # ===================================================================
        # SECTION 5: Deep Execution Flow — Creating, Passing & Returning Objects (~2:10)
        # ===================================================================
        Beat(
            beat_id="s5_oop_primer",
            section="5. Execution Flow Trace",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="Five Essential Mechanics: Creating, Passing & Returning Objects",
            layout="hero_cards",
            narration=(
                "Before diving into run_scenarios, pause to distinguish four Python actions visually: creating a helper once, passing it into functions, calling its methods, and receiving a return object."
            ),
            payload={
                "subtitle": "Understanding how modules communicate without global variables",
                "cards": [
                    {
                        "tag": "1 • CREATE OBJECT",
                        "accent": "green",
                        "title": "store = ExcelResultStore(path)",
                        "body": "Allocates one workbook manager object in memory inside run_scenarios().",
                    },
                    {
                        "tag": "2 • PASS OBJECT",
                        "accent": "blue",
                        "title": "result_store=store",
                        "body": "Hands that exact same manager reference into run_scenario_a, C, and B — no new copies made.",
                    },
                    {
                        "tag": "3 • CALL METHOD",
                        "accent": "purple",
                        "title": "result_store.append_price_reading(...)",
                        "body": "Inside Scenario A, calling a method on the passed object writes directly to disk via store.",
                    },
                    {
                        "tag": "4 • RETURN & UPDATE STATE",
                        "accent": "amber",
                        "title": "res_a = run_scenario_a(...)",
                        "body": "When Scenario A finishes, its ScenarioAResult flows back to main.py to update latest_valid_by_company.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s5_run_scenarios_setup",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Inside run_scenarios(): Creating Shared Helpers & State",
            layout="vscode_trace",
            narration=(
                "Now trace lines 259 to 284 of main.py. Right at the top of run_scenarios, it builds scenario_list, creates store and notifier, and initializes shared state."
            ),
            payload={
                "subtitle": "One ExcelResultStore and one LocalNotifier serve the entire run",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 259,
                "end_line": 284,
                "highlight_lines": [271, 272, 273, 281],
                "breakpoint_line": 272,
                "exec_line": 281,
                "call_stack": ["main()", "run_scenarios()"],
                "object_steps": [
                    {
                        "kind": "create",
                        "label": "[CREATE] ExcelResultStore",
                        "expr": "store = ExcelResultStore(config.output.workbook)",
                        "note": "Created once in main.py so Scenarios A, C, and B share one single workbook writer.",
                        "active": True,
                    },
                    {
                        "kind": "create",
                        "label": "[CREATE] LocalNotifier",
                        "expr": "notifier = LocalNotifier(config.notifications)",
                        "note": "Created once in main.py to handle console/log threshold alert formatting.",
                    },
                    {
                        "kind": "state",
                        "label": "[SHARED STATE] Dict",
                        "expr": "latest_valid_by_company: dict[str, PriceRecord] = {}",
                        "note": "Empty basket in main.py waiting for Scenario A to fill it with fresh verified prices.",
                    },
                ],
                "takeaway": "Notice scenario_list becomes ['A', 'C', 'B'] automatically when --scenario all is passed.",
            },
        ),
        Beat(
            beat_id="s5_browser_open",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Launching Chromium Safely Inside a Retry Loop & Context Manager",
            layout="vscode_trace",
            narration=(
                "Lines 300 to 311 enter the retry loop, create StockMarketScraper, and open BrowserSession using Python's with statement so Chrome always closes cleanly."
            ),
            payload={
                "subtitle": "Context managers guarantee cleanup even when crashes happen halfway",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 300,
                "end_line": 315,
                "highlight_lines": [300, 301, 305, 309, 310],
                "exec_line": 310,
                "call_stack": ["main()", "run_scenarios()", "BrowserSession.__enter__()"],
                "object_steps": [
                    {
                        "kind": "create",
                        "label": "[CREATE] Scraper",
                        "expr": "scraper = StockMarketScraper()  # or _DryRunScraper",
                        "note": "Swapped cleanly in one line if dry_run=True is active.",
                    },
                    {
                        "kind": "create",
                        "label": "[CONTEXT MANAGER] with session_cls(...) as session:",
                        "expr": "Calls BrowserSession.__enter__() -> launches Chromium",
                        "note": "Python promises __exit__() will close Playwright and Chrome cleanly on return OR crash.",
                        "active": True,
                    },
                    {
                        "kind": "call",
                        "label": "[CALL] Open First Tab",
                        "expr": "page = session.new_page(config.application.base_url)",
                        "note": "Navigates directly to rpachallenge.com and returns a live Playwright Page object.",
                    },
                ],
                "takeaway": "One browser and one initial Page tab are now live and ready for Scenario A.",
            },
        ),
        Beat(
            beat_id="s5_call_a",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Step 1: Passing Helper Objects Into run_scenario_a()",
            layout="vscode_trace",
            narration=(
                "Now execution enters Scenario A at line 318. Look at every argument passed in: the open browser page, run_id, Scenario A config, scraper, and result_store."
            ),
            payload={
                "subtitle": "Trace every incoming dependency arrow carefully",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 312,
                "end_line": 334,
                "highlight_lines": [313, 318, 319, 320, 321, 322, 323, 325],
                "breakpoint_line": 318,
                "exec_line": 318,
                "call_stack": ["main()", "run_scenarios()", "run_scenario_a()"],
                "object_steps": [
                    {
                        "kind": "pass",
                        "label": "[PASS IN ──▶] Browser Tab",
                        "expr": "page  (live Playwright Page)",
                        "note": "Scenario A does NOT open Chrome; it operates on main.py's existing tab.",
                    },
                    {
                        "kind": "pass",
                        "label": "[PASS IN ──▶] Shared Helpers",
                        "expr": "scraper=scraper, result_store=store",
                        "note": "Inside scenario_a.py, it calls scraper.get_price_record() and store.append_price_reading().",
                        "active": True,
                    },
                ],
                "takeaway": "When you see objects passed as keyword arguments like result_store=store, pause and ask: who created this and who else shares it?",
            },
        ),
        Beat(
            beat_id="s5_return_a",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Return Arrow: ScenarioAResult Flows Back Into main.py",
            layout="vscode_trace",
            narration=(
                "When run_scenario_a finishes, it returns a ScenarioAResult object into res_a. Line 329 immediately merges those fresh readings into latest_valid_by_company."
            ),
            payload={
                "subtitle": "Watch how data returned by Scenario A becomes input for Scenario C",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 318,
                "end_line": 335,
                "highlight_lines": [318, 326, 327, 328, 329],
                "exec_line": 329,
                "call_stack": ["main()", "run_scenarios()  [res_a returned]"],
                "object_steps": [
                    {
                        "kind": "return",
                        "label": "[◀── RETURN VALUE] res_a",
                        "expr": "res_a: ScenarioAResult",
                        "note": "Travels back from scenario_a.py carrying counts and the newest valid PriceRecord per company.",
                        "active": True,
                    },
                    {
                        "kind": "state",
                        "label": "[UPDATE SHARED STATE]",
                        "expr": "latest_valid_by_company.update(res_a.latest_valid_by_company)",
                        "note": "main.py stores all 3 fresh company prices right in memory for the very next scenario!",
                    },
                ],
                "takeaway": "Returning structured summary dataclasses makes handoffs between pipeline stages clean and bug-free.",
            },
        ),
        Beat(
            beat_id="s5_call_c",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Step 2: Why Scenario C Runs Before Scenario B",
            layout="vscode_trace",
            narration=(
                "Next, at line 338, Scenario C receives those saved prices through latest_records. Because Scenario A just scraped every company cleanly, Scenario C evaluates targets immediately."
            ),
            payload={
                "subtitle": "Running A -> C -> B avoids redundant scraping cycles",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 336,
                "end_line": 356,
                "highlight_lines": [336, 338, 342, 343, 344, 348],
                "exec_line": 338,
                "call_stack": ["main()", "run_scenarios()", "run_scenario_c()"],
                "object_steps": [
                    {
                        "kind": "pass",
                        "label": "[PASS IN ──▶] Cached Latest Prices",
                        "expr": "latest_records=latest_valid_by_company or None",
                        "note": "If Scenario A already ran, Scenario C reuses those fresh prices instead of re-clicking Search for every stock.",
                        "active": True,
                    },
                    {
                        "kind": "return",
                        "label": "[◀── RETURN VALUE] res_c",
                        "expr": "ScenarioCResult (decisions, matched, unmatched)",
                        "note": "Meanwhile, every BUY/SELL/HOLD decision row was already saved to Excel via result_store=store.",
                    },
                ],
                "takeaway": "If a user runs --scenario C alone, latest_records is None, so Scenario C knows to scrape fresh prices itself.",
            },
        ),
        Beat(
            beat_id="s5_call_b",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Step 3: Scenario B Receives Both BrowserSession & Notifier",
            layout="vscode_trace",
            narration=(
                "Look at line 367: Scenario B receives two extra objects that A and C did not need — session, so it can open isolated browser tabs, and notifier, to emit alerts."
            ),
            payload={
                "subtitle": "Each function receives strictly the dependencies its job requires",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 357,
                "end_line": 391,
                "highlight_lines": [367, 368, 369, 373, 374, 375, 391],
                "exec_line": 367,
                "call_stack": ["main()", "run_scenarios()", "run_scenario_b()"],
                "object_steps": [
                    {
                        "kind": "pass",
                        "label": "[PASS IN ──▶] session + initial_page",
                        "expr": "session=session, initial_page=page",
                        "note": "Scenario B monitors multiple companies concurrently, so it uses session.new_page() to keep one tab per company.",
                        "active": True,
                    },
                    {
                        "kind": "pass",
                        "label": "[PASS IN ──▶] notifier=notifier",
                        "expr": "LocalNotifier instance",
                        "note": "Whenever price crosses strictly below threshold, Scenario B notifies cleanly AND saves an Alerts row.",
                    },
                ],
                "takeaway": "Passing explicit parameters tells you at a glance what resources a scenario is allowed to touch.",
            },
        ),
        Beat(
            beat_id="s5_exec_diagram",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Full Chronological Execution Flow Recap",
            layout="diagram_view",
            narration=(
                "Look at our execution flow diagram to lock in the full timeline: from startup validation and browser creation through Scenarios A, C, and B down to RunSummary."
            ),
            payload={
                "subtitle": "Every step verified line-for-line against main.py",
                "image_path": "learning/video_course/diagrams/execution_flow.png",
                "side_cards": [
                    {
                        "accent": "blue",
                        "title": "1. Boot & Setup",
                        "body": "main() validates config, mints RunID, initializes logs, creates store and notifier.",
                    },
                    {
                        "accent": "green",
                        "title": "2. Execute Loop (A -> C -> B)",
                        "body": "Inside BrowserSession, shared scraper feeds Scenario A, hands fresh prices to C, then opens dedicated tabs for B.",
                    },
                    {
                        "accent": "amber",
                        "title": "3. Guaranteed Finalize",
                        "body": "Context manager closes Chrome cleanly, and store.append_run_summary writes the final scorecard row.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s5_finalize_summary",
            section="5. Execution Flow Trace",
            level="LEVEL 2 • ACTUAL CODE",
            title="Closing Chrome Safely & Writing Final RunSummary",
            layout="vscode_trace",
            narration=(
                "After breaking out of the retry loop, the with block automatically triggers BrowserSession dot exit to close Chrome, and line 424 writes the RunSummary row."
            ),
            payload={
                "subtitle": "Even on warnings or Ctrl+C interrupts, the workbook receives a truthful RunSummary",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 419,
                "end_line": 445,
                "highlight_lines": [419, 420, 424, 425, 435, 444],
                "exec_line": 424,
                "call_stack": ["main()", "run_scenarios()", "store.append_run_summary()"],
                "object_steps": [
                    {
                        "kind": "state",
                        "label": "PARTIAL FAILURE CHECK",
                        "expr": "if readings_failed > 0: overall_status = 'COMPLETED_WITH_WARNINGS'",
                        "note": "If 17 readings passed and 1 timed out, status honestly reflects partial warnings instead of faking clean success.",
                    },
                    {
                        "kind": "call",
                        "label": "[CALL] Final Ledger Row",
                        "expr": "store.append_run_summary(RunSummaryRow(...))",
                        "note": "Writes total companies, reading counts, alert count, decision count, and OverallStatus to Excel.",
                        "active": True,
                    },
                ],
                "takeaway": "Returning exit_code cleanly to main() makes automation friendly for Windows Task Scheduler or CI pipelines.",
            },
        ),
        # ===================================================================
        # SECTION 6: How All Three Scenarios Work Internally (~1:30)
        # ===================================================================
        Beat(
            beat_id="s6_visual_overview",
            section="6. The Three Scenarios",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="Visual Guide: How Scenarios A, B, and C Behave",
            layout="diagram_view",
            narration=(
                "This three-panel chart captures what actually happens when the automation runs against the challenge page, where prices start high after Search and tick down every three seconds."
            ),
            payload={
                "subtitle": "Real price behavior discovered on rpachallenge.com across A, B, and C",
                "image_path": "docs/scenarios_visual_guide.png",
                "side_cards": [
                    {
                        "accent": "blue",
                        "title": "Scenario A (Left Panel)",
                        "body": "Reads 3 ticks separated by 4 seconds per company -> records trend to PriceReadings.",
                    },
                    {
                        "accent": "rose",
                        "title": "Scenario B (Center Panel)",
                        "body": "Dedicated tab per company -> alerts ONCE when crossing strictly below $70.00.",
                    },
                    {
                        "accent": "green",
                        "title": "Scenario C (Right Panel)",
                        "body": "Compares latest price against ExpectedPrices -> BUY (<), SELL (>), or HOLD (==).",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s6_scen_a_focus",
            section="6. The Three Scenarios",
            level="LEVEL 2 • ACTUAL CODE",
            title="Scenario A: Dynamic Discovery, 4s Interval & 30s Stale Watch",
            layout="diagram_view",
            narration=(
                "Scenario A never hardcodes company names. It reads the dropdown options live, selects each company, waits four seconds between readings, and watches up to thirty seconds for stalled refreshes."
            ),
            payload={
                "subtitle": "Handles new companies added tomorrow automatically without touching code",
                "image_path": "docs/scenarios_visual_guide.png",
                "focus_box": [1, 12, 33, 83, "SCENARIO A • MULTIPLE READINGS"],
                "side_cards": [
                    {
                        "accent": "blue",
                        "title": "Dynamic Dropdown Loop",
                        "body": "get_company_names(page) discovers all 3 companies automatically from select#country.",
                    },
                    {
                        "accent": "amber",
                        "title": "StaleDataError Protection",
                        "body": "If neither price nor timestamp changes for 30s, Scenario A logs STALE_DATA and continues to the next company.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s6_scen_c_focus",
            section="6. The Three Scenarios",
            level="LEVEL 2 • ACTUAL CODE",
            title="Scenario C: Normalized Target Join (BUY / SELL / HOLD)",
            layout="diagram_view",
            narration=(
                "Scenario C joins live actual prices against config expected_prices dot xlsx using normalized names, applying strict Decimal comparisons and registering unseen companies safely as inactive."
            ),
            payload={
                "subtitle": "Challenge spec rules only — never guesses a missing target price",
                "image_path": "docs/scenarios_visual_guide.png",
                "focus_box": [66, 12, 33, 83, "SCENARIO C • TARGET COMPARISON"],
                "side_cards": [
                    {
                        "accent": "green",
                        "title": "Name Normalization",
                        "body": "normalize_company_name() collapses double spaces and trailing dots so 'Exenon UI  Pharma.' matches 'Exenon UI Pharma'.",
                    },
                    {
                        "accent": "amber",
                        "title": "Safe Unmatched Rule",
                        "body": "Unknown companies get Status='UNMATCHED' and register with Active=FALSE and blank ExpectedPrice. Never financial advice.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s6_scen_b_tabs",
            section="6. The Three Scenarios",
            level="LEVEL 2 • ACTUAL CODE",
            title="Scenario B: Why Dedicated Tabs Beat Clicking Search Repeatedly",
            layout="diagram_view",
            narration=(
                "Remember what happened when we tested Search live? Every Search click resets Exenon's price back to $78.00! "
                "Scenario B solves this by keeping one isolated browser tab per company."
            ),
            payload={
                "subtitle": "Clicking Search on every poll would trap prices above $70 forever",
                "image_path": "docs/scenarios_visual_guide.png",
                "focus_box": [34, 12, 32, 83, "SCENARIO B • CONTINUOUS ALERTING"],
                "side_cards": [
                    {
                        "accent": "purple",
                        "title": "One Tab Per Company",
                        "body": "Search clicks ONCE to initialize each company's tab. Subsequent polls simply read updated DOM values without resetting ticks.",
                    },
                    {
                        "accent": "blue",
                        "title": "Clean Shutdown",
                        "body": "All extra tabs created via session.new_page() close reliably inside Scenario B's finally block.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s6_scen_b_state",
            section="6. The Three Scenarios",
            level="LEVEL 2 • ACTUAL CODE",
            title="Inside evaluate_alert_transition(): No Repeated Alert Spam",
            layout="vscode_trace",
            narration=(
                "Look at lines 53 to 79 of scenario_b.py. Strictly below threshold triggers CROSSING_BELOW once, subsequent polls while still below stay silent, and returning to $70 triggers RECOVERY."
            ),
            payload={
                "subtitle": "State machine transitions prevent flooding operators every 30 seconds",
                "active_tree_item": "scenario_b.py",
                "file": "src/stock_market_automation/scenario_b.py",
                "start_line": 53,
                "end_line": 79,
                "highlight_lines": [64, 65, 70, 71, 72, 75, 76],
                "exec_line": 71,
                "call_stack": ["run_scenario_b()", "evaluate_alert_transition()"],
                "object_steps": [
                    {
                        "kind": "state",
                        "label": "STRICT BOUNDARY • $69.99 vs $70.00",
                        "expr": "is_below = price < threshold  # strictly below",
                        "note": "$69.99 is BELOW (alert); $70.00 exactly is AT_OR_ABOVE (no alert).",
                        "active": True,
                    },
                    {
                        "kind": "return",
                        "label": "[RETURN] (next_state, alert_type)",
                        "expr": "('BELOW', 'CROSSING_BELOW') -> ('BELOW', None) -> ('AT_OR_ABOVE', 'RECOVERY')",
                        "note": "Only crossing transitions fire events in crossing_with_recovery mode.",
                    },
                ],
                "takeaway": "Pure functions like evaluate_alert_transition() let unit tests verify every boundary edge case without running a browser.",
            },
        ),
        Beat(
            beat_id="s6_decimal_guard",
            section="6. The Three Scenarios",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Money Math & NaN Protection: Inside price_parser.py",
            layout="vscode_trace",
            narration=(
                "Lines 57 to 70 of price_parser.py show why financial comparisons use Python's Decimal instead of floats, and why bad strings like NaN fail loudly before reaching Scenario B."
            ),
            payload={
                "subtitle": "Exact base-10 arithmetic + strict regex prevent false buy/sell decisions",
                "active_tree_item": "scraper.py",
                "file": "src/stock_market_automation/price_parser.py",
                "start_line": 45,
                "end_line": 70,
                "highlight_lines": [57, 58, 62, 66, 67, 69],
                "warn_lines": [58, 67],
                "exec_line": 62,
                "call_stack": ["StockMarketScraper", "parse_price()"],
                "object_steps": [
                    {
                        "kind": "call",
                        "label": "GUARD • Reject Garbage Text",
                        "expr": "_VALID_NUMBER_RE rejects 'NaN', '', '0.28 0.41%'",
                        "note": "Remember the challenge page bug when counter < 32? Regex stops 'NaN' immediately via PriceParseError.",
                    },
                    {
                        "kind": "return",
                        "label": "EXACT MONEY • Decimal",
                        "expr": "ParsedPrice(amount=Decimal('69.99'), currency='USD')",
                        "note": "Plain floats can distort decimals in binary (0.1 + 0.2 != 0.3). Decimal guarantees exact cents.",
                        "active": True,
                    },
                ],
                "takeaway": "Validating external webpage text at the boundary keeps corrupt strings out of business logic and Excel.",
            },
        ),
        # ===================================================================
        # SECTION 7: Live Runtime Demo (--dry-run) & Real Excel Output (~1:30)
        # ===================================================================
        Beat(
            beat_id="s7_dry_run_concept",
            section="7. Runtime Demo & Excel",
            level="LEVEL 3 • SENIOR DESIGN",
            title="How --dry-run Tests the Entire Engine Safely Offline",
            layout="vscode_trace",
            narration=(
                "Notice lines 300 to 301 of main.py again. When you pass --dry-run, main swaps real Playwright classes for lightweight _DryRunSession and _DryRunScraper fakes."
            ),
            payload={
                "subtitle": "Deterministic offline verification of wiring, rules, alerts, logging, and Excel saves",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 285,
                "end_line": 304,
                "highlight_lines": [285, 300, 301],
                "exec_line": 301,
                "call_stack": ["main(dry_run=True)", "run_scenarios()"],
                "object_steps": [
                    {
                        "kind": "create",
                        "label": "SEAM • Zero Browser Overhead",
                        "expr": "session_cls = _DryRunSession",
                        "note": "Avoids network flakiness and runs Scenarios A, C, and B plus real Excel writes in under one second.",
                        "active": True,
                    },
                    {
                        "kind": "create",
                        "label": "SEAM • Synthetic Ticks",
                        "expr": "scraper = _DryRunScraper()",
                        "note": "Feeds realistic downward price ticks (including Exenon crossing below $70) through real scenario functions!",
                    },
                ],
                "takeaway": "A fast dry-run lets you verify code changes safely before touching real sites or notifications.",
            },
        ),
        Beat(
            beat_id="s7_demo_terminal",
            section="7. Runtime Demo & Excel",
            level="RUNTIME DEMO",
            title="Running --scenario all --dry-run: Live Log Output",
            layout="terminal_excel",
            narration=(
                "Watch what prints when we run --scenario all --dry-run: one RunID guides Scenario A's nine readings, Scenario C's three comparisons, and Scenario B's two crossing alerts."
            ),
            payload={
                "subtitle": "Actual terminal output recorded from running the repository offline demo",
                "term_badge": "DRY-RUN OUTPUT",
                "terminal_cmd": r".\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --dry-run",
                "terminal_lines": [
                    "[ALERT:CROSSING_BELOW] WEX Academy Inc. — Price dropped to $47.00 (strictly below $70.00).",
                    "[ALERT:CROSSING_BELOW] Exenon UI  Pharma. — Price dropped to $67.00 (strictly below $70.00).",
                    "2026-12-16T04:35:17+0530 | INFO    | run-20261216T043517-cfd17c | Run started (scenario=all, dry_run=True)",
                    "2026-12-16T04:35:17+0530 | INFO    | run-20261216T043517-cfd17c | Starting Scenario A (readings=3)...",
                    "2026-12-16T04:35:18+0530 | INFO    | run-20261216T043517-cfd17c | Scenario A complete: ok=9 failed=0",
                    "2026-12-16T04:35:18+0530 | INFO    | run-20261216T043517-cfd17c | Starting Scenario C (scope=latest_valid_per_company)...",
                    "2026-12-16T04:35:18+0530 | INFO    | run-20261216T043517-cfd17c | Scenario C complete: matched=3 unmatched=0 errors=0",
                    "2026-12-16T04:35:18+0530 | INFO    | run-20261216T043517-cfd17c | Starting Scenario B (scope=all_discovered, max_cycles=3)...",
                    "2026-12-16T04:35:18+0530 | WARNING | run-20261216T043517-cfd17c | [ALERT:CROSSING_BELOW] WEX dropped to $47.00",
                    "2026-12-16T04:35:18+0530 | WARNING | run-20261216T043517-cfd17c | [ALERT:CROSSING_BELOW] Exenon dropped to $67.00",
                    "2026-12-16T04:35:18+0530 | INFO    | run-20261216T043517-cfd17c | Scenario B complete: cycles=3 alerts=2 ok=9 failed=0",
                    "2026-12-16T04:35:19+0530 | INFO    | run-20261216T043517-cfd17c | Saved RunSummary (status=SUCCESS).",
                ],
                "terminal_hi": [3, 4, 6, 11],
                "terminal_warn": [8, 9],
                "workbook_name": "Offline Run Telemetry (dry_run)",
                "sheets": ["RunOverview", "PriceReadings", "Alerts", "Decisions"],
                "active_sheet": "RunOverview",
                "table_headers": ["Stage", "Count / Outcome", "Shared RunID"],
                "table_rows": [
                    ["Scenario A", "9 OK readings / 0 failed", "run-20261216T043517-cfd17c"],
                    ["Scenario C", "3 matched decisions / 0 errors", "run-20261216T043517-cfd17c"],
                    ["Scenario B", "3 cycles / 2 CROSSING_BELOW alerts", "run-20261216T043517-cfd17c"],
                    ["RunSummary", "OverallStatus = SUCCESS (exit 0)", "run-20261216T043517-cfd17c"],
                ],
                "excel_note": "Notice execution took under 2 seconds offline because sleep_fn was cleanly overridden to zero-wait in dry-run.",
            },
        ),
        Beat(
            beat_id="s7_excel_readings",
            section="7. Runtime Demo & Excel",
            level="RUNTIME DEMO",
            title="Inside Real Excel Results — Tab 1: PriceReadings",
            layout="terminal_excel",
            narration=(
                "Now let's inspect real rows from our live headless run in data/output/stock_market_results.xlsx. First, PriceReadings records every tick with Currency and Status."
            ),
            payload={
                "subtitle": "Real live rows captured by run-20261216T040044-d58f4f",
                "term_badge": "LIVE CHROME RUN",
                "terminal_cmd": r".\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --headless",
                "terminal_lines": [
                    "Live end-to-end verification run against https://rpachallenge.com",
                    "Run ID        : run-20261216T040044-d58f4f",
                    "Browser Mode  : Chromium headless=True",
                    "Scenario A    : 3 companies x 3 readings = 9 rows",
                    "Reading #1    : Exenon UI  Pharma. = 77.35 USD",
                    "Reading #2    : Exenon UI  Pharma. = 76.90 USD (+3s tick)",
                    "Reading #3    : Exenon UI  Pharma. = 76.25 USD (+3s tick)",
                    "Result        : All 9 Scenario A rows saved immediately after capture.",
                ],
                "terminal_hi": [1, 4, 5, 6],
                "sheets": ["PriceReadings", "Alerts", "Decisions", "RunSummary"],
                "active_sheet": "PriceReadings",
                "table_headers": ["Scenario", "Company", "No", "Price", "PageLastUpdated", "Status"],
                "table_rows": [
                    ["A", "Exenon UI  Pharma.", "1", "77.35", "Dec 16, 2026 4:00:49 AM EST", "OK"],
                    ["A", "Exenon UI  Pharma.", "2", "76.9", "Dec 16, 2026 4:00:52 AM EST", "OK"],
                    ["A", "Exenon UI  Pharma.", "3", "76.25", "Dec 16, 2026 4:00:55 AM EST", "OK"],
                ],
                "excel_note": "Both Scenario A and Scenario B append timestamped price observations cleanly to PriceReadings.",
            },
        ),
        Beat(
            beat_id="s7_excel_decisions",
            section="7. Runtime Demo & Excel",
            level="RUNTIME DEMO",
            title="Inside Real Excel Results — Tab 3: Decisions (Scenario C)",
            layout="terminal_excel",
            narration=(
                "Next, the Decisions tab shows Scenario C comparing Scenario A's latest prices against ExpectedPrices: Exenon at 76.25 vs 75 became SELL, while Wex and Exxon became BUY."
            ),
            payload={
                "subtitle": "Notice exact Decimal Difference and percentage calculations stored automatically",
                "term_badge": "SCENARIO C",
                "terminal_cmd": r"Joined ExpectedPrices via normalized names",
                "terminal_lines": [
                    "Exenon UI  Pharma. -> key 'exenon ui pharma' -> Expected: $75.00",
                    "  Actual $76.25 > $75.00 (+1.25 / +1.67%) => SELL",
                    "WEX Academy Inc.   -> key 'wex academy inc'  -> Expected: $50.00",
                    "  Actual $45.45 < $50.00 (-4.55 / -9.10%) => BUY",
                    "Exxon RPA Corp.    -> key 'exxon rpa corp'   -> Expected: $80.00",
                    "  Actual $79.25 < $80.00 (-0.75 / -0.94%) => BUY",
                ],
                "terminal_hi": [1, 3, 5],
                "sheets": ["PriceReadings", "Alerts", "Decisions", "RunSummary"],
                "active_sheet": "Decisions",
                "table_headers": ["Company", "Actual", "Expected", "Diff", "Diff%", "Decision", "Status"],
                "table_rows": [
                    ["Exenon UI  Pharma.", "76.25", "75", "1.25", "1.67", "SELL", "OK"],
                    ["WEX Academy Inc.", "45.45", "50", "-4.55", "-9.1", "BUY", "OK"],
                    ["Exxon RPA Corp.", "79.25", "80", "-0.75", "-0.94", "BUY", "OK"],
                ],
                "excel_note": "Original website spelling ('Exenon UI  Pharma.') is preserved in Decisions while normalized keys perform the matching.",
            },
        ),
        Beat(
            beat_id="s7_excel_alerts",
            section="7. Runtime Demo & Excel",
            level="RUNTIME DEMO",
            title="Inside Real Excel Results — Tab 2 (Alerts) & Tab 4 (RunSummary)",
            layout="terminal_excel",
            narration=(
                "Across three live 30-second Scenario B cycles, all three companies crossed below seventy dollars once each, producing three CROSSING_BELOW rows and a SUCCESS RunSummary."
            ),
            payload={
                "subtitle": "Nine live Scenario B readings triggered exactly 3 non-repeating crossing alerts",
                "term_badge": "SCENARIO B + SUMMARY",
                "terminal_cmd": r"Alerts triggered during live 3-cycle monitoring",
                "terminal_lines": [
                    "Cycle 1: WEX dropped to $45.90   -> [ALERT:CROSSING_BELOW]",
                    "Cycle 2: WEX stayed below ($42)   -> Suppressed cleanly (no spam)",
                    "Cycle 3: Exenon crossed to $65.25 -> [ALERT:CROSSING_BELOW]",
                    "Cycle 3: Exxon crossed to $69.35  -> [ALERT:CROSSING_BELOW]",
                    "--- Final RunSummary (run-20261216T040044-d58f4f) ---",
                    "Companies=3 | Succeeded=18 | Failed=0 | Alerts=3 | Decisions=3 | SUCCESS",
                ],
                "terminal_warn": [0, 2, 3],
                "terminal_hi": [5],
                "sheets": ["PriceReadings", "Alerts", "Decisions", "RunSummary"],
                "active_sheet": "Alerts",
                "table_headers": ["Company", "Price", "Threshold", "AlertType", "DeliveryStatus"],
                "table_rows": [
                    ["WEX Academy Inc.", "45.9", "70", "CROSSING_BELOW", "LOCAL_LOGGED"],
                    ["Exenon UI  Pharma.", "65.25", "70", "CROSSING_BELOW", "LOCAL_LOGGED"],
                    ["Exxon RPA Corp.", "69.35", "70", "CROSSING_BELOW", "LOCAL_LOGGED"],
                ],
                "excel_note": "RunSummary tab logs: Scenario='all', CompaniesFound=3, ReadingsSucceeded=18, AlertsTriggered=3, DecisionsCreated=3, OverallStatus='SUCCESS'.",
            },
        ),
        Beat(
            beat_id="s7_crash_safe",
            section="7. Runtime Demo & Excel",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Why Incremental Excel Saves Protect Against Crashes & File Locks",
            layout="hero_cards",
            narration=(
                "Why save after every single reading instead of holding rows in memory until the end? Because if your laptop reboots during cycle three, earlier rows stay safe."
            ),
            payload={
                "subtitle": "Production persistence handles crashes and locked files explicitly",
                "cards": [
                    {
                        "tag": "CRASH SAFETY",
                        "accent": "green",
                        "title": "Immediate Disk Flush",
                        "body": "Every append_price_reading(), append_alert(), and append_decision() call writes and saves the workbook right away.",
                    },
                    {
                        "tag": "EXCEL LOCK GUARD",
                        "accent": "rose",
                        "title": "Open Workbook Detection",
                        "body": "If Excel is open in the background, Windows raises PermissionError. ExcelResultStore catches it and raises a clear ExcelIOError.",
                    },
                    {
                        "tag": "NO SILENT LOSS",
                        "accent": "amber",
                        "title": "Exit Code 4 Immediately",
                        "body": "main.py never retries a locked file blindly — it tells the user which file to close cleanly and returns exit code 4.",
                    },
                ],
            },
        ),
        # ===================================================================
        # SECTION 8: Senior Perspective, Error Hierarchy & Self-Tracing (~1:35)
        # ===================================================================
        Beat(
            beat_id="s8_exceptions",
            section="8. Senior Engineering Habits",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Custom Exception Hierarchy: Knowing When to Retry vs Abort",
            layout="vscode_trace",
            narration=(
                "Look at all 43 lines of exceptions.py. Instead of catching generic Exception blindly, each failure domain raises its own subclass under StockAutomationError."
            ),
            payload={
                "subtitle": "Typed error categories let main.py respond intelligently to different failures",
                "active_tree_item": "exceptions.py",
                "file": "src/stock_market_automation/exceptions.py",
                "start_line": 14,
                "end_line": 43,
                "highlight_lines": [14, 18, 22, 26, 30, 34, 38],
                "exec_line": 22,
                "call_stack": ["exceptions.py", "main.py error handlers"],
                "object_steps": [
                    {
                        "kind": "pass",
                        "label": "RETRYABLE • Web Glitches",
                        "expr": "NavigationError, SelectorError",
                        "note": "Wi-Fi hiccup or slow page load -> main.py saves a screenshot and retries up to max_retries.",
                        "active": True,
                    },
                    {
                        "kind": "state",
                        "label": "FATAL • Stop Immediately",
                        "expr": "ConfigurationError (exit 2), ExcelIOError (exit 4)",
                        "note": "Bad JSON or an open Excel lock will not heal on retry — abort fast with a clear message.",
                    },
                ],
                "takeaway": "Separating recoverable errors from fatal ones prevents infinite retry loops and wasted minutes.",
            },
        ),
        Beat(
            beat_id="s8_retry_policy",
            section="8. Senior Engineering Habits",
            level="LEVEL 2 • ACTUAL CODE",
            title="Inside main.py's Failure Handlers & Ctrl+C Safety",
            layout="vscode_trace",
            narration=(
                "Lines 393 to 417 of main.py show this policy in code: browser errors capture a PNG and retry, Excel locks exit 4, and Ctrl+C saves an INTERRUPTED summary."
            ),
            payload={
                "subtitle": "Graceful error recovery verified by Stage 2, Stage 4, and Stage 8 tests",
                "active_tree_item": "main.py",
                "file": "src/stock_market_automation/main.py",
                "start_line": 393,
                "end_line": 418,
                "highlight_lines": [393, 395, 402, 405, 406, 410, 411],
                "warn_lines": [402, 405],
                "exec_line": 395,
                "call_stack": ["run_scenarios()", "try/except dispatch"],
                "object_steps": [
                    {
                        "kind": "call",
                        "label": "SNAPSHOT • Line 395",
                        "expr": "session.capture_screenshot(page, label='failure_attempt_1')",
                        "note": "Captures exactly what Chromium saw at the moment a selector or navigation failed.",
                        "active": True,
                    },
                    {
                        "kind": "state",
                        "label": "CTRL+C • Exit Code 130",
                        "expr": "overall_status = 'INTERRUPTED'; break",
                        "note": "Sets stop_event cleanly and breaks to append_run_summary so partial results are still documented.",
                    },
                ],
                "takeaway": "Good automation expects failures, captures visual evidence automatically, and cleans up gracefully.",
            },
        ),
        Beat(
            beat_id="s8_tradeoffs",
            section="8. Senior Engineering Habits",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Senior Trade-Offs: Why This Architecture Fits Today's Scope",
            layout="comparison_or_quiz",
            narration=(
                "An experienced engineer never pretends one architecture is perfect forever. Look at four key design choices, what alternatives exist, and when we would switch."
            ),
            payload={
                "subtitle": "Knowing why NOT to over-engineer is just as important as scaling up later",
                "columns": ["Decision Today", "Alternative", "Why Current Choice Wins Here", "When to Upgrade"],
                "rows": [
                    [
                        "13 Modular Files",
                        "1 large main.py script",
                        "Clean testing, safe edits, easy reading",
                        "Tiny <80 line throwaway script",
                    ],
                    [
                        "Playwright Sync",
                        "Selenium or async asyncio",
                        "Auto-waiting + simple sequential debugging",
                        "50+ simultaneous websites at once",
                    ],
                    [
                        "Decimal Arithmetic",
                        "Standard Python float",
                        "Exact cents for $69.99 < $70.00 thresholds",
                        "Never for exact currency comparisons",
                    ],
                    [
                        "Excel (openpyxl)",
                        "SQLite or PostgreSQL",
                        "Zero server setup; human-readable tabs",
                        "Concurrent multi-user writes or 100k+ rows",
                    ],
                ],
                "note": "Key Lesson: Excel is ideal when business reviewers inspect tabs directly; SQLite/Postgres pays off at higher scale.",
            },
        ),
        Beat(
            beat_id="s8_vscode_skills",
            section="8. Senior Engineering Habits",
            level="LEVEL 2 • ACTUAL CODE",
            title="How to Investigate This Codebase Yourself in VS Code",
            layout="comparison_or_quiz",
            narration=(
                "Whenever you open an unfamiliar function in this repository, use four VS Code tools instead of guessing: Go to Definition, Find References, Breakpoints, and Step Into."
            ),
            payload={
                "subtitle": "Practice these four shortcuts on run_scenarios() in main.py right after this video",
                "columns": ["Shortcut / Tool", "What It Does", "Try It Right Now On..."],
                "rows": [
                    [
                        "F12 (Go to Definition)",
                        "Jumps directly to where a function or class is implemented",
                        "Click 'run_scenario_a' on main.py line 318 -> press F12",
                    ],
                    [
                        "Shift+F12 (Find All References)",
                        "Lists every file calling or passing that symbol",
                        "Click 'ExcelResultStore' -> see main.py, scenarios, tests",
                    ],
                    [
                        "F9 (Toggle Breakpoint) + F5",
                        "Pauses execution mid-run so you can inspect live variables",
                        "Pause on line 329 to inspect latest_valid_by_company",
                    ],
                    [
                        "F10 (Over) vs F11 (Into)",
                        "Step Over runs a call in one jump; Step Into enters its body",
                        "Press F11 on run_scenario_c() to trace inside scenario_c.py",
                    ],
                ],
                "note": "Self-Tracing Habit: Ask 3 questions at every breakpoint — Who created this object? Who else uses it? What does it return?",
            },
        ),
        Beat(
            beat_id="s8_honesty_audit",
            section="8. Senior Engineering Habits",
            level="LEVEL 3 • SENIOR DESIGN",
            title="Engineering Honesty: Verified Code vs Planned Scope",
            layout="hero_cards",
            narration=(
                "Professional documentation always distinguishes working code from deferred features. Everything in Stages 0 to 9 passes locally, while AWS cloud deployment stays intentionally deferred."
            ),
            payload={
                "subtitle": "Transparency check verified directly against tests and source code",
                "cards": [
                    {
                        "tag": "LIVE & VERIFIED",
                        "accent": "green",
                        "title": "Stages 0–9 Local Engine",
                        "body": "All 73 tests pass (67 fast offline unit tests + 6 live integration tests). Dry-run and live Chromium end-to-end verified.",
                    },
                    {
                        "tag": "EXPLICIT STUBS",
                        "accent": "amber",
                        "title": "Guarded Email/SNS & Cooldown",
                        "body": "LocalNotifier raises NotificationError if smtp/sns is turned on; VALID_ALERT_MODES parses 'cooldown' while Scenario B supports crossing modes.",
                    },
                    {
                        "tag": "FUTURE STAGE 10",
                        "accent": "purple",
                        "title": "Deferred AWS Deployment",
                        "body": "ECS Fargate / Lambda, EventBridge schedules, S3, and SNS await explicit user deployment approval.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s8_course_roadmap",
            section="8. Senior Engineering Habits",
            level="LEVEL 1 • SIMPLE ENGLISH",
            title="What Comes Next in Your 13-Chapter Learning Path",
            layout="hero_cards",
            narration=(
                "This overview gave you the big picture. Once you review and approve this prototype format, Chapters 2 through 13 will zoom into every single module one by one."
            ),
            payload={
                "subtitle": "Structured chapter progression from folder layout to senior engineering trade-offs",
                "cards": [
                    {
                        "tag": "CH 02 – CH 05",
                        "accent": "blue",
                        "title": "Foundation & Browser",
                        "body": "Folders, Deep Execution Trace, Frozen Configs, Playwright BrowserSession & DOM Discovery.",
                    },
                    {
                        "tag": "CH 06 – CH 09",
                        "accent": "green",
                        "title": "Scraping & Three Scenarios",
                        "body": "Decimal validation, Scenario A intervals, deep dive into Scenario B tabs & state machine, Scenario C joins.",
                    },
                    {
                        "tag": "CH 10 – CH 13",
                        "accent": "purple",
                        "title": "Production Craftsmanship",
                        "body": "Excel persistence, Exceptions & RunIDs, Unit vs Integration testing with mocks, and 11 Trade-offs.",
                    },
                ],
            },
        ),
        # ===================================================================
        # SECTION 9: Chapter Check-In & Review Questions (~0:45)
        # ===================================================================
        Beat(
            beat_id="s9_quiz_intro",
            section="9. Check-In Questions",
            level="CHECK-IN",
            title="Test Yourself Before Moving to Chapter 02",
            layout="comparison_or_quiz",
            narration=(
                "Pause the video here and try answering these four check-in questions in your own words before checking Instructor Notes in course_outline.md."
            ),
            payload={
                "banner": "Do NOT skip self-testing! Explaining code in your own words reveals exactly which trace steps to revisit in VS Code.",
                "questions": [
                    {
                        "kind": "BASIC UNDERSTANDING",
                        "prompt": "In simple English, what three jobs does this automation perform when you run --scenario all?",
                        "hint": "Hint: Think Collect, Compare, and Monitor.",
                    },
                    {
                        "kind": "CODE LEVEL",
                        "prompt": "Which function in main.py creates the single shared StockMarketScraper and ExcelResultStore before running A, C, and B?",
                        "hint": "Hint: Look between lines 259 and 305 of src/stock_market_automation/main.py.",
                    },
                    {
                        "kind": "DEBUGGING SCENARIO",
                        "prompt": "If you run --scenario all --dry-run, does it open Chrome or connect to rpachallenge.com? Which two helper classes replace the browser?",
                        "hint": "Hint: Check lines 300–301 of main.py.",
                    },
                    {
                        "kind": "ARCHITECTURE DESIGN",
                        "prompt": "Why does the project run Scenario C right after Scenario A (A -> C -> B) instead of running C with no prices?",
                        "hint": "Hint: Notice what Scenario A returns in latest_valid_by_company.",
                    },
                ],
            },
        ),
        Beat(
            beat_id="s9_outro",
            section="9. Check-In Questions",
            level="CHECK-IN",
            title="Hands-On Challenge & Next Steps",
            layout="hero_cards",
            narration=(
                "Your hands-on challenge before Chapter 2: open main.py at line 259, run the dry-run command yourself, "
                "and check your answers inside Section 4 of course_outline.md. Thanks for watching!"
            ),
            payload={
                "subtitle": "Phase B Prototype Benchmark Complete — Ready for Your Review",
                "cards": [
                    {
                        "tag": "TRY IT YOURSELF",
                        "accent": "green",
                        "title": "Run Offline Demo Locally",
                        "body": r".\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --dry-run",
                    },
                    {
                        "tag": "CHECK ANSWERS",
                        "accent": "blue",
                        "title": "Instructor Notes",
                        "body": "Answers for all 4 Chapter 01 questions live in learning/video_course/course_outline.md under Section 4.",
                    },
                ],
            },
        ),
    ]
