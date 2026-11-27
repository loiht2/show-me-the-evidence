"""Dev/test split and the test-set seal (proposal §6).

Labels are read only here and by the scorer; agents never see this file.
"""
import hashlib
import json
from pathlib import Path


def load_answers(path: str | Path) -> dict[str, dict]:
    rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    return {r["case_id"]: r for r in rows}


def repetition(answer: dict) -> int:
    """'checkoutservice_cpu/2' -> 2."""
    return int(answer["source"].rstrip("/").split("/")[-1])


def make_splits(answers: dict[str, dict]) -> tuple[list[str], list[str]]:
    """Dev = repetition 1 of every service x fault pair; test = the rest."""
    dev = sorted(c for c, a in answers.items() if repetition(a) == 1)
    test = sorted(c for c, a in answers.items() if repetition(a) != 1)
    return dev, test


def seal(case_ids: list[str], answers: dict[str, dict]) -> str:
    """SHA-256 over the cases and their labels in canonical order."""
    blob = "\n".join(json.dumps(answers[c], sort_keys=True) for c in sorted(case_ids))
    return hashlib.sha256(blob.encode()).hexdigest()
