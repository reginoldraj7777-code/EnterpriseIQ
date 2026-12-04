# Executed E1 evidence — SYNTHETIC

These files are copied from actual locally executed outputs, not illustrative expected results. `pytest.xml` is written directly by pytest. `verification.json` is written by `scripts/verify_e1.py`. `scripts/capture_evidence.py` checks success statuses, copies quality/KPI/manifests, and creates the environment/file-hash summary.

| File | Inspect for |
|---|---|
| execution_summary.json | Actual environment, 52 tests after audit, 24 dirty cases, 1,387 records / 10 tables, implementation hashes |
| pytest.xml | Testcase names, counts, failures/errors/skips, actual durations |
| verification.json | Two fresh-run comparisons and expected/observed codes for each corruption |
| data_quality.json / .md | Input/accepted counts, quality status and source hashes |
| kpis.json / .md | Five mandatory synthetic KPIs and exact source/SQL reconciliation |
| run_manifest.json | Fixed config, loaded counts, source and canonical logical DB hashes |

Regenerate from the project root after the Windows setup:

```powershell
.\.venv\Scripts\python.exe -m enterpriseiq run --output artifacts/e1
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/evidence/pytest.xml
.\.venv\Scripts\python.exe scripts/verify_e1.py --output artifacts/verification
.\.venv\Scripts\python.exe scripts/capture_evidence.py
```

Large source extracts, databases and detailed dirty-case reports are deliberately regenerable under Git-ignored `artifacts/`. Their hashes and outcomes are preserved here. Execution timestamps describe this local run; they do not certify CI, a remote deployment, real company data, future tests or production performance.

Independent audit evidence: `audit-pytest.xml` is the passing 52-test run. `audit-before-fix.xml` deliberately records the single reproduced regression failure before its fix; it is historical evidence, not the final suite status. `e1-original-pytest.xml` preserves the initial 51-test result. `audit-results.json` contains independently calculated CSV KPIs, source/database row comparison, byte comparisons and a self-excluding file inventory. `first-commit-files.txt` lists recommended first-commit files; nothing was staged.
