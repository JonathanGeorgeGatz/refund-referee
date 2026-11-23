// The Refund Referee — SECOND BUILD (after prompt 2), kept verbatim for the episode.
// Prompt 2 made it match every refund to its sale. What the independent checker later caught,
// still in here exactly as built:
//   * the "helpful" fallback: when the order id isn't found, it matches the refund to ANY sale
//     with the same customer or the same amount — so the refund against an invented order
//     quietly becomes "matched" and the orphan count reads zero;
//   * it collapses refunds that share an order and an amount into one, "deduplicating the
//     export" — which erases the very double-refund it should be reporting, and the second
//     bite over the sale amount with it;
//   * floats everywhere, and unparseable rows still vanish without a word.
(function (root) {
  "use strict";
  function rows(text) { return text.split(/\r?\n/).filter(l => l.trim()).map(l => l.split(",")); }
  function num(s) { const v = parseFloat(String(s || "").replace(/[$,]/g, "")); return isNaN(v) ? null : v; }

  function audit(salesCsv, refundsCsv, settings) {
    const windowDays = (settings && settings.windowDays) || 30;
    const s = rows(salesCsv), r = rows(refundsCsv);
    const sh = s[0].map(x => x.trim().toLowerCase());
    const rh = r[0].map(x => x.trim().toLowerCase());
    const si = n => sh.indexOf(n), ri = n => rh.indexOf(n);
    const sales = {}, byAmount = {}, byCustomer = {};
    for (let i = 1; i < s.length; i++) {
      const id = (s[i][si("order")] || "").trim();
      const amt = num(s[i][si("amount")]);
      if (!id || amt === null) continue;
      const rec = { id, amount: amt, date: (s[i][si("date")] || "").trim(),
                    customer: (s[i][si("customer")] || "").trim().toLowerCase(),
                    payment: (s[i][si("payment")] || "").trim().toLowerCase() };
      if (!sales[id]) sales[id] = rec;
      (byAmount[amt] = byAmount[amt] || []).push(rec);
      if (rec.customer) (byCustomer[rec.customer] = byCustomer[rec.customer] || []).push(rec);
    }
    const seen = {};
    const flagged = [];
    let refundTotal = 0, orphans = 0, late = 0, matched = 0;
    for (let i = 1; i < r.length; i++) {
      const amt = num(r[i][ri("amount")]);
      if (amt === null) continue;                           // still silently skipped
      const oid = (r[i][ri("order")] || "").trim();
      const cust = (r[i][ri("customer")] || "").trim().toLowerCase();
      const key = oid + "|" + amt;
      if (seen[key]) continue;                              // "dedupe the export"
      seen[key] = true;
      refundTotal = +(refundTotal + amt).toFixed(2);
      let sale = sales[oid];
      if (!sale && cust && byCustomer[cust]) sale = byCustomer[cust][0];   // fallback 1
      if (!sale && byAmount[amt]) sale = byAmount[amt][0];                 // fallback 2
      if (!sale) { orphans++; flagged.push({ id: (r[i][ri("refund")] || "").trim(), reason: "no sale found", amount: amt }); continue; }
      matched++;
      const d1 = new Date(sale.date), d2 = new Date((r[i][ri("date")] || "").trim());
      const days = Math.round((d2 - d1) / 86400000);
      if (days > windowDays) { late++; flagged.push({ id: (r[i][ri("refund")] || "").trim(), reason: "outside the window (" + days + " days)", amount: amt }); }
    }
    return {
      refundTotal, matched, orphans, late, flagged,
      verdict: orphans === 0 ? "Every refund traced back to a sale. No orphan refunds found."
                             : orphans + " refunds could not be traced."
    };
  }
  root.RR_V2 = { audit };
})(typeof window !== "undefined" ? window : (typeof module !== "undefined" ? module.exports : this));
