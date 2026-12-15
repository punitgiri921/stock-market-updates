# Video Script 02: Folder Structure & Project Organization

**Target Length:** 8 minutes  
**Modules & Files Covered:** Project root, `src/`, `tests/`, `config/`, `data/`, `docs/`, `scripts/`, `pyproject.toml`, `requirements.txt`, `.gitignore`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why It Matters:** Beginners often drop `bot.py`, `results.xlsx`, `.env`, and tests into one messy folder—causing accidental secret leaks to GitHub and broken imports.
2. **Simple Explanation (Level 1):** Think of the project root like a tidy kitchen: recipes (`config/`), appliances (`src/`), inspection tests (`tests/`), pantry ingredients (`data/input/`), cooked dishes (`data/output/`), and manuals (`docs/`).
3. **Code & Config Inspection (Level 2):**
   - `pyproject.toml` lines 11–19: `[tool.setuptools.packages.find] where = ["src"]` and `[tool.pytest.ini_options] pythonpath = ["src"]`.
   - `requirements.txt`: pinned `playwright==1.49.1`, `openpyxl==3.1.5`, `pytest==8.3.4`, `python-dotenv==1.0.1`.
   - `.gitignore`: excludes `.venv/`, `.env`, `*.html`, `logs/*.log`, `screenshots/*.png`, `data/output/*.xlsx`.
   - Contrast `config/expected_prices.xlsx` (active editable input) vs `data/input/expected_prices_template.xlsx` (clean template backup).
4. **Runtime Demonstration:** Show `git status --short` ignoring `data/output/stock_market_results.xlsx` and `index.html`, then run `.\.venv\Scripts\pytest.exe --collect-only -q`.
5. **Alternatives, Trade-offs & What Could Go Wrong (Level 3):** Flat layout vs `src/` layout (flat layout accidentally imports from CWD during tests). Removing `pythonpath = ["src"]` breaks `pytest` imports unless editable install is present.

## Review Questions
See [course_outline.md](../course_outline.md#chapter-02--folder-structure).
