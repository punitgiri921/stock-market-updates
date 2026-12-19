# Stock Market Automation — Architecture & Execution Flow

> **Single-Source Living Document:** All architecture, execution flow, and requirement-change updates are tracked in this file (`docs/architecture_and_flow.md`).  
> **Implementation Status:** Stage 0 (Discovery & Requirements) and Stage 1 (Environment & Config Scaffold) are implemented; Stages 2–9 (Browser, Scraper, Excel I/O, Scenarios A/B/C, Orchestration, Tests) are planned as shown below; Stage 10 (AWS) is deferred until local acceptance.

![Stock Market Automation — Visual Guide to Scenarios A, B & C](./scenarios_visual_guide.png)

> **Non-Technical Overview Diagram:** Need to explain how this automation works to someone without coding background? Open [non_technical_flow.png](../learning/video_course/diagrams/non_technical_flow.png):
> ![How Stock Market Automation Works — Simple Guide for Non-Technical Readers](../learning/video_course/diagrams/non_technical_flow.png)

---

## 1. Overall System Architecture

```mermaid
flowchart TB
    subgraph Inputs["Configuration and Inputs"]
        CFG["config/config.json (Stage 1: Implemented)"]
        ENV[".env (Optional Stage 10 / SMTP Secrets)"]
        EXP["config/expected_prices.xlsx (Stage 4: ExpectedPrices)"]
    end

    subgraph Core["Orchestration and Core (src/stock_market_automation)"]
        CLI["main.py (CLI & RunID Orchestrator)"]
        CFGL["config_loader.py (Validation & Decimal Rules)"]
        EXC["exceptions.py (Typed Error Hierarchy)"]
        LOG["logger.py (Rotating File & Console Logs)"]
    end

    subgraph Web["Target Site (rpachallenge.com)"]
        PAGE["RPA Stock Market Page"]
        DOM["DOM: select#country, input[type=image], #result, #cnt, #CurDate"]
        TIMER["Client JS: 3s setInterval (-0.65 / -0.45)"]
        PAGE --- DOM
        PAGE --- TIMER
    end

    subgraph Scraping["Shared Browser & Scraping Layer (Stages 2-3)"]
        BRW["browser.py (Playwright Chromium Lifecycle)"]
        INSP["page_inspector.py (--inspect Diagnostics)"]
        SCR["scraper.py (Dynamic Options, Select, Wait, Read)"]
        PAR["price_parser.py (Decimal Validation & Name Normalization)"]
    end

    subgraph Rules["Scenario Engines (Stages 5-7)"]
        SA["scenario_a.py (Parallel Round-Robin Readings, Max 5 Tabs + 30s Stale Watch)"]
        SC["scenario_c.py (Expected Price Join + Auto-Register Unmatched)"]
        SB["scenario_b.py (Multi-Tab 30s Poll + Per-Company Crossing/Recovery)"]
    end

    subgraph Outputs["Local Persistence & Alerts (Stages 4, 6, 8)"]
        XLS["excel_handler.py (Safe Append & Lock Handling)"]
        WB["data/output/stock_market_results.xlsx (PriceReadings, Alerts, Decisions, RunSummary)"]
        NOTIF["notification.py (Local Log/Console; SMTP/SNS Disabled by Default)"]
        SHOT["screenshots/ (Failure & Inspection Evidence)"]
    end

    subgraph AWS["Optional Stage 10 AWS Target (After Local Acceptance)"]
        AWSC["ECS Fargate / Lambda Container + EventBridge"]
        AWSS["S3 Output / Showcase URL + CloudWatch + SNS"]
    end

    CFG --> CFGL
    EXP --> XLS
    CLI --> CFGL
    CLI --> LOG
    CLI --> BRW
    BRW --> INSP
    BRW --> SCR
    SCR <--> DOM
    SCR --> PAR
    PAR --> SA
    PAR --> SC
    PAR --> SB
    CLI --> SA
    CLI --> SC
    CLI --> SB
    SA --> XLS
    SC --> XLS
    SB --> XLS
    SB --> NOTIF
    XLS --> WB
    BRW -. "On Error / Inspect" .-> SHOT
    ENV -. "Stage 10 Only" .-> NOTIF
    WB -. "Stage 10 Sync" .-> AWSS
    CLI -. "Stage 10 Container" .-> AWSC
```

---

## 2. Actual Execution Flow (`--scenario all`: `A -> C -> B`)

```mermaid
flowchart TD
    START(["Start CLI: python -m stock_market_automation.main"]) --> LOAD["Load & Validate config/config.json + Generate RunID"]
    LOAD --> VALID{"Valid Config?"}
    VALID -- "No" --> ERR_CFG["Raise ConfigurationError & Exit (Code 2)"]
    VALID -- "Yes" --> MODE{"CLI Mode?"}

    MODE -- "--check-config" --> DONE_CFG(["Print Config Summary & Exit 0"])
    MODE -- "--inspect" --> LAUNCH_I["Launch Playwright Chromium -> Open URL -> Print Controls & Save Screenshot"] --> CLOSE_B

    MODE -- "--scenario A / B / C / all" --> LAUNCH["Launch Playwright Chromium & Open Challenge URL"]
    LAUNCH --> DISC["Discover Companies Dynamically from select#country (Skip value='None')"]
    DISC --> RUN_A{"Run Scenario A?"}

    %% Scenario A
    RUN_A -- "Yes" --> BATCH_A["Batch Discovered Companies in Groups of max_parallel_tabs (Default: 5)"]
    BATCH_A --> TABS_A["Open Parallel Tabs for Batch & Select Companies Together"]
    TABS_A --> READ_LOOP["For Each Round 1..3: Read All Tabs in Batch -> Save Rows -> Shared 4s Wait"]
    READ_LOOP --> STALE{"#CurDate or #cnt Changed Within 30s?"}
    STALE -- "No" --> FLAG_STALE["Record Status = STALE_DATA (Isolated to That Tab)"]
    STALE -- "Yes" --> PARSE_A["Parse #cnt as Decimal & Capture #CurDate + CapturedAt"]
    FLAG_STALE --> SAVE_A["Append Row to PriceReadings & Save Workbook"]
    PARSE_A --> SAVE_A
    SAVE_A --> MORE_R{"More Rounds or Batches?"}
    MORE_R -- "Yes" --> READ_LOOP
    MORE_R -- "No" --> CLOSE_A["Close Extra Batch Tabs Cleanly"] --> RUN_C{"Run Scenario C?"}
    RUN_A -- "No" --> RUN_C

    %% Scenario C
    RUN_C -- "Yes" --> LOAD_EXP["Load ExpectedPrices from config/expected_prices.xlsx"]
    LOAD_EXP --> LATEST["Get Latest Valid Price per Company (From Run or Fresh Scrape)"]
    LATEST --> MATCH{"Normalized Company Key Found & Active in ExpectedPrices?"}
    MATCH -- "No" --> UNMATCHED["Record Status = UNMATCHED (No Guessed Decision)"]
    UNMATCHED --> AUTOREG{"auto_register_unmatched Enabled?"}
    AUTOREG -- "Yes (New Company)" --> REG_ROW["Append Placeholder Row to ExpectedPrices (ExpectedPrice=Blank, Active=FALSE)"]
    AUTOREG -- "No / Already Listed" --> SAVE_C
    REG_ROW --> SAVE_C
    MATCH -- "Yes" --> COMP{"Compare actual vs expected (Decimal)"}
    COMP -- "actual < expected" --> BUY["Decision = BUY"]
    COMP -- "actual > expected" --> SELL["Decision = SELL"]
    COMP -- "actual == expected" --> HOLD["Decision = HOLD"]
    BUY --> SAVE_C
    SELL --> SAVE_C
    HOLD --> SAVE_C
    SAVE_C --> RUN_B{"Run Scenario B?"}
    RUN_C -- "No" --> RUN_B

    %% Scenario B
    RUN_B -- "Yes" --> TARGETS_B["Resolve Monitored Companies (all_discovered or configured_list + Threshold Map)"]
    TARGETS_B --> TABS_B["Open Dedicated Browser Tab per Company & Click Search ONCE (Prevents 3s Counter Reset)"]
    TABS_B --> POLL_B["For Each Monitored Tab: Poll #cnt & #CurDate Every 30s (Do NOT Re-Click Search)"]
    POLL_B --> CHECK_B{"Parsed Decimal < Company Threshold?"}
    CHECK_B -- "Yes & Prev State >= Threshold" --> CROSS["Trigger CROSSING Alert -> Log & Append to Alerts (Company State = BELOW)"]
    CHECK_B -- "Yes & Prev State == BELOW" --> SUPP["Suppress Repeat Alert -> Log Observation Only"]
    CHECK_B -- "No & Prev State == BELOW" --> RECOV["Trigger RECOVERY Event -> Log & Append to Alerts (Company State = AT_OR_ABOVE)"]
    CHECK_B -- "No & Prev State != BELOW" --> NORM_B["Log Normal Observation (Company State = AT_OR_ABOVE)"]
    CROSS --> CYCLE_END{"Reached max_cycles / duration_seconds / Stop?"}
    SUPP --> CYCLE_END
    RECOV --> CYCLE_END
    NORM_B --> CYCLE_END
    CYCLE_END -- "No" --> POLL_B
    CYCLE_END -- "Yes" --> SUMMARY
    RUN_B -- "No" --> SUMMARY

    SUMMARY["Write RunSummary Row to stock_market_results.xlsx"] --> CLOSE_B["Close Browser Context & Browser Cleanly (finally)"]
    CLOSE_B --> END(["Exit Process"])
```

---

## 3. How New Companies Are Handled Automatically

| Scenario / Component | Automatic Behavior When a New Company Appears in `select#country` | Action Required? |
|---|---|---|
| **Dropdown Discovery** (`scraper.py`) | Dynamically reads all `<option>` tags in `select#country`, ignoring only the placeholder (`value="None"`). | None (automatic). |
| **Scenario A** (`scenario_a.py`) | Automatically batches discovered companies up to `max_parallel_tabs = 5`, opens parallel tabs, collects synchronized Reading 1 -> Reading 2 -> Reading 3 snapshots (4s shared wait & 30s stale watch), and closes extra tabs cleanly. | None (automatic). |
| **Scenario B** (`scenario_b.py`) | Uses dedicated per-company Playwright tabs (so independent 3s JS countdowns never reset each other). When `company_scope = "all_discovered"`, automatically opens a tab for any new company, applies any override in `company_thresholds` (or falls back to `default_threshold: $70.00`), and tracks independent `crossing_with_recovery` state per company. When `company_scope = "configured_list"`, monitors only `companies`. | None in `all_discovered` mode; optional per-company threshold override in `config/config.json`. |
| **Scenario C** (`scenario_c.py`) | Joins by normalized company name against `config/expected_prices.xlsx`. If a new/active price is missing, records `Status = UNMATCHED` in `Decisions` (never guessing `BUY`/`SELL`) **and** when `auto_register_unmatched = true`, automatically appends a disabled placeholder row (`ExpectedPrice` blank, `Currency = USD`, `Active = FALSE`) to `ExpectedPrices` so stakeholders only fill in the price and flip `Active = TRUE`. | Fill in `ExpectedPrice` and set `Active = TRUE` in the auto-created `ExpectedPrices` row. |
| **Malformed / Broken Page Price** | If a new option returns blank, `NaN`, or non-numeric text in `#cnt`, `price_parser.py` raises `PriceParseError`, logs the error row, and continues without crashing. | None (built-in resilience). |

---

## 4. Change Log

| Date | Change Description | Affected Sections |
|---|---|---|
| 2026-12-08 | Initial baseline architecture and `A -> C -> B` execution flow created from Stage 0 discovery and Stage 1 scaffold. | Sections 1, 2, 3 |
| 2026-12-08 | Added automatic multi-company monitoring (per-company tab isolation + `company_scope` + `default_threshold`/`company_thresholds`) in Scenario B and automatic `UNMATCHED` placeholder registration (`auto_register_unmatched`) in Scenario C. | Sections 1, 2, 3 |
| 2026-12-16 | Added plain-English `non_technical_flow.png` visual guide for business/non-technical readers. | Overview Header |
| 2026-12-19 | Upgraded Scenario A to batched parallel multi-tab round-robin (`max_parallel_tabs = 5`) so Reading 1/2/3 run synchronized across companies. | Sections 1, 2, 3 |
