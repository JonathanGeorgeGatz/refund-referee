#!/usr/bin/env python3
"""Independent second implementation of the Refund Referee's rules (shares no code with the
tool). Reads sales.csv + refunds.csv, prints a JSON report in the same shape as engine.js's
audit(). Integer cents; half-up integer division; Julian day numbers."""
import csv, io, json, re, sys

DEF = {"windowDays": 30, "repeatN": 3, "outlierK": 2}
MONEY = re.compile(r"^\s*\$?\s*([0-9][0-9,]*)(?:\.([0-9]{1,2}))?\s*$")
DATE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})\s*$")
MD = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def half_up_div(a, b):
    return (2 * a + b) // (2 * b)


def pct_tenths(delta, base):
    s = -1 if delta < 0 else 1
    return s * half_up_div(abs(delta) * 1000, base)


def cents(s):
    m = MONEY.match(s or "")
    if not m:
        return None
    frac = m.group(2) or ""
    f = int(frac) * 10 if len(frac) == 1 else (int(frac) if frac else 0)
    return int(m.group(1).replace(",", "")) * 100 + f


def day_num(s):
    m = DATE.match(s or "")
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if mo < 1 or mo > 12 or d < 1:
        return None
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    dim = 29 if (mo == 2 and leap) else MD[mo - 1]
    if d > dim:
        return None
    a = (14 - mo) // 12
    y2 = y + 4800 - a
    m2 = mo + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


def fmt_pct_t(t):
    return ("-" if t < 0 else "") + str(abs(t) // 10) + "." + str(abs(t) % 10) + "%"


def fmt_money(c):
    sign = "-$" if c < 0 else "$"
    v = abs(c)
    return sign + "{:,}".format(v // 100) + "." + "{:02d}".format(v % 100)


def rows_of(text):
    return [r for r in csv.reader(io.StringIO(text)) if len(r) > 1 or (r and r[0].strip())]


def audit(sales_csv, refunds_csv, settings=None):
    S = dict(DEF)
    S.update(settings or {})
    sr = rows_of(sales_csv)
    rr = rows_of(refunds_csv)
    sh = [c.strip().lower() for c in sr[0]]
    rh = [c.strip().lower() for c in rr[0]]
    si = {n: sh.index(n) for n in sh}
    ri = {n: rh.index(n) for n in rh}
    refused_s, refused_r = [], []
    sales = {}
    sales_order = []
    sales_rows = 0
    for ln, row in enumerate(sr[1:], start=2):
        sales_rows += 1
        g = lambda n: (row[si[n]] if si[n] < len(row) else "").strip()
        oid = g("order"); day = day_num(g("date")); emp = g("employee")
        pay = g("payment").lower(); amt = cents(g("amount"))
        if not oid:
            refused_s.append({"line": ln, "id": "(blank)", "reason": "no order id"}); continue
        if oid in sales:
            refused_s.append({"line": ln, "id": oid, "reason": "duplicate order id — the first row was kept"}); continue
        if day is None:
            refused_s.append({"line": ln, "id": oid, "reason": "date unreadable: “%s”" % g("date")}); continue
        if not emp:
            refused_s.append({"line": ln, "id": oid, "reason": "no employee on the row"}); continue
        if pay not in ("card", "cash"):
            refused_s.append({"line": ln, "id": oid, "reason": "payment unreadable: “%s”" % g("payment")}); continue
        if amt is None or amt < 1:
            refused_s.append({"line": ln, "id": oid, "reason": "amount unreadable: “%s”" % g("amount")}); continue
        sales[oid] = {"day": day, "customer": g("customer"), "employee": emp,
                      "payment": pay, "amount": amt, "refunded": 0}
        sales_order.append(oid)
    kept = []
    seen_ids = set()
    refund_rows = 0
    for ln, row in enumerate(rr[1:], start=2):
        refund_rows += 1
        g = lambda n: (row[ri[n]] if ri[n] < len(row) else "").strip()
        rid = g("refund"); day = day_num(g("date")); emp = g("employee")
        meth = g("method").lower(); amt = cents(g("amount"))
        if not rid:
            refused_r.append({"line": ln, "id": "(blank)", "reason": "no refund id"}); continue
        if rid in seen_ids:
            refused_r.append({"line": ln, "id": rid, "reason": "duplicate refund id — the first row was kept"}); continue
        if day is None:
            refused_r.append({"line": ln, "id": rid, "reason": "date unreadable: “%s”" % g("date")}); continue
        if not emp:
            refused_r.append({"line": ln, "id": rid, "reason": "no employee on the row"}); continue
        if meth not in ("card", "cash", "credit"):
            refused_r.append({"line": ln, "id": rid, "reason": "method unreadable: “%s”" % g("method")}); continue
        if amt is None or amt < 1:
            refused_r.append({"line": ln, "id": rid, "reason": "amount unreadable: “%s”" % g("amount")}); continue
        seen_ids.add(rid)
        kept.append({"id": rid, "day": day, "date": g("date"), "order": g("order"),
                     "customer": g("customer"), "employee": emp, "method": meth, "amount": amt})

    cust_count, cust_total, cust_first = {}, {}, {}
    for R in kept:
        key = R["customer"].lower()
        if not key:
            continue
        cust_count[key] = cust_count.get(key, 0) + 1
        cust_total[key] = cust_total.get(key, 0) + R["amount"]
        cust_first.setdefault(key, R["customer"])

    seen_tuple = set()
    for R in kept:
        tags = []
        sale = sales.get(R["order"]) if R["order"] else None
        if sale is None:
            tags.append("ORPHAN"); R["saleAmount"] = -1; R["days"] = 0
        else:
            R["saleAmount"] = sale["amount"]
            R["days"] = R["day"] - sale["day"]
            sale["refunded"] += R["amount"]
            if sale["refunded"] > sale["amount"]:
                tags.append("OVER")
            if R["days"] < 0:
                tags.append("EARLY")
            elif R["days"] > S["windowDays"]:
                tags.append("LATE")
            if R["method"] == "cash" and sale["payment"] == "card":
                tags.append("METHOD")
        tup = (R["order"].lower(), R["amount"], R["date"])
        if tup in seen_tuple:
            tags.append("DUP")
        seen_tuple.add(tup)
        key = R["customer"].lower()
        if key and cust_count.get(key, 0) >= S["repeatN"]:
            tags.append("REPEAT")
        order = ["ORPHAN", "OVER", "EARLY", "LATE", "METHOD", "DUP", "REPEAT"]
        R["tags"] = sorted(tags, key=order.index)

    emps = {}
    emp_order = []
    def emp(n):
        if n not in emps:
            emps[n] = {"employee": n, "sales": 0, "refunds": 0}
            emp_order.append(n)
        return emps[n]
    for oid in sales_order:
        s = sales[oid]
        emp(s["employee"])["sales"] += s["amount"]
    for R in kept:
        emp(R["employee"])["refunds"] += R["amount"]
    rates = []
    for e in emps.values():
        e["rate_tenths"] = pct_tenths(e["refunds"], e["sales"]) if e["sales"] > 0 else -1
        if e["sales"] > 0:
            rates.append(e["rate_tenths"])
    rates.sort()
    median = -1
    if rates:
        n = len(rates)
        median = rates[(n - 1) // 2] if n % 2 else half_up_div(rates[n // 2 - 1] + rates[n // 2], 2)
    for e in emps.values():
        e["outlier"] = e["refunds"] > 0 and (e["sales"] == 0 or
            (median >= 0 and e["rate_tenths"] > 0 and e["rate_tenths"] >= S["outlierK"] * median))
    employees = sorted(emps.values(), key=lambda e: (-e["refunds"], e["employee"].lower()))

    suspects = [R for R in kept if R["tags"]]
    suspects = sorted(suspects, key=lambda R: (-R["amount"], R["id"]))
    suspects = [{k: R[k] for k in ("id", "date", "order", "customer", "employee", "method",
                                   "amount", "saleAmount", "days", "tags")} for R in suspects]
    repeats = [{"customer": cust_first[k], "count": cust_count[k], "total": cust_total[k]}
               for k in cust_count if cust_count[k] >= S["repeatN"]]
    repeats.sort(key=lambda c: (-c["total"], c["customer"].lower()))

    sales_total = sum(s["amount"] for s in sales.values())
    refund_total = sum(R["amount"] for R in kept)
    tag_total = lambda t: sum(R["amount"] for R in kept if t in R["tags"])
    tag_count = lambda t: sum(1 for R in kept if t in R["tags"])
    suspect_total = sum(s["amount"] for s in suspects)

    counts = {"salesRows": sales_rows, "refundRows": refund_rows,
              "keptSales": len(sales), "keptRefunds": len(kept),
              "refusedSales": len(refused_s), "refusedRefunds": len(refused_r),
              "orphan": tag_count("ORPHAN"), "over": tag_count("OVER"),
              "early": tag_count("EARLY"), "late": tag_count("LATE"),
              "method": tag_count("METHOD"), "dup": tag_count("DUP"),
              "repeat": tag_count("REPEAT"), "suspect": len(suspects),
              "clean": len(kept) - len(suspects),
              "outlierEmployees": sum(1 for e in emps.values() if e["outlier"]),
              "repeatCustomers": len(repeats)}
    money = {"salesTotal": sales_total, "refundTotal": refund_total, "suspectTotal": suspect_total,
             "orphanTotal": tag_total("ORPHAN"), "overTotal": tag_total("OVER"),
             "earlyTotal": tag_total("EARLY"), "lateTotal": tag_total("LATE"),
             "methodTotal": tag_total("METHOD"), "dupTotal": tag_total("DUP"),
             "repeatTotal": tag_total("REPEAT")}

    rows_tie = (counts["keptSales"] + counts["refusedSales"] == sales_rows
                and counts["keptRefunds"] + counts["refusedRefunds"] == refund_rows)
    money_tie = refund_total == sum(R["amount"] for R in kept)
    suspect_tie = counts["suspect"] == len(suspects) and suspect_total == sum(s["amount"] for s in suspects)
    ref_share_r = pct_tenths(counts["refusedRefunds"], refund_rows) if refund_rows else 0
    ref_share_s = pct_tenths(counts["refusedSales"], sales_rows) if sales_rows else 0
    refusal_ok = ref_share_r <= 100 and ref_share_s <= 100
    trusted = rows_tie and money_tie and suspect_tie and refusal_ok
    suspect_share = pct_tenths(suspect_total, refund_total) if refund_total else 0
    banner = ""
    if not trusted:
        if not rows_tie:
            banner = "DO NOT TRUST THIS AUDIT — the row buckets do not tie."
        elif not money_tie:
            banner = "DO NOT TRUST THIS AUDIT — the money self-audit does not tie."
        elif not suspect_tie:
            banner = "DO NOT TRUST THIS AUDIT — the suspect list does not tie to its own counts."
        else:
            worst = ref_share_r if ref_share_r > ref_share_s else ref_share_s
            banner = "DO NOT TRUST THIS AUDIT — too many rows refused (%s). Fix the export and run it again." % fmt_pct_t(worst)
    elif suspect_share > 100:
        banner = ("DO NOT WRITE THESE OFF — %d refunds totaling %s need a second look before "
                  "they go in the books as the cost of doing business." % (counts["suspect"], fmt_money(suspect_total)))

    return {"settings": S, "counts": counts, "money": money,
            "refundShare_tenths": pct_tenths(refund_total, sales_total) if sales_total else 0,
            "suspectShare_tenths": suspect_share, "median_tenths": median,
            "suspects": suspects, "employees": employees, "repeats": repeats,
            "refusedSales": refused_s, "refusedRefunds": refused_r,
            "recon": {"rowsTie": rows_tie, "moneyTie": money_tie, "suspectTie": suspect_tie,
                      "refusedShareRefunds_tenths": ref_share_r,
                      "refusedShareSales_tenths": ref_share_s, "trusted": trusted, "banner": banner}}


if __name__ == "__main__":
    s = open(sys.argv[1]).read()
    r = open(sys.argv[2]).read()
    st = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    print(json.dumps(audit(s, r, st), indent=1))
