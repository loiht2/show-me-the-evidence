"""Score every run under runs/ on a split; write results/<split>_baseline.{json,md}."""
import argparse
import json

from evrca.checker import check_report
from evrca.config import (ALERT_SERVICE, ANSWERS_PATH, MANIFEST_PATH, RESULTS_DIR, RUNS_DIR, SPLITS_DIR,
                          TASKS_DIR)
from evrca.evidence import EvidenceLog
from evrca.graph import calls_edges, hop_distance
from evrca.runner_parse import parse_report
from evrca.scorer import compare, score_case, slice_by, summarize
from evrca.snapshot import Snapshot
from evrca.splits import load_answers


def score_run(run_dir, ids, answers, edges):
    scores, skipped = [], []
    for cid in ids:
        p = run_dir / f"{cid}.json"
        if not p.exists():
            skipped.append({"case_id": cid, "kind": "missing"})
            continue
        rec = json.loads(p.read_text())
        err = rec.get("error")
        if err and err["kind"] in ("api", "bug"):      # never scored as a diagnosis
            skipped.append({"case_id": cid, "kind": err["kind"]})
            continue
        a = answers[cid]
        hop = hop_distance(edges, ALERT_SERVICE, a["service"])
        if rec["method"] in ("baro", "mmbaro"):
            scores.append(score_case(cid, rec["ranks"], a, hop, usage=rec.get("usage"), cites=False))
            continue
        report = parse_report(rec.get("report"))
        verdict = None
        if report is not None:
            verdict = check_report(report, EvidenceLog.from_list(rec["evidence"]), Snapshot(TASKS_DIR / "cases" / cid))
        diagnosed = report is not None and report.status == "diagnosed" and bool(report.candidates)
        ranks = [c.component for c in report.candidates] if diagnosed else []
        scores.append(score_case(cid, ranks, a, hop, verdict=verdict, usage=rec.get("usage"),
                                 abstained=not diagnosed))
    return scores, skipped


def fmt(r):
    if r is None:
        return "n/a"
    return f"{r['rate']:.2f} ({r['k']}/{r['n']}) [{r['ci95'][0]:.2f}, {r['ci95'][1]:.2f}]"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    args = ap.parse_args()
    ids = (SPLITS_DIR / f"{args.split}.txt").read_text().split()
    answers, edges = load_answers(ANSWERS_PATH), calls_edges(MANIFEST_PATH)
    runs = {f"{d.parent.name}/{d.name}": d for d in sorted(RUNS_DIR.glob("*/*")) if d.is_dir()}
    out, all_scores = {}, {}
    for name, d in runs.items():
        scores, skipped = score_run(d, ids, answers, edges)
        all_scores[name] = scores
        out[name] = {"summary": summarize(scores), "skipped": skipped,
                     "by_fault": slice_by(scores, "fault"), "by_hop": slice_by(scores, "hop"),
                     "cases": [s.to_dict() for s in scores]}
    if "baro/baro" in all_scores:
        for name, scores in all_scores.items():
            if name != "baro/baro":
                out[name]["vs_baro_ac1"] = compare(scores, all_scores["baro/baro"])
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / f"{args.split}_baseline.json").write_text(json.dumps(out, indent=1, default=str))

    md = [f"# {args.split} results (RE2-OB, n = {len(ids)})", "",
          "| Method | AC@1 [95% CI] | EV-AC@1 [95% CI] | AC@3 | Abstain | p95 time (s) | Tokens / incident | Skipped |",
          "|---|---|---|---|---|---|---|---|"]
    for name, r in out.items():
        s = r["summary"]
        p95 = "—" if s["p95_wall_s"] is None else f"{s['p95_wall_s']:.1f}"
        tok = "—" if s["mean_tokens"] is None else f"{s['mean_tokens']:,.0f}"
        md.append(f"| {name} | {fmt(s['AC@1'])} | {fmt(s['EV-AC@1'])} | {s['AC@3']['rate']:.2f} | "
                  f"{s['abstain']['k']} | {p95} | {tok} | {len(r['skipped'])} |")
    for key in ("by_fault", "by_hop"):
        cols = sorted(set().union(*(r[key].keys() for r in out.values())))
        md += ["", f"## AC@1 {key.replace('_', ' ')}", "", "| Method | " + " | ".join(cols) + " |",
               "|---|" + "---|" * len(cols)]
        for name, r in out.items():
            cells = [f"{r[key][c]['AC@1']['k']}/{r[key][c]['AC@1']['n']}" if c in r[key] else "—" for c in cols]
            md.append(f"| {name} | " + " | ".join(cells) + " |")
    for name, r in out.items():
        if "vs_baro_ac1" in r:
            c = r["vs_baro_ac1"]
            md.append(f"\nMcNemar {name} vs BARO (AC@1): only {name} right = {c['a_only']}, "
                      f"only BARO right = {c['b_only']}, p = {c['p_value']:.3f}")
    (RESULTS_DIR / f"{args.split}_baseline.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
