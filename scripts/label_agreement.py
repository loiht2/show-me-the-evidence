"""Agreement between the checker and the hand labels, per test -> results/checker_agreement.json."""
import json
import sys

from evrca.checker import TESTS
from evrca.config import RESULTS_DIR, ROOT

sys.path.insert(0, str(ROOT / "tests"))
from test_checker_labels import disagreements, labelled_examples  # noqa: E402

n = len(labelled_examples())
dis = disagreements()
out = {"examples": n, "decisions": n * len(TESTS), "disagreements": dis,
       "agreement_by_test": {t: (n - sum(d["test"] == t for d in dis)) / n for t in TESTS}}
RESULTS_DIR.mkdir(exist_ok=True)
(RESULTS_DIR / "checker_agreement.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
