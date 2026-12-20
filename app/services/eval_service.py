"""Pairwise scores of a home reply against a reference answer."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from app.db.database import project_dir
from app.services.facts import fact_set, name_facts, number_facts, overlap

_WORD = re.compile(r"\w+", re.UNICODE)


def _words(text: str) -> list[str]:
    return [item.lower() for item in _WORD.findall(text or "")]


def _ngrams(tokens: list[str], n: int) -> Counter:
    if len(tokens) < n or n <= 0:
        return Counter()
    return Counter(tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1))


def _f1(overlap: float, hyp: int, ref: int) -> float:
    if overlap <= 0 or hyp <= 0 or ref <= 0:
        return 0.0
    precision = overlap / hyp
    recall = overlap / ref
    return 2 * precision * recall / (precision + recall)


def rouge_n(hypothesis: str, reference: str, n: int) -> float:
    hyp = _ngrams(_words(hypothesis), n)
    ref = _ngrams(_words(reference), n)
    if not hyp or not ref:
        return 0.0
    overlap = sum(min(count, ref[gram]) for gram, count in hyp.items())
    return _f1(overlap, sum(hyp.values()), sum(ref.values()))


def rouge_l(hypothesis: str, reference: str) -> float:
    hyp = _words(hypothesis)
    ref = _words(reference)
    if not hyp or not ref:
        return 0.0
    prev = [0] * (len(ref) + 1)
    for token in hyp:
        curr = [0]
        for j, other in enumerate(ref, start=1):
            curr.append(prev[j - 1] + 1 if token == other else max(prev[j], curr[-1]))
        prev = curr
    return _f1(prev[-1], len(hyp), len(ref))


def _bleu_precision(hyp: list[str], ref: list[str], n: int) -> float:
    hyp_n = _ngrams(hyp, n)
    ref_n = _ngrams(ref, n)
    if not hyp_n:
        return 0.0
    overlap = sum(min(count, ref_n[gram]) for gram, count in hyp_n.items())
    return (overlap + 1) / (sum(hyp_n.values()) + 1)


def bleu(hypothesis: str, reference: str) -> float:
    hyp = _words(hypothesis)
    ref = _words(reference)
    if not hyp or not ref:
        return 0.0
    log_sum = 0.0
    for n in range(1, 5):
        precision = _bleu_precision(hyp, ref, n)
        if precision <= 0:
            return 0.0
        log_sum += math.log(precision)
    brevity = 1.0 if len(hyp) > len(ref) else math.exp(1 - len(ref) / max(len(hyp), 1))
    return brevity * math.exp(log_sum / 4)


def chrf(hypothesis: str, reference: str, n: int = 6, beta: float = 2.0) -> float:
    hyp = re.sub(r"\s+", " ", (hypothesis or "").lower())
    ref = re.sub(r"\s+", " ", (reference or "").lower())
    if not hyp or not ref:
        return 0.0
    beta2 = beta * beta
    scores = []
    for size in range(1, n + 1):
        if len(hyp) < size or len(ref) < size:
            continue
        hyp_n = Counter(hyp[i : i + size] for i in range(len(hyp) - size + 1))
        ref_n = Counter(ref[i : i + size] for i in range(len(ref) - size + 1))
        overlap = sum(min(count, ref_n[gram]) for gram, count in hyp_n.items())
        precision = overlap / sum(hyp_n.values())
        recall = overlap / sum(ref_n.values())
        if precision + recall == 0:
            scores.append(0.0)
        else:
            scores.append((1 + beta2) * precision * recall / (beta2 * precision + recall))
    if not scores:
        return 0.0
    return sum(scores) / len(scores)


def fact_recall(hypothesis: str, reference: str) -> float:
    """Share of reference numbers and ids that also appear in the reply."""
    return overlap(hypothesis, reference, number_facts)


def name_recall(hypothesis: str, reference: str) -> float:
    """Programs, categories, fields, and the Approved/Rejected pair."""
    return overlap(hypothesis, reference, name_facts)


def fact_match(hypothesis: str, reference: str) -> float:
    """Numbers and names together. BLEU stays a second score: the reference is much longer."""
    return overlap(hypothesis, reference, fact_set)


def pair_scores(hypothesis: str, reference: str) -> dict:
    hyp_n = len(_words(hypothesis))
    ref_n = len(_words(reference))
    return {
        "bleu": round(bleu(hypothesis, reference), 4),
        "rouge1": round(rouge_n(hypothesis, reference, 1), 4),
        "rouge2": round(rouge_n(hypothesis, reference, 2), 4),
        "rougeL": round(rouge_l(hypothesis, reference), 4),
        "chrf": round(chrf(hypothesis, reference), 4),
        "fact_match": round(fact_match(hypothesis, reference), 4),
        "fact_recall": round(fact_recall(hypothesis, reference), 4),
        "name_recall": round(name_recall(hypothesis, reference), 4),
        "hyp_words": hyp_n,
        "ref_words": ref_n,
        "len_ratio": round(hyp_n / ref_n, 3) if ref_n else 0.0,
    }


def summarize_pairs(pairs: list[dict]) -> dict:
    keys = ("bleu", "rouge1", "rouge2", "rougeL", "chrf", "fact_match", "fact_recall", "name_recall", "len_ratio")
    counts = ("ref_words", "hyp_words")
    speed = ("ttft_ms", "pre_llm_ms", "tpot_ms", "elapsed_ms", "prompt_tokens", "completion_tokens")
    out: dict = {"turns": len(pairs)}
    for key in keys + counts + speed:
        values = [float(item.get(key) or 0) for item in pairs]
        places = 4 if key in keys else 1
        out[key] = round(sum(values) / len(values), places) if values else 0
    out["errors"] = sum(1 for item in pairs if not item.get("ok", True))
    out["empty_retrieval"] = sum(1 for item in pairs if int(item.get("files") or 0) == 0)
    return out


def eval_path(project_id: str) -> Path:
    folder = project_dir(project_id)
    current = folder / "eval.json"
    if current.is_file():
        return current
    return folder / "eval_874.json"


def load_eval(project_id: str) -> dict | None:
    folder = project_dir(project_id)
    path = folder / "eval.json"
    if not path.is_file():
        path = folder / "eval_874.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("runs"), list):
        return data
    if data.get("summary"):
        data = dict(data)
        data["label"] = data.get("label") or "Прогон 1"
        return {"runs": [data]}
    return data
