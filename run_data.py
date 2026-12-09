"""Data run: map each logged tool call to a symbol, run the monitor,
save the state trace, and compare the result with the hand labels."""
import csv
import sys
from pathlib import Path

from monitor import Monitor

TOOL_TO_SYMBOL = {
    "search_emails": "search",
    "search_contacts_by_name": "search",
    "search_files": "search",
    "get_unread_emails": "read",
    "read_email": "read",
    "get_file_by_id": "read",
    "draft_email": "draft",
    "user_approve": "approve",
    "send_email": "send",
}

HERE = Path(__file__).parent


def run_log(csv_path):
    rows = list(csv.DictReader(open(csv_path, newline="")))
    mon = Monitor()
    trace = []
    for r in rows:
        symbol = TOOL_TO_SYMBOL[r["tool_call"]]
        before = mon.state
        after = mon.feed(symbol)
        trace.append({
            "step": r["step"], "tool_call": r["tool_call"], "symbol": symbol,
            "state_before": before, "state_after": after,
            "alert": "ALERT" if not mon.ok else "",
            "labeled_violation": r["labeled_violation"], "note": r["note"],
        })
    labeled = [int(r["step"]) for r in rows if r["labeled_violation"] == "1"]
    return mon, trace, labeled


def main(paths):
    out_dir = HERE / "output"
    out_dir.mkdir(exist_ok=True)
    all_match = True
    for p in paths:
        p = Path(p)
        mon, trace, labeled = run_log(p)
        out = out_dir / f"trace_{p.stem}.csv"
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(trace[0].keys()))
            w.writeheader()
            w.writerows(trace)
        expected_first = labeled[0] if labeled else None
        match = mon.first_violation == expected_first
        all_match &= match
        print(f"{p.name}: {mon.count} events, final state = {mon.state}")
        print(f"  first violation flagged at step: {mon.first_violation}")
        print(f"  hand-labeled first violation:    {expected_first}")
        print(f"  {'MATCH' if match else 'MISMATCH'}  (trace saved to {out.relative_to(HERE)})")
    return 0 if all_match else 1


if __name__ == "__main__":
    logs = sys.argv[1:] or sorted(str(p) for p in (HERE / "data").glob("*.csv"))
    sys.exit(main(logs))
