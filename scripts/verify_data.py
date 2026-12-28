#!/usr/bin/env python3
"""Verify the self-contained archive without audio, model weights, or a GPU."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import random
import re
import sys
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmark'))
from scoring import NORMALIZATION, score_rows
from rescore_wer import score_payload
from word_scoring import make_tokenizer

MODEL = 'VISAI-AI/visai-openspeech-offline-flash-preview'
MODEL_REVISION = '3305a4c99d3a6d33aa0a28a1faa88b3fd78959f5'
SERVER_COMMIT = '0e972c61dd02bb498faddd049de19e304f999ffe'
MODES = ('flash', 'normal', 'performance')
EXPECTED = {
    'fleurs-th': ('google/fleurs', 'th_th', 'th', 1021, 1021),
    'tvspeech': ('typhoon-ai/TVSpeech', None, 'th', 570, 570),
    'lotusdis-1000': ('nectec/LOTUSDIS', None, 'th', 1000, 27580),
    'fleurs-en-us-full': ('google/fleurs', 'en_us', 'en', 647, 647),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def data_file(relative):
    path = Path(relative)
    require(not path.is_absolute() and '..' not in path.parts and path.parts and path.parts[0] == 'data',
            f'Unsafe data path: {relative}')
    resolved = (ROOT / path).resolve()
    require(resolved.is_relative_to((ROOT / 'data').resolve()), f'Data path escapes the archive: {relative}')
    return resolved


def read(relative):
    return json.loads(data_file(relative).read_text(encoding='utf-8'))


def sha(relative):
    return hashlib.sha256(data_file(relative).read_bytes()).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + '\n'


def require_close(actual, expected, label):
    require(type(actual) in (float, int) and math.isfinite(actual)
            and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12), f'{label} differs')


def validate_manifest(selection, manifest):
    key = selection['key']
    expected = EXPECTED[key]
    require((selection['dataset'], selection['dataset_config'], selection['language'], selection['count'],
             selection['upstream_rows']) == expected, f'Unexpected catalog identity: {key}')
    require(tuple(manifest.get(k) for k in ('dataset', 'dataset_config', 'dataset_split', 'dataset_revision', 'seed', 'sample_count'))
            == (expected[0], expected[1], 'test', selection['dataset_revision'], 20260816, expected[3]),
            f'Manifest identity differs: {key}')
    require(manifest.get('language', expected[2]) == expected[2], 'Manifest language differs')
    indices = list(range(expected[4]))
    random.Random(20260816).shuffle(indices)
    require(manifest['indices'] == indices[:expected[3]], f'Original seeded selection differs: {key}')
    hashes = manifest['reference_sha256']
    require(len(hashes) == expected[3] and all(isinstance(v, str) and re.fullmatch(r'[0-9a-f]{64}', v) for v in hashes),
            'Reference hashes must cover the entire selection')


def validate_rows(raw, manifest, model, language, *, historical=None):
    summary, rows = raw['summary'], raw['samples']
    count = manifest['sample_count']
    require(summary['model'] == model and summary.get('language', language) == language, 'Wrong model or language')
    for key in ('dataset', 'dataset_config', 'dataset_split', 'seed'):
        require(summary.get(key) == manifest.get(key), f'Run {key} differs')
    require(summary.get('dataset_revision') in (None, manifest['dataset_revision']), 'Conflicting historical dataset revision')
    require(summary['normalization'] == NORMALIZATION, 'CER scorer declaration differs')
    require(all(type(summary.get(k)) is int for k in ('requested_samples', 'successful_samples', 'failed_samples'))
            and summary['requested_samples'] == summary['successful_samples'] == len(rows) == count
            and summary['failed_samples'] == 0, 'Incomplete run; failed or missing samples cannot be dropped')
    require([r['dataset_index'] for r in rows] == manifest['indices'], 'Wrong manifest order, duplicate or missing row')
    if historical is not None:
        require(len(historical) == count, 'Historical selection length differs')
    for position, (row, ref_hash) in enumerate(zip(rows, manifest['reference_sha256']), start=1):
        require('error' not in row and row.get('position') == position, 'Failed or out-of-order row')
        require(isinstance(row.get('reference'), str) and isinstance(row.get('hypothesis'), str), 'Reference/hypothesis must be text')
        require(hashlib.sha256(row['reference'].encode()).hexdigest() == ref_hash, 'Reference text changed')
        for key in ('duration_seconds', 'latency_seconds'):
            value = row.get(key)
            require(type(value) in (float, int) and math.isfinite(value) and value > 0, f'Invalid {key}')
        if historical is not None:
            old = historical[position-1]
            require(row['reference'] == old['reference'] and row['dataset_index'] == old['dataset_index'], 'Historical reference differs')
            require(math.isclose(row['duration_seconds'], old['duration_seconds'], rel_tol=0, abs_tol=1e-6), 'Historical duration differs')
            for key in ('mic', 'speaker_id'):
                require(row.get(key) == old.get(key), f'Historical {key} differs')


def expected_params(mode, language):
    require(mode in MODES, 'Unknown mode')
    result = {'mode': 'ctc' if mode == 'flash' else 'decoder', 'precision': 'fp32', 'timestamps': 'none'}
    if mode != 'flash':
        result.update(decode='beam' if mode == 'performance' else 'greedy', lang=language, itn='false', pnc='false')
    return result


def validate_visai(raw, run, selection, manifest):
    meta, mode = raw['meta'], run['mode']
    identity = meta['run_identity']
    params = expected_params(mode, selection['language'])
    require(meta['model_revision'] == MODEL_REVISION and meta['server_commit'] == SERVER_COMMIT, 'Model/server is not pinned')
    require(meta['deployment_mode'] == mode and not meta['pilot'], 'Wrong mode or pilot scope')
    scope = 'full-test647' if selection['language'] == 'en' else 'full-manifest'
    require(meta['scope'] == identity['scope'] == scope and identity['selection_id'] == selection['key'], 'Wrong full selection scope')
    require(meta['request_parameters'] == identity['request_params'] == params, 'Wrong decoding request parameters')
    require(meta['word_boost'] is None and identity['word_boost'] is None, 'Unexpected word boost')
    require(identity['beam'] == (4 if mode == 'performance' else None), 'Beam width differs')
    require(identity['selected_samples'] == identity['full_manifest_samples'] == selection['count'], 'Truncated selection identity')
    require(identity['manifest_sha256'] == sha(selection['manifest'])
            and identity['historical_baseline_sha256'] == sha(selection['baseline']['raw']), 'Input identity hashes differ')
    health, help_info = meta['server_preflight']['health'], meta['server_preflight']['help']['server']
    require(health['device'] == identity['server_device'] == 'cuda' and health['model'] == MODEL and health['share_encoder'] is True,
            'Archived CUDA/shared encoder runtime differs')
    require(help_info['word_boost_modes'] == [], 'Word boost was enabled')
    require(raw['summary']['dataset_revision'] == selection['dataset_revision'], 'New-run dataset revision differs')
    prepared = [{k: v for k, v in row.items() if k not in ('hypothesis', 'latency_seconds', 'server_response')}
                for row in raw['samples']]
    require(hashlib.sha256(json.dumps(prepared, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
            == identity['inputs_sha256'], 'Input fingerprint differs')
    for row in raw['samples']:
        require(isinstance(row['audio_sha256'], str) and re.fullmatch('[0-9a-f]{64}', row['audio_sha256']), 'Missing audio checksum')
        response = row['server_response']
        require(response['text'] == row['hypothesis'] and response['mode'] == params['mode'] and response['precision'] == 'fp32',
                'Response differs from the saved hypothesis/setup')
        if mode != 'flash':
            require(response['decode'] == params['decode'], 'Response decoder differs')
        require(math.isclose(response['audio_seconds'], row['duration_seconds'], rel_tol=0, abs_tol=0.002), 'Possible audio truncation')
    content = data_file(run['journal']).read_bytes()
    require(hashlib.sha256(content).hexdigest() == meta['journal_sha256'] and content.endswith(b'\n'), 'Journal checksum/truncation differs')
    events = [json.loads(line) for line in content.splitlines()]
    require(events[0] == {'kind': 'identity', 'identity': identity}, 'Journal identity differs')
    require(all(event['kind'] in ('identity', 'warmup', 'sample') for event in events), 'Journal contains a failed attempt')
    require([event['row'] for event in events if event['kind'] == 'sample'] == raw['samples'], 'Journal rows differ')
    warmups = [event for event in events if event['kind'] == 'warmup']
    require(len(warmups) == 2 and warmups == meta['warmup_requests'], 'Expected two excluded warm-ups')
    require(len(events) == selection['count'] + 3, 'Unexpected journal events')


def require_same_audio(left, right):
    require([row['audio_sha256'] for row in left] == [row['audio_sha256'] for row in right], 'Input audio differs across modes')


def validate_paired_prefix(raw, parent):
    require(len(raw['samples']) == 100 and raw['samples'] == parent['samples'][:100]
            and raw['meta']['no_additional_inference'] is True,
            'Paired100 is not an unchanged saved-request prefix')


def validate_metrics(raw):
    for key, value in score_rows(raw['samples']).items():
        require_close(raw['summary'][key], value, f'Recomputed {key}')


def validate_wer(raw, raw_path, saved, tokenizer, process_words):
    require(saved['source_sha256'] == sha(raw_path), 'WER source checksum differs')
    computed = score_payload(raw, tokenizer, source_path=saved['source_path'], source_sha256=sha(raw_path))
    require(computed == saved, f'WER/token/S/D/I/profile or subgroup recomputation differs: {raw_path}')
    refs, hyps = [], []
    for row in saved['samples']:
        ref, hyp = ' '.join(row['reference_tokens']), ' '.join(row['hypothesis_tokens'])
        result = process_words(ref, hyp)
        require(result.substitutions + result.deletions + result.insertions == row['errors'], 'Independent word edit distance differs')
        refs.append(ref)
        hyps.append(hyp)
    corpus = process_words(refs, hyps)
    require(corpus.substitutions + corpus.deletions + corpus.insertions == saved['summary']['errors'], 'Independent corpus edit count differs')
    require_close(corpus.wer, saved['summary']['wer'], 'Independent corpus WER')
    return {'raw': raw_path, 'model': raw['summary']['model'], 'language': tokenizer.language,
            'rows': len(raw['samples']), 'reference_words': saved['summary']['reference_words'],
            'errors': saved['summary']['errors'], 'wer': corpus.wer, 'status': 'passed'}


def metric_record(entry):
    raw, wer = read(entry['raw']), read(entry['wer'])
    summary, words = raw['summary'], wer['summary']
    return {**entry, 'raw_path': entry['raw'], 'wer_path': entry['wer'],
            **({'journal_path': entry['journal']} if 'journal' in entry else {}),
            'model': summary['model'], 'samples': len(raw['samples']),
            **{key: words[key] for key in ('wer', 'reference_words', 'substitutions', 'deletions', 'insertions', 'errors')},
            **{key: summary[key] for key in ('raw_cer', 'normalized_cer', 'total_audio_seconds', 'total_request_seconds',
                                            'real_time_factor', 'latency_p50_seconds', 'latency_p95_seconds')},
            'audio_seconds_per_request_second': summary['audio_seconds_per_wall_second'],
            'empty_outputs': sum(not row['hypothesis'].strip() for row in raw['samples']),
            'outputs_with_thai_characters': sum(bool(re.search('[\u0e00-\u0e7f]', row['hypothesis'])) for row in raw['samples']),
            'clips_with_wer_over_100_percent': sum(row['wer'] is not None and row['wer'] > 1 for row in wer['samples'])}


def build_summary(catalog):
    selections = []
    for selection in catalog['selections']:
        selections.append({**{k: v for k, v in selection.items() if k not in ('baseline', 'runs')},
                           'baseline': metric_record(selection['baseline']),
                           'modes': [metric_record(run) for run in selection['runs']]})
    paired = catalog['paired100']
    return {'schema_version': 1, 'model': MODEL, 'model_revision': MODEL_REVISION, 'server_commit': SERVER_COMMIT,
            'source_datasets': 3, 'selections_count': 4, 'languages': ['th', 'en'], 'selected_rows_per_mode': 3238,
            'visai_modes': list(MODES), 'new_visai_runs': 12, 'new_visai_predictions': 9714,
            'paired100_additional_inference': False, 'paired100_derived_visai_rows': 300,
            'selections': selections,
            'paired100': {**{k: v for k, v in paired.items() if k not in ('baselines', 'runs')},
                          'baselines': [metric_record(entry) for entry in paired['baselines']],
                          'modes': [metric_record(entry) for entry in paired['runs']]}}


def validate_copied_files():
    provenance = read('data/provenance/copied-artifacts.json')
    seen = set()
    for item in provenance['copied_files']:
        require(item['path'] not in seen, 'Duplicate copied artifact path')
        require(sha(item['path']) == item['sha256'], f'Copied source bytes changed: {item["path"]}')
        seen.add(item['path'])
    require(len(seen) == 100, 'Expected exactly the declared 100 preserved source artifacts')
    return seen


def generate():
    require(sys.version_info[:2] == (3, 12), 'Use Python 3.12 for the archived Unicode 15.0.0 profiles')
    versions = {'jiwer': '4.0.0', 'rapidfuzz': '4.0.1'}
    for package, value in versions.items():
        require(importlib.metadata.version(package) == value, f'Require {package}=={value}')
    import jiwer
    validate_copied_files()
    catalog = read('data/catalog.json')
    require(catalog['model'] == MODEL and catalog['model_revision'] == MODEL_REVISION
            and catalog['server_commit'] == SERVER_COMMIT, 'Catalog model/version differs')
    require([s['key'] for s in catalog['selections']] == list(EXPECTED), 'Expected exactly four selections')
    tokenizers = {language: make_tokenizer(language) for language in ('th', 'en')}
    checks, full_english = [], None
    for selection in catalog['selections']:
        manifest = read(selection['manifest'])
        validate_manifest(selection, manifest)
        baseline = selection['baseline']
        old = read(baseline['raw'])
        validate_rows(old, manifest, baseline['model'], selection['language'])
        validate_metrics(old)
        checks.append({'kind': 'historical', **validate_wer(old, baseline['raw'], read(baseline['wer']), tokenizers[selection['language']], jiwer.process_words)})
        require([run['mode'] for run in selection['runs']] == list(MODES), 'Expected all three distinct modes')
        first = None
        for run in selection['runs']:
            raw = read(run['raw'])
            validate_rows(raw, manifest, MODEL, selection['language'], historical=old['samples'])
            validate_visai(raw, run, selection, manifest)
            validate_metrics(raw)
            if first is not None:
                require_same_audio(first, raw['samples'])
            first = raw['samples']
            checks.append({'kind': 'new-visai', **validate_wer(raw, run['raw'], read(run['wer']), tokenizers[selection['language']], jiwer.process_words)})
        if selection['language'] == 'en':
            full_english = selection
    paired = catalog['paired100']
    manifest = read(paired['manifest'])
    full_manifest = read(full_english['manifest'])
    require(paired['count'] == 100 and paired['no_additional_inference'] is True
            and manifest['sample_count'] == 100 and manifest['indices'] == full_manifest['indices'][:100]
            and manifest['reference_sha256'] == full_manifest['reference_sha256'][:100], 'Original paired100 prefix differs')
    old_full = read(full_english['baseline']['raw'])
    for baseline in paired['baselines']:
        raw = read(baseline['raw'])
        validate_rows(raw, manifest, baseline['model'], 'en', historical=old_full['samples'][:100])
        validate_metrics(raw)
        if baseline['model'] == 'typhoon-ai/typhoon-whisper-large-v3':
            require(raw['samples'] == old_full['samples'][:100], 'Published Typhoon prefix changed')
            require(raw['selection_provenance']['parent_result_sha256'] == sha(full_english['baseline']['raw']), 'Full647 parent lineage differs')
        checks.append({'kind': 'historical-paired', **validate_wer(raw, baseline['raw'], read(baseline['wer']), tokenizers['en'], jiwer.process_words)})
    require([run['mode'] for run in paired['runs']] == list(MODES), 'Expected three derived paired modes')
    for run in paired['runs']:
        raw, parent = read(run['raw']), read(run['parent_raw'])
        validate_rows(raw, manifest, MODEL, 'en', historical=old_full['samples'][:100])
        validate_paired_prefix(raw, parent)
        require(raw['meta']['source_full_raw_sha256'] == sha(run['parent_raw']), 'Paired parent SHA differs')
        validate_metrics(raw)
        checks.append({'kind': 'derived-paired', **validate_wer(raw, run['raw'], read(run['wer']), tokenizers['en'], jiwer.process_words)})
    for language, entries in catalog['runtime'].items():
        env = read(entries['runtime-environment.json'])
        require(env['model_revision'] == MODEL_REVISION and env['packages']['onnxruntime-gpu'] == '1.32.0', 'Runtime version differs')
        engines = read(entries['loaded-engines.json'])['engines']
        require(len(engines) == 3 and all(e['encoder_graph'] == 'encoder5' and e['precision'] == 'fp32'
                                       and e['word_boost'] is False and e['lang'] == ('th' if language == 'thai' else 'en')
                                       for e in engines), 'Loaded engine settings differ')
        for engine in engines:
            for session in engine['sessions'].values():
                require(session['providers'][0] == 'CUDAExecutionProvider'
                        and session['provider_options']['CUDAExecutionProvider']['use_tf32'] == '1', 'Expected CUDA-first provider and default TF32')
    require(sum(c['rows'] for c in checks if c['kind'] == 'new-visai') == 9714, 'Expected exactly 9,714 new predictions')
    validation = {'schema_version': 1, 'status': 'passed', 'libraries': versions,
                  'scope': 'Independent word edit distance after archived tokenization, not linguistic equivalence or a CER-scalar conversion.',
                  'validated_new_visai_rows': 9714, 'validated_derived_paired_rows': 300,
                  'validated_historical_rows_including_paired_overlap': 3438, 'files': checks}
    return build_summary(catalog), validation


def check_links():
    for source in [*ROOT.glob('*.md'), *(ROOT / 'docs').glob('*.md')]:
        for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', source.read_text(encoding='utf-8')):
            url = urlparse(target)
            if url.scheme or url.netloc:
                continue
            destination = (source.parent / unquote(url.path)).resolve() if url.path else source
            require(destination.is_relative_to(ROOT) and destination.exists(), f'Broken/escaping local link: {source.name} -> {target}')


def inventory():
    return '\n'.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(ROOT).as_posix()
                     for path in sorted((ROOT / 'data').rglob('*')) if path.is_file() and path.name != 'ARTIFACTS.sha256') + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--update', action='store_true', help='Explicitly regenerate public summary, validation and hash inventory')
    args = parser.parse_args()
    try:
        summary, validation = generate()
        for relative, value in [('data/summary.json', summary), ('data/independent-validation.json', validation)]:
            path = ROOT / relative
            if args.update:
                path.write_text(encoded(value), encoding='utf-8')
            else:
                require(path.read_text(encoding='utf-8') == encoded(value), f'Generated data differs: {relative}')
        hashes = inventory()
        if args.update:
            (ROOT / 'data/ARTIFACTS.sha256').write_text(hashes, encoding='utf-8')
        else:
            require((ROOT / 'data/ARTIFACTS.sha256').read_text() == hashes, 'Data hash inventory differs')
            check_links()
        print('Verified 12 VISAI runs / 9,714 new predictions, paired100 lineage, original CER/WER, journals, timings, runtime and hashes.')
    except (ValueError, OSError, KeyError, TypeError, importlib.metadata.PackageNotFoundError) as error:
        raise SystemExit(f'Archive verification failed: {error}') from error


if __name__ == '__main__':
    main()
