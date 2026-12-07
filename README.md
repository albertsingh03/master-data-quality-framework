# Master Data Quality Framework

How clean is the customer, vendor and material data, and did the migration to a new system lose or change anything? Rule-based validation, duplicate detection and source-to-target reconciliation, scored against defects planted in invented data.

All data is generated (`src/gen.py`, fixed seed). No real company, tax number or system is represented. Because every defect is planted and recorded, the checks can be scored for precision and recall instead of just reported.

## The business problem

Bad master data spreads into every report and process: duplicate customers split a credit limit, a missing tax ID blocks payment, a wrong unit of measure corrupts stock. A system migration adds a second risk, since records can be dropped or altered in the load. Teams need to know which records fail which rule, which are probable duplicates, and whether the new system matches the old.

## Approach

- **Rules** (`src/quality.py`): declared as field, label and test. Mandatory fields, format (tax ID, postcode, phone), allowed values (unit, group), positive shelf life. Output lists each failed rule per record.
- **Duplicates.** Names are normalised (case, spacing, "Pty Ltd" vs "P/L", word order), records are grouped by postcode and first letter to avoid comparing every pair, then scored with a string-similarity ratio. Similar names with different tax ID and phone are treated as different companies.
- **Reconciliation.** Compares source and target by record ID: counts, records missing or unexpected in the target, records whose values changed, and a control total (open balances).
- **Scorecard.** Completeness, validity and uniqueness per entity.

## Run it

Python 3.9+, standard library only.

```
python3 run.py                                 # prints results, writes output/report.html
python3 -B -m unittest discover -s tests -q    # 14 tests
```

## What the sample run shows

- 1,560 customer, 624 vendor and 800 material records, each with about 3% missing and 3% badly formatted values planted.
- The rules catch every planted missing or malformed value and flag nothing else (tested both ways).
- Duplicate detection on customers: 64 pairs found against 60 planted, precision about 86% and recall about 92%. Without the tax ID and phone check, precision was about 21%, because many invented companies share similar names. That comparison is the reason the check exists.
- Reconciliation finds all 6 records dropped and all 8 records altered in the simulated load, and shows the open-balance control total off by about $177k.

These figures describe invented data and show the method only.

## Limits

- Planted defects are simpler than real ones; real data has far messier names, addresses and history.
- Blocking by postcode misses a duplicate whose postcode is missing or different, which accounts for the missed pairs.
- The similarity threshold (0.9) is a judgment call. Lowering it finds more duplicates and more false matches.
- Rules are examples, not a full governance standard. No remediation or approval workflow is included.
