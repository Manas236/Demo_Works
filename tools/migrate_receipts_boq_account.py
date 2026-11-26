"""
tools/migrate_receipts_boq_account.py: put every receipt on its BOQ's account
=============================================================================

CLIENT_CHANGES.md §0 ninety-second block (26 November 2026, prod hotfix). A
receipt is now recorded against the BOQ (the whole revision chain), optionally
tagged to one RA bill, and carries a type and three deduction figures. Every
receipt written before the block was against one RA bill. This gives each one:

  * `boq_id` / `boq_ref` from ITS RA bill, when it lacks them;
  * `type: "against_bills"`, which is what every one of them was;
  * `tds`, `retention_held`, `other_deduction` = 0.0 and `other_note` = "";
  * `write_off` = 0.0 when absent (A5's own default).

It never touches `amount`, an existing `write_off`, the RA tag (`ra_id`,
`ra_ref`, `ra_no`, `leg`) or any RA bill. Through the app's own store
functions (`db.load_into()`, `db.sync()`), never raw SQL.

* **Dry run is the default.** It prints what would change and writes nothing.
* `--write` applies it and saves through `db.sync()`.
* `--expect FILE` (a Step 1 capture.json) compares every chain's outstanding
  after the change with the captured figure, to the paisa, and exits 2 on any
  mismatch WITHOUT writing.
* **Idempotent.** A receipt that already carries every field is not touched;
  a second `--write` changes nothing.
* **Run with the service STOPPED** (it is one writer, like the app).

    python tools/migrate_receipts_boq_account.py                  # dry run
    python tools/migrate_receipts_boq_account.py --expect cap.json --write

Take a backup first: `python tools/backup_db.py --label pre-receipts-account`.
"""

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from store import STORE  # noqa: E402

DEFAULTS = (("type", "against_bills"), ("tds", 0.0), ("retention_held", 0.0),
            ("other_deduction", 0.0), ("other_note", ""), ("write_off", 0.0))


def plan(store: dict) -> list:
    """`[(receipt_id, {field: new value})]` — what `migrate()` would set."""
    bills = store.get("ra_bills") or {}
    out = []
    for rid, r in sorted((store.get("receipts") or {}).items()):
        if not isinstance(r, dict):
            continue
        sets = {}
        bill = bills.get(str(r.get("ra_id") or "")) or {}
        if not r.get("boq_id") and bill.get("boq_id"):
            sets["boq_id"] = str(bill["boq_id"])
        if not r.get("boq_ref") and bill.get("boq_ref"):
            sets["boq_ref"] = str(bill["boq_ref"])
        for k, v in DEFAULTS:
            if k not in r:
                sets[k] = v
        if sets:
            out.append((rid, sets))
    return out


def migrate(store: dict) -> int:
    """Apply `plan()` in place; returns how many receipts changed."""
    p = plan(store)
    for rid, sets in p:
        store["receipts"][rid].update(sets)
    return len(p)


def chain_balances(store_unused=None) -> dict:
    """`{tip boq ref: outstanding}` per chain, by the live account rule."""
    import ra as RA
    boqs = STORE.get("boqs") or {}
    out, seen = {}, set()
    for bid in sorted(boqs):
        tip = RA.latest_revision(bid) or bid
        if tip in seen:
            continue
        seen.add(tip)
        out[tip] = RA.account_of(tip)["outstanding"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="apply (default: dry run)")
    ap.add_argument("--expect", help="a Step 1 capture.json to check balances against")
    args = ap.parse_args()

    import db
    if not db.init():
        print(f"  !! persistence is not live - {db.status()}")
        return 1
    loaded = db.load_into(STORE)
    print(f"loaded {loaded} records from {db.CONFIG['name']}")

    p = plan(STORE)
    print(f"{'WRITING' if args.write else 'DRY RUN'}: "
          f"{len(STORE.get('receipts') or {})} receipt(s), {len(p)} to change")
    for rid, sets in p:
        print(f"  {rid}: " + ", ".join(f"{k}={v!r}" for k, v in sorted(sets.items())))
    migrate(STORE)

    bad = []
    if args.expect:
        cap = json.loads(pathlib.Path(args.expect).read_text(encoding="utf8"))
        live = chain_balances()
        for c in cap.get("chains") or []:
            ids = list(c.get("boq_ids") or [])
            tips = [t for t in live if t in ids]
            want = round(float(c.get("outstanding_app") or 0.0), 2)
            got = round(float(live[tips[0]]), 2) if tips else None
            ok = got is not None and abs(want - got) < 0.005
            name = " / ".join(c.get("boq_refs") or ids)
            print(f"  balance {name}: captured {want:,.2f}  now "
                  f"{'(chain missing)' if got is None else f'{got:,.2f}'}  "
                  f"{'OK' if ok else 'MISMATCH'}")
            if not ok:
                bad.append(name)
        if bad:
            print(f"!! {len(bad)} chain(s) disagree with the capture. NOTHING WRITTEN.")
            return 2
        print("balance check: every chain equals the capture to the paisa")

    if not args.write:
        print("dry run - nothing written. Re-run with --write to apply.")
        return 0
    res = db.sync(STORE)
    print(f"saved: {res['written']} written, {res['deleted']} deleted, "
          f"failed: {res['failed'] or 'none'}")
    return 0 if not res["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
