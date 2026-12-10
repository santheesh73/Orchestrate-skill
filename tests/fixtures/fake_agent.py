"""A tiny stand-in for a participant's agent, used by the optimization-loop tests.

  python fake_agent.py --input dataset/sample_tickets.csv --labels dataset/sample_output.csv --out out.csv

It copies the true label for each input row (rows without a label get "escalate") and then applies
defects chosen by environment variables:
  FAKE_WRONG=T001,T003   give these ids a wrong decision
  FAKE_FLIP=T002         these ids get a decision that depends on FAKE_SEED (run-to-run noise)
  FAKE_SEED=1            seed for FAKE_FLIP; "auto" takes it from a _r<N> repeat number in --out
  FAKE_CRASH=1           exit 3 with a traceback on stderr, writing nothing
  FAKE_BREAK=1           write the columns in the wrong order (a contract break)
  FAKE_COST=0.05         print "COST: 0.05 tokens=1000" on stdout
"""

import argparse
import csv
import os
import re
import sys

LABELS = ["refund", "deny", "escalate"]


def env_ids(name):
    return {x for x in os.environ.get(name, "").split(",") if x}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.environ.get("FAKE_CRASH"):
        print("Traceback (most recent call last):\nKeyError: 'evidence_ids'", file=sys.stderr)
        return 3
    gold = {r["ticket_id"]: r for r in csv.DictReader(open(a.labels, encoding="utf-8"))}
    wrong, flip = env_ids("FAKE_WRONG"), env_ids("FAKE_FLIP")
    raw_seed = os.environ.get("FAKE_SEED", "0")
    seed = int(re.search(r"_r(\d+)", a.out).group(1)) if raw_seed == "auto" else int(raw_seed)
    rows = []
    for r in csv.DictReader(open(a.input, encoding="utf-8")):
        i = r["ticket_id"]
        g = gold.get(i, {"decision": "escalate", "evidence_ids": "", "justification": f"Escalate: no rule covers {i}."})
        decision = g["decision"]
        if i in wrong:
            decision = LABELS[(LABELS.index(decision) + 1) % 3]
        if i in flip:
            decision = LABELS[seed % 3]
        rows.append([i, decision, g["evidence_ids"], g["justification"]])
    header = ["ticket_id", "decision", "evidence_ids", "justification"]
    if os.environ.get("FAKE_BREAK"):
        header, rows = [header[1], header[0]] + header[2:], [[r[1], r[0]] + r[2:] for r in rows]
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([header] + rows)
    if os.environ.get("FAKE_COST"):
        print(f"COST: {os.environ['FAKE_COST']} tokens=1000")
    return 0


if __name__ == "__main__":
    sys.exit(main())
