# Aqyl Agent

English version | [Русская версия](README.ru.md)

**A spreadsheet agent that proves it did not break anything.** Track: Everyday.

## Who it is for and what problem it solves
**User:** a school secretary or deputy head, a tutoring centre or any office worker who maintains "dirty" lists of students, customers or payments.

**Problem:** lists are collected from many sources: duplicates with typos, phone numbers in six formats (`8 (701) 555-12-34`, `+77015551234`, ...), names in different case with extra spaces. Cleaning this by hand in Excel takes 2-3 hours and nobody can guarantee that nothing was lost or damaged. A generic chatbot ("clean my table") is worse: it can silently change things it should not.

**What Aqyl Agent gives:** you write the task in one sentence in Russian or Kazakh. The agent shows a plan and **every change with a reason**, waits for you to press **Apply**, then **verifies itself independently** and produces a clean XLSX and an audit report.

## What is implemented
- Three tools written as code, not as model guesses: `fix_phones`, `fix_names`, `find_duplicates` (`aqyl/tools.py`).
- Planner: the sentence becomes a list of tools. With an Anthropic API key, Claude plans through tool use. Without a key a **basic mode** (keyword matching) is used and is labelled as such in the UI. The model only picks tool names: it never sees or edits the data, and an invented tool name is rejected.
- Preview: a table "row, column, before, after, reason". Nothing changes until **Apply** is pressed.
- **Independent verification** (`aqyl/verify.py`): reads the finished XLSX from disk and does not reuse the tools' code. It checks the row count (before, removed, after), that no cell outside the change list was modified, that every change was applied exactly, and how many errors there were before and after.
- Values that cannot be fixed safely (too-short phone numbers) are **not guessed**; they are listed in the report as "needs a human".
- UI in Russian and Kazakh. Input errors handled: not an .xlsx, corrupt file, empty file, empty request, unrecognised request, columns not found (manual selection), column that does not look like phones.

## How to run (tested with Python 3.13; Python 3.10+ required)
**Windows (PowerShell):**
```powershell
git clone <repository url>
cd <repository>\everyday\aqyl-agent
py -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
**macOS / Linux:**
```bash
git clone <repository url>
cd <repository>/everyday/aqyl-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Open http://localhost:8501. **No API key is needed**: without one the basic mode works. To let Claude plan the steps, copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY=...`. To check a real Claude call: `python check_claude.py`.

## How to check the main scenario (2 minutes)
1. Click the sample button **«Или взять пример: грязный список учеников»** ("Or use the sample: dirty student list"; `sample/dirty_students.xlsx`, 315 rows). The interface is in Russian by default; switch to Kazakh in the sidebar.
2. Type `найди дубликаты, исправь телефоны и ФИО` (or in Kazakh `қайталанатын жолдарды тап, телефондарды түзет`) and click **«Составить план»** ("Make a plan").
3. Review the changes and click **«Применить»** ("Apply").
4. Expected verification result: **«Всё сходится»** ("Everything matches"), rows 315 to 280 (35 duplicates removed), 0 name errors and 0 duplicates left, and 8 phone errors left. Those 8 are broken numbers that the agent deliberately does not touch; they appear in the audit report.
5. Download `clean.xlsx` and `audit_report.md`.

Automated tests: `python -m pytest -q tests` (29 tests). The ground truth is in `sample/ground_truth.json`, and the data can be regenerated with `python make_sample.py`. The tests compare the result with the ground truth: 35 of 35 duplicates found with no false positives, phones and names match. There are tests proving that the verifier **catches** tampering and a lost row, plus an end-to-end UI test in both languages.

## Technologies and third-party components
Python, pandas (BSD-3), openpyxl (MIT), Streamlit (Apache-2.0), Anthropic Python SDK (MIT), python-dotenv (BSD-3), pytest (MIT). Model: Claude (`claude-sonnet-5-5`, configurable through `AQYL_MODEL`). All project code was written during the hackathon.

## How Claude Code was used
Details with concrete examples: [docs/CLAUDE_CODE_LOG.md](docs/CLAUDE_CODE_LOG.md). In short: Claude Code wrote the scaffold, tools, planner, verifier and tests; we checked the results against the ground truth and the tests, and fixed what was wrong (for example: row numbers shifted when the sheet had blank rows, an unnamed data column was dropped, the verification block was not translated into Kazakh, a deprecated Streamlit parameter).
- **Claude inside the product:** it selects tools from a Russian or Kazakh sentence via tool use. Execution and verification stay in code. The tested path with a real API key is checked manually with `check_claude.py`; the automated tests use a fake client.

## Limitations (honest)
- One table type: a list with name and phone columns. XLSX only, the first sheet is read. Cell styling (colours, column widths) is not preserved in the clean file, only values. Blank rows are kept, so row numbers in the report match Excel.
- Phone numbers are treated as Kazakhstan/Russia style (+7, 10 digits).
- A duplicate means the same valid phone and a name at least 90% similar (a typo is allowed). The same name with a different phone is not removed.
- The real Claude call is replaced by a fake client in automated tests and checked manually with `check_claude.py`.
