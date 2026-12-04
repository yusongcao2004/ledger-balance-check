# Two errors that cancel

I made up every amount in this exercise. I start with two empty fictional accounts, `demo-pocket-1` and `demo-pocket-2`. The only transfer moves money between these two accounts. There are no outside counterparties. One unit of currency is 100 cents. I use the following five events to work out the balances on paper before looking at the recorded ledger.

| Event | Pocket | Calculation in cents | Balance |
| --- | --- | --- | ---: |
| opening | demo-pocket-1 | 0 + 683 | 683 |
| purchase | demo-pocket-1 | 683 − 137 | 546 |
| transfer | demo-pocket-1 | 546 − 219 | 327 |
| transfer | demo-pocket-2 | 0 + 219 | 219 |
| refund | demo-pocket-1 | 327 + 46 | 373 |
| credit | demo-pocket-1 | 373 + 33 | 406 |

The refund returns part of the purchase. Both transfer entries describe the same 219 cents moving from demo-pocket-1 to demo-pocket-2. Together the pockets have 546 cents just before and just after the transfer. I put the rightmost column into `expected.tsv`.

## What the ledger says

`ledger.csv` records the refund as 79 cents and skips the credit. At the refund, the recorded demo-pocket-1 balance jumps from 327 to 406. The checker reports `wrong_amount` and a posting difference of +33 cents (79 − 46). At the credit, it reports `missing`, shows a dot for the absent posting, and gives a posting difference of −33 cents (0 − 33).

demo-pocket-1 closes at 406 in both versions. demo-pocket-2 closes at 219 in both. The combined balance is 625, with a closing difference of zero. The two posting differences still make the command exit with status 1.

## Check one correction at a time

1. Copy `ledger.csv` to `practice.csv`. Change `refund,demo-pocket-1,79` to `refund,demo-pocket-1,46` in the copy.
2. Run `python3 reconcile.py practice.csv expected.tsv`. The refund now matches. The missing credit leaves demo-pocket-1 at 373 against an expected 406. The recorded combined balance is 592, so the closing difference is −33 and the exit status is 1.
3. Append `credit,demo-pocket-1,33` to the copy and run the same command. All six postings match, the combined balance is 625, and the exit status is 0.
