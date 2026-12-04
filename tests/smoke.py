"""Run the CLI against the worked example and disposable input files."""

import csv
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEDGER_HEADER = "event,account,change_cents\n"
EXPECTED_HEADER = "event\taccount\tbalance_cents\n"


def main():
    cases = 0

    def check(status, *args, rows=(), error=None, env=None, stdout=subprocess.PIPE, preexec_fn=None):
        nonlocal cases
        process_env = {**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})}
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "reconcile.py"), *map(str, args)],
            stdout=stdout, stderr=subprocess.PIPE, encoding="utf-8", env=process_env,
            preexec_fn=preexec_fn,
        )
        if result.returncode != status:
            raise AssertionError(f"expected exit {status}, got {result.returncode}\n"
                                 f"{result.stdout or ''}{result.stderr}")
        if "Traceback" in result.stderr or "Exception ignored" in result.stderr:
            raise AssertionError(result.stderr)
        if error and error not in result.stderr:
            raise AssertionError(f"expected {error!r} in stderr\n{result.stderr}")
        for row in rows:
            if row not in result.stdout.splitlines():
                raise AssertionError(f"missing report row {row!r}\n{result.stdout}")
        cases += 1
        return result.stdout

    sample = ROOT / "ledger.csv"
    reference = ROOT / "expected.tsv"
    check(1, sample, reference, rows=(
        "transfer\tdemo-pocket-1\t-219\t-219\t0\t327\t327\tok",
        "transfer\tdemo-pocket-2\t219\t219\t0\t219\t219\tok",
        "refund\tdemo-pocket-1\t46\t79\t33\t373\t406\twrong_amount",
        "credit\tdemo-pocket-1\t33\t.\t-33\t406\t406\tmissing",
        "combined\t.\t625\t625\t0",
    ))

    with tempfile.TemporaryDirectory(prefix="ledger tests ") as folder:
        ledger = Path(folder) / "posted changes.csv"
        expected = Path(folder) / "expected balances.tsv"
        refund_fixed = sample.read_text(encoding="utf-8").replace(
            "refund,demo-pocket-1,79", "refund,demo-pocket-1,46")
        ledger.write_text(refund_fixed, encoding="utf-8")
        check(1, ledger, reference, rows=("account\tdemo-pocket-1\t406\t373\t-33",
                                          "combined\t.\t625\t592\t-33"))
        corrected = refund_fixed.rstrip("\n") + "\ncredit,demo-pocket-1,33\n"
        ledger.write_text(corrected, encoding="utf-8")
        check(0, ledger, reference, rows=("combined\t.\t625\t625\t0",))
        ledger.write_text(corrected + "extra,demo-pocket-2,0\n", encoding="utf-8")
        check(1, ledger, reference, rows=("extra\tdemo-pocket-2\t.\t0\t0\t219\t219\textra",))
        ledger.write_text(corrected + "transfer,demo-pocket-2,219\n", encoding="utf-8")
        check(2, ledger, reference, error="duplicate posting")
        ledger.write_text(corrected + "fraction,demo-pocket-2,1.5\n", encoding="utf-8")
        check(2, ledger, reference, error="expected integer cents")

        check(2, sample, expected, error=expected.name)
        check(2, sample, error="expected")
        ledger.write_bytes(b"")
        check(2, ledger, reference, error="expected header")
        ledger.write_text(LEDGER_HEADER, encoding="utf-8")
        expected.write_text(EXPECTED_HEADER, encoding="utf-8")
        check(0, ledger, expected, rows=("combined\t.\t0\t0\t0",))
        expected.write_text(EXPECTED_HEADER + "trial\tdemo-pocket-1\t0\n", encoding="utf-8")
        check(1, ledger, expected, rows=("trial\tdemo-pocket-1\t0\t.\t0\t0\t0\tmissing",))

        ledger.write_text(LEDGER_HEADER + "trial,demo-pocket-1,-1\n", encoding="utf-8-sig")
        expected.write_text(EXPECTED_HEADER + "trial\tdemo-pocket-1\t-1\n", encoding="utf-8-sig")
        check(0, ledger, expected, rows=("combined\t.\t-1\t-1\t0",))

        event, account = '"test,étape"', '"演示 pocket'
        for path, header, delimiter in ((ledger, LEDGER_HEADER, ","),
                                        (expected, EXPECTED_HEADER, "\t")):
            with path.open("w", encoding="utf-8", newline="") as stream:
                stream.write(header)
                csv.writer(stream, delimiter=delimiter).writerow((event, account, -2))
        output = check(0, ledger, expected)
        table = list(csv.reader(io.StringIO(output), delimiter="\t", strict=True))
        if table[1] != [event, account, "-2", "-2", "0", "-2", "-2", "ok"]:
            raise AssertionError(table[1])
        if table[-2] != ["account", account, "-2", "-2", "0"]:
            raise AssertionError(table[-2])
        check(2, ledger, expected, error="cannot write output", env={"PYTHONIOENCODING": "ascii"})

        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        with os.fdopen(write_fd, "wb") as closed_pipe:
            check(2, sample, reference, error="cannot write output", stdout=closed_pipe)
            check(2, "--help", error="cannot write output", stdout=closed_pipe)
            check(2, "--help", error="cannot write output", stdout=closed_pipe, env={"PYTHONUNBUFFERED": "1"})
        if os.name == "posix":
            check(2, sample, reference, error="standard output is closed", preexec_fn=lambda: os.close(1))

        expected.write_bytes(EXPECTED_HEADER.encode("utf-8") + b"bad\tlabel\t\xff\n")
        check(2, ledger, expected, error=expected.name)
        ledger.write_bytes(LEDGER_HEADER.encode("utf-8") + b"bad,label,\xff\n")
        check(2, ledger, reference, error=ledger.name)
        ledger.write_text(LEDGER_HEADER + '"unclosed,demo-pocket-1,3\n', encoding="utf-8")
        check(2, ledger, reference, error=ledger.name)

        # Both inputs fit the configured limit; their combined balance is one digit longer.
        amount = "9" * 640
        combined = "1" + "9" * 639 + "8"
        ledger.write_text(LEDGER_HEADER + f"trial,demo-a,{amount}\ntrial,demo-b,{amount}\n",
                          encoding="utf-8")
        expected.write_text(EXPECTED_HEADER + f"trial\tdemo-a\t{amount}\ntrial\tdemo-b\t{amount}\n",
                            encoding="utf-8")
        check(0, ledger, expected, rows=(f"combined\t.\t{combined}\t{combined}\t0",),
              env={"PYTHONINTMAXSTRDIGITS": "640"})
        if hasattr(sys, "get_int_max_str_digits"):
            ledger.write_text(LEDGER_HEADER + f"trial,demo-a,{combined}\n", encoding="utf-8")
            check(2, ledger, expected, error=f"{ledger.name}:2: amount exceeds",
                  env={"PYTHONINTMAXSTRDIGITS": "640"})

    print(f"{cases} smoke cases passed")


if __name__ == "__main__":
    main()
