"""Run one method over a split; resumable (finished incidents are skipped).

  python scripts/run_method.py --method baro
  python scripts/run_method.py --method b2 --model gemini-3.1-flash-lite [--cases re2-ob-0002 ...]
  python scripts/run_method.py --method b2 --model gemini-3.1-flash-lite --retry-errors
"""
import argparse
import asyncio
import json
from pathlib import Path

from evrca.config import RUNS_DIR, SPLITS_DIR, TASKS_DIR


def write_predictions(out_dir: Path) -> None:
    """predictions.jsonl in RCAEval's format, for `rcaeval-agent evaluate`."""
    lines = []
    for p in sorted(out_dir.glob("re2-ob-*.json")):
        rec = json.loads(p.read_text())
        if rec.get("error") and rec["error"]["kind"] in ("api", "bug"):
            continue
        if rec["method"] in ("baro", "mmbaro"):
            ranks = rec["ranks"]
        else:
            r = rec.get("report") or {}
            ranks = [c["component"] for c in r.get("candidates", [])] if r.get("status") == "diagnosed" else []
        if ranks:
            lines.append(json.dumps({"case_id": rec["case_id"], "ranks": ranks, "model": rec["model"]}))
    (out_dir / "predictions.jsonl").write_text("".join(line + "\n" for line in lines))


def out_dir(method: str, model: str, repeat: int | None) -> Path:
    tag = method if method in ("baro", "mmbaro") else model.replace("/", "_")
    if repeat is not None:
        tag += f"__r{repeat}"
    return RUNS_DIR / method / tag


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["baro", "mmbaro", "b2", "b2_cite", "react_checker", "full"], required=True)
    ap.add_argument("--model", default="gemini-3.1-flash-lite")
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--cases", nargs="*")
    ap.add_argument("--max-llm-calls", type=int, default=40)
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--repeat", type=int, default=None, help="repeat index K: write to <tag>__rK (dev only)")
    args = ap.parse_args()
    if args.repeat is not None and args.split == "test":
        raise SystemExit("--repeat is for run-to-run variation on dev only; it cannot be combined with --split test")
    if args.split == "test" and not (SPLITS_DIR / "FROZEN").exists():
        raise SystemExit("the test split stays sealed until the code freeze (splits/FROZEN is missing)")
    ids = args.cases or (SPLITS_DIR / f"{args.split}.txt").read_text().split()
    odir = out_dir(args.method, args.model, args.repeat)
    odir.mkdir(parents=True, exist_ok=True)
    for cid in ids:
        path = odir / f"{cid}.json"
        if path.exists():
            old = json.loads(path.read_text())
            redo = args.retry_errors and old.get("error") and old["error"]["kind"] in ("api", "bug")
            if not redo:
                continue
        if args.method in ("baro", "mmbaro"):
            from evrca import baro
            rec = getattr(baro, f"{args.method}_case")(TASKS_DIR / "cases" / cid)
        else:
            from evrca.runner import run_case
            rec = asyncio.run(run_case(TASKS_DIR / "cases" / cid, args.model, method=args.method,
                                       max_llm_calls=args.max_llm_calls))
        path.write_text(json.dumps(rec, indent=1, default=str))
        err = rec.get("error")
        print(cid, f"ERROR {err['kind']}: {err['type']}" if err else "ok", rec["usage"].get("wall_s"), flush=True)
    write_predictions(odir)


if __name__ == "__main__":
    main()
