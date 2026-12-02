"""Pin the experiment setup: record the checksum of every input the experiment depends on (exp2/common.SETUP_PATHS).

    python exp2/pin_setup.py            # once, after make_cards.py and before the first run
    python exp2/pin_setup.py --repin "reason"   # only on purpose; the reason and the old pin are kept in the history

Every local step (retrieval, build, choose, fill_runbook) refuses to run if anything changed since the pin.
"""
import argparse, datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, SETUP_FILE, setup_hashes, verify_frozen, write_json  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--repin", metavar="REASON")
a = ap.parse_args()
verify_frozen()
old = json.load(open(SETUP_FILE)) if os.path.exists(SETUP_FILE) else None
if old and not a.repin:
    raise SystemExit(f"{os.path.relpath(SETUP_FILE, ROOT)} exists; use --repin \"reason\" to replace it on purpose")
now = setup_hashes()
history = (old or {}).get("history", [])
if old:
    changed = sorted(p for p in set(old["sha256"]) | set(now) if old["sha256"].get(p) != now.get(p))
    history.append({"utc": old["utc"], "replaced_because": a.repin, "changed": changed, "sha256": old["sha256"]})
write_json(SETUP_FILE, {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                        "sha256": now, "history": history})
print(f"pinned {len(now)} files -> {os.path.relpath(SETUP_FILE, ROOT)}" + (f" (re-pin: {a.repin})" if old else ""))
