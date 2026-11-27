THE REFUND REFEREE — free giveaway from "Build It With AI" (Episode 39)

Refunds leave quietly. This tool matches every refund in your export back to the sale it claims
it came from, flags the ones that don't hold up — with the reason — and adds up the dollars at
stake. It runs entirely in your browser and changes nothing.

WHAT'S IN THIS FOLDER
- Refund_Referee.html .... the tool. One file. Open it in any browser. No internet, no account,
                           nothing you paste leaves your machine.
- sample/sales.csv ....... the episode's sample sales export (Copperleaf Outfitters — fictional)
- sample/refunds.csv ..... the episode's sample refunds export
- PROMPTS.txt ............ the exact three prompts from the episode, word for word
- checker.py ............. the independent second implementation (Python) used to verify the
                           tool — run: python3 checker.py sales.csv refunds.csv
- engine_v1.js ........... the first build, kept verbatim, bugs and all (totals everything,
                           checks nothing)
- engine_v2.js ........... the second build, kept verbatim (the "helpful" fuzzy match that made
                           an invented order number disappear)

HOW TO USE IT ON YOUR OWN BOOKS
1. Open Refund_Referee.html. Click "Try the sample business" to see it work.
2. Export your sales as CSV with columns: Order, Date, Customer, Employee, Payment, Amount.
3. Export your refunds with columns: Refund, Date, Order, Customer, Employee, Method, Amount.
4. Drop both files in (or paste them), set your return window, and read the flags. Every flag names its reason; the
   download button gives you the suspect list as a CSV to take to your bookkeeper.

If your export names its columns differently, hand your file and PROMPTS.txt's first prompt to
an AI assistant and tell it what your software calls things.

HONEST LIMITS
- A flag is a question, not a verdict. An outlier employee might run your returns desk; a repeat
  refunder might be your best customer buying three sizes. The tool points; you decide.
- It matches on the order id alone, on purpose. If your refunds don't carry order ids, fix the
  export first — guessing is how the second build went wrong.
- One refund window for the whole shop. If departments differ, run them separately.
- The sample shop is fictional. Any resemblance is coincidence.

Found a bug? Ask the AI to fix it — and make it prove the fix on the numbers, the way the
episode does, not with reassurance.
