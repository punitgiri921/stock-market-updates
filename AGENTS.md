# Stock Market Automation — Agent Workspace & Learning Rules

This repository follows the permanent learning, coaching, and stage-gate rules codified in:
- [.agents/rules/learning-coaching-rule.md](.agents/rules/learning-coaching-rule.md)

---

## Core Repository & Git Workflow Rules

### 1. Day-to-Day Development (`main` branch)
- Keep all Python source code, tests, configs (`config/config.json`), state (`learning_state.json`), generator scripts (`scripts/build_learning_tracker.py`), Markdown docs, and the shareable root `index.html` tracker on `main`.
- Because `*.html` (with `!/index.html`) is in `.gitignore` on `main`, `stock_market_learning_tracker.html` and runtime HTML files (`data/output/*.html`) stay strictly on your local machine and are **never** pushed to GitHub.

### 2. Permanent Local Presence & Sync for HTML Learning Trackers
- `index.html` and `stock_market_learning_tracker.html` MUST remain in the project root on local disk so you can open or refresh them in your browser anytime.
- Whenever requirements change, a stage completes, a discovery is made, or a technical question is asked/answered:
  1. Update `learning_state.json`.
  2. Run `.\.venv\Scripts\python.exe scripts/build_learning_tracker.py` to regenerate `stock_market_learning_tracker.html` and `index.html`.
  3. Commit and push `learning_state.json`, `index.html`, and code/docs changes to `origin main` (while `stock_market_learning_tracker.html` and `data/output/*.html` remain ignored).
