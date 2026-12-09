"""Run-to-run variation on dev: the main run (r0) and the repeats r1, r2 of each method.

Writes results/dev_repeats.{json,md}. Repeats are made with
  scripts/run_queue.sh <method> dev --repeat <k>
"""
import json
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import score_run  # noqa: E402

from evrca.config import ANSWERS_PATH, MANIFEST_PATH, RESULTS_DIR, RUNS_DIR, SPLITS_DIR  # noqa: E402
from evrca.graph import calls_edges  # noqa: E402
from evrca.scorer import compare  # noqa: E402
from evrca.splits import load_answers  # noqa: E402

MODEL = "gemini-3.1-flash-lite"
METHODS = ("react_checker", "full")
REPEATS = (0, 1, 2)


def tag(k: int) -> str:
    return MODEL if k == 0 else f"{MODEL}__r{k}"


def main() -> None:
    ids = (SPLITS_DIR / "dev.txt").read_text().split()
    answers, edges = load_answers(ANSWERS_PATH), calls_edges(MANIFEST_PATH)
    runs, out = {}, {"runs": [], "variation": {}, "full_vs_react_checker": []}
    for meth in METHODS:
        for k in REPEATS:
            d = RUNS_DIR / meth / tag(k)
            if not d.exists():
                continue
            scores, _ = score_run(d, ids, answers, edges)
            if not scores:
                continue
            runs[(meth, k)] = {s.case_id: s for s in scores}
            out["runs"].append({"method": meth, "repeat": k, "n": len(scores),
                                "ac1": sum(s.ac1 for s in scores), "ev_ac1": sum(bool(s.ev_ac1) for s in scores)})
    for meth in METHODS:
        ks = [k for k in REPEATS if (meth, k) in runs]
        if len(ks) < 2:
            continue
        common = sorted(set.intersection(*(set(runs[(meth, k)]) for k in ks)))
        changed = [c for c in common if len({tuple(runs[(meth, k)][c].top[:1]) for k in ks}) > 1]
        flipped = [c for c in common if len({runs[(meth, k)][c].ac1 for k in ks}) > 1]
        pairs = []
        for a, b in combinations(ks, 2):
            cm = set(runs[(meth, a)]) & set(runs[(meth, b)])
            pairs.append({"a": a, "b": b, "n": len(cm),
                          "top1_differs": sum(runs[(meth, a)][c].top[:1] != runs[(meth, b)][c].top[:1] for c in cm)})
        out["variation"][meth] = {"repeats": ks, "n_common": len(common), "top1_changed": changed,
                                  "ac1_flipped": flipped, "pairs": pairs}
    for k in REPEATS:
        if ("full", k) in runs and ("react_checker", k) in runs:
            cm = sorted(set(runs[("full", k)]) & set(runs[("react_checker", k)]))
            c = compare([runs[("full", k)][x] for x in cm], [runs[("react_checker", k)][x] for x in cm], "ac1")
            out["full_vs_react_checker"].append({"repeat": k, **c})

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "dev_repeats.json").write_text(json.dumps(out, indent=1, default=str))
    md = ["# Run-to-run variation on dev (n = 30, temperature 0)", "",
          "| Method | Repeat | Scored | AC@1 | EV-AC@1 |", "|---|---|---|---|---|"]
    md += [f"| {r['method']} | r{r['repeat']} | {r['n']} | {r['ac1']} | {r['ev_ac1']} |" for r in out["runs"]]
    md += [""]
    for meth, v in out["variation"].items():
        md.append(f"- {meth} (runs {', '.join('r' + str(k) for k in v['repeats'])}): the top-1 answer changes in "
                  f"{len(v['top1_changed'])} of the {v['n_common']} incidents scored in every run "
                  f"({', '.join(v['top1_changed']) or 'none'}); correctness changes in {len(v['ac1_flipped'])}.")
    md += ["", "Full agent vs ReAct + checker on AC@1, same repeat index:", ""]
    for c in out["full_vs_react_checker"]:
        md.append(f"- r{c['repeat']}: n = {c['n']}, wins {c['a_only']}, losses {c['b_only']}, "
                  f"net {c['a_only'] - c['b_only']:+d}, Newcombe 95% CI [{c['ci95'][0]:.3f}, {c['ci95'][1]:.3f}], "
                  f"exact McNemar p = {c['p_value']:.3f}")
    (RESULTS_DIR / "dev_repeats.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
