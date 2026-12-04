"""Compare recorded changes with independent balance checkpoints, in cents."""

import argparse
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path


def read_postings(path, delimiter, value_column):
    header = ["event", "account", value_column]
    postings = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        try:
            if next(reader, None) != header:
                raise ValueError(f"{path}: expected header {delimiter.join(header)!r}")
            for row in reader:
                location = f"{path}:{reader.line_num}"
                if len(row) != 3:
                    raise ValueError(f"{location}: expected three fields")
                event, account, cents = row
                for label in (event, account):
                    if not label.isprintable() or not label or label != label.strip():
                        raise ValueError(f"{location}: invalid event or account")
                if not re.fullmatch(r"[+-]?[0-9]+", cents):
                    raise ValueError(f"{location}: expected integer cents, got {cents!r}")
                key = (event, account)
                if key in postings:
                    raise ValueError(f"{location}: duplicate posting {key!r}")
                try:
                    postings[key] = int(cents)
                except ValueError as error:
                    raise ValueError(f"{location}: amount exceeds Python's integer digit limit") from error
        except UnicodeDecodeError as error:
            raise ValueError(f"{path}: expected UTF-8 input") from error
        except csv.Error as error:
            raise ValueError(f"{path}:{reader.line_num}: {error}") from error
    return postings


def report(recorded, checkpoints):
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")

    def write_row(*fields):
        # A sum of valid integers can exceed Python's int-to-string digit limit.
        writer.writerow(Decimal(field) if isinstance(field, int) else field for field in fields)

    expected_balances = {}
    recorded_balances = {}
    differences = 0
    write_row("event", "account", "expected_change", "recorded_change", "posting_diff",
              "expected_balance", "recorded_balance", "status")
    # Follow the checkpoint order. Extra postings have no place in that sequence.
    keys = list(checkpoints) + [key for key in recorded if key not in checkpoints]
    for event, account in keys:
        key = (event, account)
        previous = expected_balances.get(account, 0)
        balance = checkpoints.get(key, previous)
        expected_change = balance - previous
        recorded_change = recorded.get(key, 0)
        difference = recorded_change - expected_change
        expected_balances[account] = balance
        recorded_balances[account] = recorded_balances.get(account, 0) + recorded_change

        if key not in recorded:
            status = "missing"
        elif key not in checkpoints:
            status = "extra"
        elif difference:
            status = "wrong_amount"
        else:
            status = "ok"
        if status != "ok":
            differences += 1
        write_row(event, account, expected_change if key in checkpoints else ".",
                  recorded.get(key, "."), difference, balance, recorded_balances[account], status)

    write_row()
    write_row("scope", "account", "expected_close", "recorded_close", "closing_diff")
    for account, expected in expected_balances.items():
        actual = recorded_balances[account]
        write_row("account", account, expected, actual, actual - expected)
    expected = sum(expected_balances.values())
    actual = sum(recorded_balances.values())
    write_row("combined", ".", expected, actual, actual - expected)
    return differences


class ArgumentParser(argparse.ArgumentParser):
    def print_help(self, file=None):
        # argparse normally discards write errors from an unbuffered help stream.
        output = sys.stdout if file is None else file
        output.write(self.format_help())


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path, help="CSV file of signed changes in cents")
    parser.add_argument("expected", type=Path, help="TSV file of expected running balances")
    args = parser.parse_args()
    try:
        recorded = read_postings(args.ledger, ",", "change_cents")
        checkpoints = read_postings(args.expected, "\t", "balance_cents")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    return 1 if report(recorded, checkpoints) else 0


if __name__ == "__main__":
    try:
        if sys.stdout is None:
            raise OSError("standard output is closed")
        # Finish buffered writes before the process commits to its exit status.
        with sys.stdout:
            raise SystemExit(main())
    except (OSError, UnicodeEncodeError) as error:
        print(f"cannot write output: {error}", file=sys.stderr)
        raise SystemExit(2)
