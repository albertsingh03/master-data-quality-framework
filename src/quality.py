"""Rule engine, duplicate detection, migration reconciliation and a scorecard."""
import difflib, re
from collections import defaultdict

PARTY_RULES = [
    ("tax_id", "mandatory", lambda v: v not in ("", None)),
    ("tax_id", "format: 11 digits", lambda v: v in ("", None) or re.fullmatch(r"\d{11}", v) is not None),
    ("postcode", "mandatory", lambda v: v not in ("", None)),
    ("postcode", "format: 4 digits", lambda v: v in ("", None) or re.fullmatch(r"\d{4}", v) is not None),
    ("phone", "mandatory", lambda v: v not in ("", None)),
    ("phone", "format: 10 digits starting 04", lambda v: v in ("", None) or re.fullmatch(r"04\d{8}", v) is not None),
]
MATERIAL_RULES = [
    ("unit", "mandatory", lambda v: v not in ("", None)),
    ("unit", "domain", lambda v: v in ("", None) or v in {"KG", "EA", "L", "BOX"}),
    ("group", "domain", lambda v: v in {"FRUIT", "VEG", "DAIRY", "STAPLES", "PACK"}),
    ("shelf_days", "positive", lambda v: isinstance(v, int) and v > 0),
]


def run_rules(rows, rules):
    """Returns {record id: [failed rule labels]}."""
    bad = defaultdict(list)
    for r in rows:
        for field, label, ok in rules:
            if not ok(r.get(field)):
                bad[r["id"]].append(f"{field}: {label}")
    return dict(bad)


def normalise(name):
    s = name.lower().replace("p/l", "pty ltd")
    s = re.sub(r"[^a-z0-9 ]", "", s)
    s = re.sub(r"\b(pty|ltd|inc)\b", "", s)
    return " ".join(sorted(s.split()))          # word order and spacing do not matter


def similarity(a, b):
    return difflib.SequenceMatcher(None, normalise(a), normalise(b)).ratio()


def find_duplicates(rows, threshold=0.9):
    """Block on postcode and first letter so only plausible pairs are compared, then score names.
    Similar names with a different tax id AND phone are treated as different companies.
    Blocking keeps this fast, but a duplicate with a different postcode is missed. That limit is stated in the README."""
    blocks = defaultdict(list)
    for r in rows:
        blocks[(r["postcode"], normalise(r["name"])[:1])].append(r)
    pairs = []
    for grp in blocks.values():
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                a, b = grp[i], grp[j]
                if similarity(a["name"], b["name"]) < threshold:
                    continue
                if a.get("tax_id") and b.get("tax_id") and a["tax_id"] != b["tax_id"] and a.get("phone") != b.get("phone"):
                    continue                      # similar names but different tax id and phone: different companies
                pairs.append(tuple(sorted((a["id"], b["id"]))))
    return sorted(set(pairs))


def score_pairs(found, truth_pairs):
    t = {tuple(sorted(p)) for p in truth_pairs}
    f = set(found)
    tp = len(t & f)
    return {"precision": tp / len(f) if f else 1.0, "recall": tp / len(t) if t else 1.0, "found": len(f), "planted": len(t)}


def reconcile(source, target, key="id", money="open_balance"):
    """Source-to-target control: record counts, control total, and record-level differences."""
    s = {r[key]: r for r in source}
    t = {r[key]: r for r in target}
    missing = sorted(set(s) - set(t))
    extra = sorted(set(t) - set(s))
    changed = sorted(k for k in set(s) & set(t) if s[k] != t[k])
    return {"source_count": len(s), "target_count": len(t), "missing_in_target": missing, "unexpected_in_target": extra,
            "changed": changed, "control_total_diff": round(sum(r.get(money, 0) for r in target) - sum(r.get(money, 0) for r in source), 2)}


def scorecard(rows, rules, dup_pairs=()):
    n = len(rows)
    bad = run_rules(rows, rules)
    mandatory = [r for r in rules if r[1] == "mandatory"]
    complete = sum(1 for r in rows if all(ok(r.get(f)) for f, _, ok in mandatory))
    dup_ids = {b for _, b in dup_pairs}
    return {"records": n, "completeness": complete / n, "validity": 1 - len(bad) / n, "uniqueness": 1 - len(dup_ids) / n}
