# Ledger balance check

English · [简体中文](README.zh-CN.md) · [Deutsch](README.de.md)

I made up two pockets and every amount in this exercise. I recorded a refund of 79 cents where I expected 46, then left out a credit of 33 cents. Both pockets still close at the balances I expected. I use a separate file of running balances to find the two mistakes.

## Run it

I tested this with Python 3.14.6. I use only the standard library. From the directory containing this README, I run

```sh
python3 reconcile.py ledger.csv expected.tsv
```

I get `wrong_amount` for the refund and `missing` for the credit. The combined closing difference is zero. The [worked example](worked-example.md) gives the arithmetic and a two-step repair.

The command writes two tab-separated tables. The first shows each posting in cents. A difference is the recorded amount minus the expected amount. A dot in a change column marks an absent entry. The second table gives the closing balance for each account and the combined balance.

I use these exit codes when checking a report.

* `0` means every posting matches.
* `1` means at least one posting differs or is absent from one file. This is the expected result for the included ledger.
* `2` means the command, an input file or the report output could not be processed. An error message goes to standard error.

I run the offline tests with

```sh
python3 tests/smoke.py
```

## Input and limits

In `ledger.csv`, I use the header `event,account,change_cents`. Each row records a change in whole cents. In `expected.tsv`, I use the columns `event`, `account` and `balance_cents`, separated by tabs. Each row gives the balance I independently expect just after that posting.

I save both files as UTF-8. An initial byte order mark is accepted. Labels are case-sensitive and must be printable and nonempty, with no leading or trailing whitespace. I use double quotes around a field that contains its separator or a double quote, and double any quote inside that field. Amounts use digits from `0` to `9` with an optional leading plus or minus sign. Python's input limits on field size and integer length apply.

I start each account at zero and use one currency throughout. A starting balance needs an opening posting. Each event and account pair occurs at most once per file. The two sides of the sample transfer share an event label.

I subtract each account's previous expected balance to get its expected change. I show the recorded balances in checkpoint order and put extra postings last because their position is unknown. A mistyped label can appear as a missing posting and an extra one. A mistake shared by the ledger and the checkpoints can pass.
