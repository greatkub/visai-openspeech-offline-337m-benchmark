"""VISAI WER scoring library; use benchmark/score_run.py for new-run CLI scoring."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Any

from scoring import NORMALIZATION, positive_number
from word_scoring import WordTokenizer, aggregate_word_counts, align_words, profile_sha256

def effective_language(summary: dict[str, Any]) -> str:
    dataset, config = summary.get("dataset"), summary.get("dataset_config")
    if dataset == "google/fleurs" and config in {"th_th", "en_us"}:
        language = "th" if config == "th_th" else "en"
    elif dataset in {"typhoon-ai/TVSpeech", "nectec/LOTUSDIS"}:
        language = "th"
    else:
        raise ValueError(f"No declared WER language profile for dataset/config {dataset!r}/{config!r}")
    if summary.get("language") is not None and summary["language"] != language:
        raise ValueError("Explicit source language conflicts with its dataset/config")
    return language

def validate_source(payload: dict[str, Any], language: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Reject incomplete input runs before scoring word errors."""
    if not isinstance(payload, dict):
        raise ValueError("Source must be a JSON object")
    summary, rows = payload.get("summary"), payload.get("samples")
    if not isinstance(summary, dict) or not isinstance(rows, list) or not rows:
        raise ValueError("Source needs a summary and nonempty samples list")
    if not isinstance(summary.get("model"), str) or not summary["model"]:
        raise ValueError("Source model is missing")
    if type(summary.get("seed")) is not int or not summary.get("dataset_split"):
        raise ValueError("Source needs integer seed and dataset_split")
    if summary.get("normalization") != NORMALIZATION:
        raise ValueError("Source does not identify the archived CER scorer")
    if effective_language(summary) != language:
        raise ValueError(f"Cannot score this dataset with the {language} profile")
    for key, expected in (("requested_samples", len(rows)), ("successful_samples", len(rows)), ("failed_samples", 0)):
        if type(summary.get(key)) is not int or summary[key] != expected:
            raise ValueError(f"Source {key} does not match a complete successful run")
    indices = []
    for row in rows:
        if not isinstance(row, dict) or "error" in row:
            raise ValueError("Failed/malformed source samples are rejected, never dropped")
        if type(row.get("dataset_index")) is not int or row["dataset_index"] < 0:
            raise ValueError("Each sample needs a nonnegative integer dataset_index")
        indices.append(row["dataset_index"])
        if any(not isinstance(row.get(key), str) for key in ("reference", "hypothesis")):
            raise ValueError("Each sample needs reference and hypothesis text")
        positive_number(row.get("duration_seconds"), "duration_seconds")
        positive_number(row.get("latency_seconds"), "latency_seconds")
    if len(set(indices)) != len(indices):
        raise ValueError("Duplicate dataset indices are rejected")
    return summary, rows

def score_payload(payload: dict[str, Any], tokenizer: WordTokenizer,
                  *, source_path: str = "", source_sha256: str = "") -> dict[str, Any]:
    summary, rows = validate_source(payload, tokenizer.language)
    scored = []
    for row in rows:
        reference = tokenizer.tokenize(row["reference"])
        hypothesis = tokenizer.tokenize(row["hypothesis"])
        item = {key: row[key] for key in ("dataset_index", "duration_seconds", "mic", "speaker_id") if key in row}
        item.update(reference_sha256=hashlib.sha256(row["reference"].encode("utf-8")).hexdigest(),
                    reference_tokens=reference, hypothesis_tokens=hypothesis, **align_words(reference, hypothesis))
        scored.append(item)
    output: dict[str, Any] = {
        "schema_version": 1, "artifact_type": "word-error-rescore",
        "source_path": source_path, "source_sha256": source_sha256,
        "scoring_profile": tokenizer.metadata, "scoring_profile_sha256": profile_sha256(tokenizer),
        "summary": {key: summary[key] for key in ("dataset", "dataset_config", "dataset_split", "dataset_revision", "model", "seed") if key in summary},
        "samples": scored,
    }
    output["summary"].update(language=tokenizer.language, **aggregate_word_counts(scored))
    if summary["dataset"] == "nectec/LOTUSDIS":
        groups: dict[str, dict[str, list[dict[str, Any]]]] = {
            "by_mic": defaultdict(list), "by_overlap": defaultdict(list),
            "by_mic_and_overlap": defaultdict(list),
        }
        for item in scored:
            if "mic" not in item or "speaker_id" not in item:
                raise ValueError("LOTUSDIS subgroup reporting requires mic and speaker_id for every sample")
            mic = str(item["mic"])
            overlap = "overlap" if "&" in str(item["speaker_id"]) else "single_speaker"
            groups["by_mic"][mic].append(item)
            groups["by_overlap"][overlap].append(item)
            groups["by_mic_and_overlap"][f"{mic}/{overlap}"].append(item)
        output.update({name: {key: aggregate_word_counts(items) for key, items in sorted(group.items())}
                       for name, group in groups.items()})
    return output


if __name__ == "__main__":
    raise SystemExit("Use benchmark/score_run.py to score a new VISAI run, or scripts/verify_data.py to verify this archive.")
