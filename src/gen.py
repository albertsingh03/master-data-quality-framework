"""Invented customer, vendor and material master data with planted defects, plus a 'migrated' copy with planted load errors.
Everything is random and fictional. The planted defects are recorded, so the checks can be scored against the truth."""
import random, string

WORDS = ["Green", "Valley", "Fresh", "Harvest", "Coastal", "Northern", "Metro", "Prime", "Golden", "River", "Summit", "Urban",
         "Sunrise", "Pioneer", "Evergreen", "Central", "Bayside", "Highland"]
KINDS = ["Foods", "Traders", "Grocers", "Supplies", "Wholesale", "Markets", "Logistics", "Produce"]
SUFFIX = ["Pty Ltd", "Ltd", "Inc"]
CITIES = [("Sydney", "2000"), ("Melbourne", "3000"), ("Brisbane", "4000"), ("Perth", "6000"), ("Adelaide", "5000")]
UNITS = ["KG", "EA", "L", "BOX"]
GROUPS = ["FRUIT", "VEG", "DAIRY", "STAPLES", "PACK"]


def _tax(rng):
    return "".join(rng.choice(string.digits) for _ in range(11))


def make_parties(rng, kind, n):
    rows = []
    for i in range(n):
        city, pc = rng.choice(CITIES)
        name = f"{rng.choice(WORDS)} {rng.choice(WORDS)} {rng.choice(KINDS)} {rng.choice(SUFFIX)}"
        rows.append({"id": f"{kind}{i + 1:05d}", "name": name, "tax_id": _tax(rng), "city": city, "postcode": pc,
                     "phone": "04" + "".join(rng.choice(string.digits) for _ in range(8)), "payment_terms": rng.choice([7, 14, 30, 45]),
                     "open_balance": round(rng.uniform(0, 50000), 2)})
    return rows


def typo(rng, s):
    i = rng.randrange(1, len(s) - 1)
    return s[:i] + s[i + 1:] if rng.random() < 0.5 else s[:i] + s[i] + s[i:]


def plant(rng, rows, dup_rate=0.04, missing_rate=0.03, bad_rate=0.03):
    """Returns (defective rows, truth) where truth lists planted duplicate pairs and defective ids per defect type."""
    out = [dict(r) for r in rows]
    truth = {"duplicates": [], "missing": set(), "bad_format": set()}
    n = len(out)
    for r in rng.sample(rows, int(n * dup_rate)):
        d = dict(r)
        d["id"] = f"{r['id'][0]}{len(out) + 1:05d}"
        d["name"] = rng.choice([typo(rng, r["name"]), r["name"].upper(), r["name"].replace("Pty Ltd", "P/L"), r["name"].replace(" ", "  ")])
        out.append(d)
        truth["duplicates"].append((r["id"], d["id"]))
    for r in rng.sample(out, int(n * missing_rate)):
        f = rng.choice(["tax_id", "postcode", "phone"]); r[f] = ""
        truth["missing"].add(r["id"])
    for r in rng.sample(out, int(n * bad_rate)):
        if r["id"] in truth["missing"]:
            continue
        f = rng.choice(["tax_id", "postcode", "phone"])
        r[f] = {"tax_id": r["tax_id"][:-3], "postcode": "20A0", "phone": "0" + r["phone"]}[f]
        truth["bad_format"].add(r["id"])
    return out, truth


def make_materials(rng, n=800):
    rows = [{"id": f"M{i + 1:05d}", "desc": f"{rng.choice(WORDS)} {rng.choice(['Apples', 'Rice', 'Milk', 'Carrots', 'Tray', 'Onions'])} {rng.choice([1, 2, 5, 10])}",
             "unit": rng.choice(UNITS), "group": rng.choice(GROUPS), "shelf_days": rng.choice([3, 7, 14, 90, 365])} for i in range(n)]
    truth = {"missing": set(), "bad_domain": set()}
    for r in rng.sample(rows, 20):
        r["unit"] = ""; truth["missing"].add(r["id"])
    for r in rng.sample(rows, 15):
        if r["id"] in truth["missing"]:
            continue
        r["group"] = rng.choice(["FRUT", "MISC", "veg"]); truth["bad_domain"].add(r["id"])
    for r in rng.sample(rows, 10):
        r["shelf_days"] = -1 if r["id"] not in truth["missing"] else r["shelf_days"]
        truth["bad_domain"].add(r["id"])
    return rows, truth


def migrate(rng, rows, drop=6, alter=8):
    """Simulate a load into a new system with errors: some rows dropped, some values changed."""
    target = [dict(r) for r in rows]
    dropped = {r["id"] for r in rng.sample(target, drop)}
    target = [r for r in target if r["id"] not in dropped]
    altered = set()
    for r in rng.sample(target, alter):
        if "open_balance" in r:
            r["open_balance"] = round(r["open_balance"] + rng.choice([-1, 1]) * rng.uniform(1, 500), 2)
        else:
            r["unit"] = "EA" if r["unit"] != "EA" else "KG"
        altered.add(r["id"])
    return target, {"dropped": dropped, "altered": altered}


def build(seed=4):
    rng = random.Random(seed)
    cust, ct = plant(rng, make_parties(rng, "C", 1500))
    vend, vt = plant(rng, make_parties(rng, "V", 600))
    mats, mt = make_materials(rng)
    cust_t, cm = migrate(rng, cust)
    return {"customers": cust, "vendors": vend, "materials": mats, "truth": {"customers": ct, "vendors": vt, "materials": mt},
            "customers_target": cust_t, "migration_truth": cm}
