import sys
sys.path.insert(0, "src")
from pathlib import Path
from gen import build
from quality import *

D = build()
rows = []
for name, data, rules in (("Customers", D["customers"], PARTY_RULES), ("Vendors", D["vendors"], PARTY_RULES), ("Materials", D["materials"], MATERIAL_RULES)):
    pairs = find_duplicates(data) if name != "Materials" else []
    sc = scorecard(data, rules, pairs)
    rows.append((name, sc, pairs))
    print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in sc.items()})
cp = score_pairs(find_duplicates(D["customers"]), D["truth"]["customers"]["duplicates"])
rec = reconcile(D["customers"], D["customers_target"])
print("duplicate detection (customers):", {k: round(v, 3) if isinstance(v, float) else v for k, v in cp.items()})
print("migration:", rec["source_count"], rec["target_count"], len(rec["missing_in_target"]), len(rec["changed"]), rec["control_total_diff"])
tr = "".join(f"<tr><td>{n}</td><td>{s['records']:,}</td><td>{s['completeness']:.1%}</td><td>{s['validity']:.1%}</td><td>{s['uniqueness']:.1%}</td></tr>" for n, s, _ in rows)
Path("output").mkdir(exist_ok=True)
Path("output/report.html").write_text(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Master data quality (synthetic)</title><style>body{{font:15px system-ui;max-width:860px;margin:24px auto;padding:0 16px;color:#1b1f24}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ddd;padding:6px;text-align:left}}.n{{color:#555;font-size:13px}}</style>
<h1>Master data quality scorecard</h1><p class=n>Invented customer, vendor and material records with planted defects.</p>
<table><tr><th>Entity</th><th>Records</th><th>Completeness</th><th>Validity</th><th>Uniqueness</th></tr>{tr}</table>
<h2>Duplicate detection (customers)</h2><p>{cp['found']} pairs found against {cp['planted']} planted: precision {cp['precision']:.0%}, recall {cp['recall']:.0%}.</p>
<h2>Migration reconciliation (customers)</h2><p>Source {rec['source_count']:,} records, target {rec['target_count']:,}. Missing in target: {len(rec['missing_in_target'])}. Changed: {len(rec['changed'])}. Open-balance control total differs by ${rec['control_total_diff']:,.2f}.</p>
<p class=n>Limits: invented data, planted defects are simpler than real ones, rules are examples.</p>""")
