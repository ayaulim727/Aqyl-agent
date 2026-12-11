# How we used Claude Code

[Русская версия](CLAUDE_CODE_LOG.ru.md)

Principle: Claude Code writes, we verify against the ground truth (`sample/ground_truth.json`) and the tests, and we fix what is wrong.

## Case 1. The test data and the ground truth contradicted each other
Claude generated the "dirty" data and the ground truth, but truncated (broken) phone numbers could land in rows that were duplicates. Duplicates are found by phone, so the tool could not detect them while the ground truth said it should. **Fix:** broken numbers are now chosen only among rows that are not part of a duplicate pair (`make_sample.py`).

## Case 2. Sloppy code in the generator
`make_sample.py` called `rng.choice(LAST)` twice in one expression, which silently distorted the logic and the randomness. **Fix:** simplified to one choice and regenerated the data.

## Case 3. Leftover junk in the UI
`app.py` contained a non-existent attribute check (`rep.rows_now if hasattr(...)`). The end-to-end Streamlit test passed, but the code was wrong. **Fix:** replaced with `rep.rows_after`.

## Case 4. Data loss on load (found in the final review)
The loader written by Claude removed blank rows and untitled columns. Testing with realistic files showed two defects: **row numbers in the report were shifted relative to Excel** (a change for row 4 was shown as row 3), and **an untitled column that contained data disappeared from the result**, which contradicts the promise "does not break anything". **Fix:** blank rows stay in place and only completely empty untitled columns are dropped. Three tests were added (`tests/test_loader.py`).

## Case 5. The verification block was not translated into Kazakh
The end-to-end UI test passed, but screenshots showed the "Independent verification" block still in Russian in Kazakh mode. **Fix:** checks now return codes and parameters, the text comes from `aqyl/i18n.py`, and the audit report uses the selected language. A test asserts that no Russian text appears in Kazakh mode.

## Case 6. Deprecated Streamlit parameter
The Streamlit log in a clean install warned that `use_container_width` would be removed after 2025-12-31 (the date had passed). Because `requirements.txt` accepts the latest Streamlit, a fresh install could break the app. **Fix:** switched to `width="stretch"` and raised the minimum version to `streamlit>=1.52`.

## What we verified ourselves
- Results were compared with the ground truth: 35 of 35 duplicates, no false positives, phones and names match.
- The verifier was tested in reverse: tests corrupt the output file (change a cell, delete a row) and the verification must fail.
- A real Claude API call is not made in automated tests (a fake client is used). It is checked manually with `python check_claude.py`.

## What Claude does well that we used
- Understands Russian and Kazakh phrases and maps them to a set of tools (tool use).
- Writes tests together with the code and runs them immediately.
