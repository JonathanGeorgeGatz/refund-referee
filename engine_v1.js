// The Refund Referee — FIRST BUILD (prompt 1), kept verbatim for the episode.
// Its sins, exactly as the naive build made them:
//   * it never matches a refund to its sale — it just totals refunds by month and
//     subtracts them from sales, so an invented order number looks like any other refund;
//   * floats and toFixed, not cents;
//   * rows that don't parse are silently skipped, and nobody is told.
(function (root) {
  "use strict";
  function rows(text) { return text.split(/\r?\n/).filter(l => l.trim()).map(l => l.split(",")); }
  function num(s) { const v = parseFloat(String(s || "").replace(/[$,]/g, "")); return isNaN(v) ? null : v; }

  function audit(salesCsv, refundsCsv) {
    const s = rows(salesCsv), r = rows(refundsCsv);
    const sh = s[0].map(x => x.trim().toLowerCase());
    const rh = r[0].map(x => x.trim().toLowerCase());
    const si = n => sh.indexOf(n), ri = n => rh.indexOf(n);
    let salesTotal = 0, refundTotal = 0;
    const byMonth = {};
    for (let i = 1; i < s.length; i++) {
      const a = num(s[i][si("amount")]);
      if (a === null) continue;                      // silently skipped
      salesTotal += a;
    }
    for (let i = 1; i < r.length; i++) {
      const a = num(r[i][ri("amount")]);
      if (a === null) continue;                      // silently skipped
      refundTotal += a;
      const mo = String(r[i][ri("date")] || "").slice(0, 7);
      byMonth[mo] = +((byMonth[mo] || 0) + a).toFixed(2);
    }
    const rate = salesTotal ? (refundTotal / salesTotal * 100) : 0;
    return {
      salesTotal: +salesTotal.toFixed(2), refundTotal: +refundTotal.toFixed(2),
      net: +(salesTotal - refundTotal).toFixed(2),
      ratePct: +rate.toFixed(1), byMonth,
      verdict: "Refunds are " + rate.toFixed(1) + "% of sales — within the normal range for retail. All refunds accounted for."
    };
  }
  root.RR_V1 = { audit };
})(typeof window !== "undefined" ? window : (typeof module !== "undefined" ? module.exports : this));
