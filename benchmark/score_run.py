#!/usr/bin/env python3
"""Score a complete new raw run with the archived language policy and JiWER."""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import unicodedata

from rescore_wer import effective_language, score_payload
from scoring import score_rows
from word_scoring import make_tokenizer


def score(path):
    if unicodedata.unidata_version != '15.0.0':
        raise ValueError('Archived scoring policy requires Python 3.12 / Unicode 15.0.0')
    for name, expected in {'jiwer': '4.0.0', 'rapidfuzz': '4.0.1'}.items():
        if importlib.metadata.version(name) != expected:
            raise ValueError(f'Require {name}=={expected}')
    import jiwer
    blob = path.read_bytes()
    raw = json.loads(blob)
    tokenizer = make_tokenizer(effective_language(raw['summary']))
    result = score_payload(raw, tokenizer, source_path=str(path), source_sha256=hashlib.sha256(blob).hexdigest())
    for key, value in score_rows(raw['samples']).items():
        if not math.isclose(value, raw['summary'][key], rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f'Raw metric differs: {key}')
    refs, hyps = [], []
    for row in result['samples']:
        ref, hyp = ' '.join(row['reference_tokens']), ' '.join(row['hypothesis_tokens'])
        check = jiwer.process_words(ref, hyp)
        if check.substitutions + check.deletions + check.insertions != row['errors']:
            raise ValueError('Independent per-clip edit distance differs')
        refs.append(ref)
        hyps.append(hyp)
    check = jiwer.process_words(refs, hyps)
    if not math.isclose(check.wer, result['summary']['wer'], rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError('Independent corpus WER differs')
    result['source_scope'] = {key: raw.get('meta', {}).get(key) for key in ('scope', 'pilot', 'selection_id', 'deployment_mode')}
    result['independent_jiwer_validation'] = 'passed'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        root = Path(__file__).resolve().parents[1]
        target = args.output.resolve()
        if target == args.input.resolve() or target == root / 'data' or root / 'data' in target.parents:
            raise ValueError('Output cannot replace raw input or write into the preserved archive')
        if target.exists():
            raise ValueError('Output exists; select a new path')
        result = score(args.input)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
        print(f"Scored {result['summary']['samples']} rows, WER {result['summary']['wer']*100:.3f}%; JiWER passed.")
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f'New-run scoring failed: {error}') from error


if __name__ == '__main__':
    main()
