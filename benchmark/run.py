#!/usr/bin/env python3
"""Run new VISAI experiments on the published selections without overwriting the archive."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import math
import os
from pathlib import Path
import struct
import sys
import time

from scoring import NORMALIZATION, score_rows

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'VISAI-AI/visai-openspeech-offline-flash-preview'
MODES = ('flash', 'normal', 'performance')


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def params(mode, language):
    if mode not in MODES or language not in ('th', 'en'):
        raise ValueError('Expected a declared VISAI mode and th/en language')
    result = {'mode': 'ctc' if mode == 'flash' else 'decoder', 'precision': 'fp32', 'timestamps': 'none'}
    if mode != 'flash':
        result.update(decode='beam' if mode == 'performance' else 'greedy', lang=language, itn='false', pnc='false')
    return result


def wav_info(payload):
    """Inspect PCM/IEEE-float WAV headers without changing audio bytes."""
    if len(payload) < 12 or payload[:4] != b'RIFF' or payload[8:12] != b'WAVE':
        raise ValueError('Expected an original cached WAV payload')
    end = struct.unpack_from('<I', payload, 4)[0] + 8
    if end > len(payload):
        raise ValueError('Truncated WAV payload')
    stream = io.BytesIO(payload)
    stream.seek(12)
    fmt, data_size = None, None
    while stream.tell() + 8 <= end:
        kind, length = struct.unpack('<4sI', stream.read(8))
        start = stream.tell()
        if start + length > end:
            raise ValueError('Truncated WAV chunk')
        if kind == b'fmt ':
            if fmt is not None or length < 16:
                raise ValueError('Invalid WAV format chunk')
            fmt = struct.unpack('<HHIIHH', stream.read(16))
        elif kind == b'data':
            if data_size is not None:
                raise ValueError('Multiple WAV data chunks are unsupported')
            data_size = length
        stream.seek(start + length + length % 2)
    if fmt is None or data_size is None:
        raise ValueError('Missing WAV format or data')
    encoding, channels, rate, byte_rate, block_align, bits = fmt
    if (encoding not in (1, 3) or min(channels, rate, byte_rate, block_align, bits) <= 0
            or block_align * rate != byte_rate or data_size % block_align or not data_size):
        raise ValueError('Unsupported or inconsistent PCM/IEEE-float WAV')
    return {'format_tag': encoding, 'channels': channels, 'sample_rate': rate,
            'bits_per_sample': bits, 'frames': data_size // block_align,
            'duration_seconds': data_size / block_align / rate}


def audio_bytes(item):
    audio = item['audio']
    payload = audio.get('bytes')
    if payload is None and audio.get('path'):
        payload = Path(audio['path']).read_bytes()
    if not isinstance(payload, bytes) or not payload:
        raise ValueError('Expected nonempty original audio bytes with decode=False')
    return payload


def prepare_selection(selection, manifest, dataset, archived):
    if len(dataset) != selection['upstream_rows']:
        raise ValueError('Pinned upstream row count differs')
    for key in ('dataset', 'dataset_config', 'dataset_revision'):
        if manifest.get(key) != selection.get(key):
            raise ValueError(f'Manifest metadata differs: {key}')
    if manifest['dataset_split'] != 'test' or manifest['sample_count'] != selection['count']:
        raise ValueError('Manifest split/count differs')
    indices = manifest['indices']
    if (len(indices) != selection['count'] or len(set(indices)) != len(indices)
            or len(manifest['reference_sha256']) != len(indices) or len(archived) != len(indices)):
        raise ValueError('Manifest is duplicated, incomplete or malformed')
    prepared = []
    ref_key = 'transcription' if selection['dataset'] == 'google/fleurs' else 'sentence'
    for position, (index, expected, old) in enumerate(zip(indices, manifest['reference_sha256'], archived), 1):
        if type(index) is not int or not 0 <= index < len(dataset):
            raise ValueError('Invalid dataset index')
        item = dataset[index]
        reference = item[ref_key]
        if (not isinstance(reference, str) or sha(reference.encode('utf-8')) != expected
                or old['dataset_index'] != index or old['reference'] != reference):
            raise ValueError(f'Reference/order differs at index {index}')
        payload = audio_bytes(item)
        info = wav_info(payload)
        if not math.isclose(info['duration_seconds'], old['duration_seconds'], rel_tol=0, abs_tol=1e-6):
            raise ValueError(f'Audio duration differs at index {index}')
        row = {'position': position, 'dataset_index': index, 'reference': reference,
               'duration_seconds': info['duration_seconds'], 'audio_sha256': sha(payload),
               'audio_bytes_match_archive': sha(payload) == old['audio_sha256'], 'audio_source': info}
        for key in ('mic', 'speaker_id'):
            if key in old:
                if item.get(key) != old[key]:
                    raise ValueError(f'{key} differs at index {index}')
                row[key] = item[key]
        prepared.append(row)
    return prepared


def transcribe(session, base, mode, language, payload, duration, timeout):
    query = params(mode, language)
    start = time.perf_counter()
    response = session.post(base.rstrip('/') + '/v1/transcribe', params=query, data=payload,
                            headers={'Content-Type': 'application/octet-stream'}, timeout=timeout)
    elapsed = time.perf_counter() - start
    response.raise_for_status()
    result = response.json()
    actual = result.get('audio_seconds')
    if (not isinstance(result.get('text'), str) or result.get('mode') != query['mode']
            or result.get('precision') != 'fp32'
            or (mode != 'flash' and result.get('decode') != query['decode'])
            or type(actual) not in (int, float) or not math.isfinite(actual)
            or not math.isclose(actual, duration, rel_tol=0, abs_tol=0.002)
            or not math.isfinite(elapsed) or elapsed <= 0):
        raise ValueError('Response text, mode, precision, decoding or audio duration differs')
    return result, elapsed


def journal(stream, payload):
    stream.write(json.dumps(payload, ensure_ascii=False, allow_nan=False) + '\n')
    stream.flush()
    os.fsync(stream.fileno())


def warmup_items(prepared):
    if not prepared:
        raise ValueError('Warm-up requires at least one selected row')
    return [prepared[i % len(prepared)] for i in range(2)]


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', choices=('all', 'fleurs-th', 'tvspeech', 'lotusdis-1000', 'fleurs-en-us-full'), default='all')
    parser.add_argument('--modes', nargs='+', choices=MODES, default=list(MODES))
    parser.add_argument('--api-base', default='http://127.0.0.1:8000')
    parser.add_argument('--api-key-file', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--dataset-cache', type=Path)
    parser.add_argument('--warmup', type=int, choices=(2,), default=2)
    parser.add_argument('--timeout', type=float, default=300)
    parser.add_argument('--pilot', type=int, help='Explicitly marked first-N-row pilot; never a full-selection result')
    args = parser.parse_args(argv)
    if (len(args.modes) != len(set(args.modes)) or not math.isfinite(args.timeout) or args.timeout <= 0
            or (args.pilot is not None and args.pilot < 1)):
        parser.error('Require unique modes and positive timeout/pilot count')
    destination = args.output_dir.resolve()
    if destination == ROOT / 'data' or ROOT / 'data' in destination.parents:
        parser.error('New inference cannot write inside the preserved data archive')
    if destination.exists() and any(destination.iterdir()):
        parser.error('Output directory must be new or empty; existing results are never overwritten')
    return args


def main(argv=None):
    args = parse_args(argv)
    catalog = read(ROOT / 'data/catalog.json')
    selected = [s for s in catalog['selections'] if args.selection == 'all' or s['key'] == args.selection]
    from datasets import Audio, load_dataset
    import requests
    prepared_cases = []
    for selection in selected:
        manifest = read(ROOT / selection['manifest'])
        dataset = load_dataset(selection['dataset'], selection['dataset_config'], split='test',
                               revision=selection['dataset_revision'],
                               cache_dir=str(args.dataset_cache) if args.dataset_cache else None)
        dataset = dataset.cast_column('audio', Audio(decode=False))
        archived = read(ROOT / selection['runs'][0]['raw'])['samples']
        prepared = prepare_selection(selection, manifest, dataset, archived)
        if args.pilot is not None:
            if args.pilot >= len(prepared):
                raise ValueError('--pilot must select fewer rows than the full selection')
            prepared = prepared[:args.pilot]
        prepared_cases.append((selection, manifest, dataset, prepared))
        print(f'Preflight {selection["key"]}: all {selection["count"]} references and audio durations checked.', flush=True)
    session = requests.Session()
    token = args.api_key_file.read_text().strip()
    if not token or any(c.isspace() for c in token):
        raise ValueError('API key file must contain one nonempty token')
    session.headers['Authorization'] = 'Bearer ' + token
    del token
    health_response = session.get(args.api_base.rstrip('/') + '/health', timeout=30)
    health_response.raise_for_status()
    help_response = session.get(args.api_base.rstrip('/') + '/help', params={'format': 'json'}, timeout=30)
    help_response.raise_for_status()
    health, help_info = health_response.json(), help_response.json()
    if (not health.get('ok') or health.get('model') != MODEL
            or help_info['server'].get('word_boost_modes') != []):
        raise ValueError('Expected the declared VISAI server with word boosting disabled')
    for mode in args.modes:
        query = params(mode, 'th')
        if not any(e['mode'] == query['mode'] and e['precision'] == 'fp32'
                   and (mode == 'flash' or e['decode'] == query['decode']) for e in health.get('engines', [])):
            raise ValueError(f'Missing required server engine: {mode}')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    try:
        for selection, manifest, dataset, prepared in prepared_cases:
            for mode in args.modes:
                folder = args.output_dir / mode
                folder.mkdir(parents=True, exist_ok=True)
                rows = []
                meta = {'scope': 'pilot' if args.pilot else 'full-selection', 'selection_id': selection['key'],
                        'pilot': args.pilot is not None, 'deployment_mode': mode,
                        'request_parameters': params(mode, selection['language']), 'word_boost': None,
                        'reference_archive_model_revision': catalog['model_revision'],
                        'reference_archive_server_commit': catalog['server_commit'],
                        'server_revision_attested_by_http': False,
                        'server_preflight': {'health': health, 'help': help_info},
                        'warmup_requests_per_mode': 2, 'started_utc': utc_now(), 'client_python': sys.version,
                        'timing_scope': 'Sequential HTTP request wall time after warm-up; excludes data loading, hashing, model loading, scoring and journal writes.'}
                with (folder / f'{selection["key"]}.progress.jsonl').open('x', encoding='utf-8') as stream:
                    journal(stream, {'kind': 'identity', 'meta': meta})
                    try:
                        for item in warmup_items(prepared):
                            payload = audio_bytes(dataset[item['dataset_index']])
                            if sha(payload) != item['audio_sha256']:
                                raise ValueError('Audio changed after preflight')
                            result, elapsed = transcribe(session, args.api_base, mode, selection['language'], payload, item['duration_seconds'], args.timeout)
                            journal(stream, {'kind': 'warmup', 'latency_seconds': elapsed, 'server_response': result})
                        for item in prepared:
                            payload = audio_bytes(dataset[item['dataset_index']])
                            if sha(payload) != item['audio_sha256']:
                                raise ValueError('Audio changed after preflight')
                            result, elapsed = transcribe(session, args.api_base, mode, selection['language'], payload, item['duration_seconds'], args.timeout)
                            row = {**item, 'hypothesis': result['text'], 'latency_seconds': elapsed, 'server_response': result}
                            journal(stream, {'kind': 'sample', 'row': row})
                            rows.append(row)
                            print(f'{mode}/{selection["key"]}: {len(rows)}/{len(prepared)}', flush=True)
                    except Exception as error:
                        journal(stream, {'kind': 'failure', 'error_type': type(error).__name__, 'message': str(error)[:1000]})
                        raise
                summary = {key: manifest.get(key) for key in ('dataset', 'dataset_config', 'dataset_revision', 'dataset_split', 'seed')}
                summary.update(model=MODEL, language=selection['language'], normalization=NORMALIZATION,
                               requested_samples=len(prepared), successful_samples=len(rows), failed_samples=0,
                               **score_rows(rows))
                meta['completed_utc'] = utc_now()
                write_json(folder / f'{selection["key"]}.json', {'summary': summary, 'samples': rows, 'meta': meta})
        write_json(args.output_dir / 'execution-status.json', {'stage': 'complete', 'scope': 'pilot' if args.pilot else 'full-selection', 'completed_utc': utc_now()})
    except Exception:
        write_json(args.output_dir / 'execution-status.json', {'stage': 'failed', 'updated_utc': utc_now()})
        raise


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f'New inference stopped: {type(error).__name__}: {error}') from error
