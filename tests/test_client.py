import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmark'))
spec = importlib.util.spec_from_file_location('public_visai_client', ROOT / 'benchmark/run.py')
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)


def wav(encoding=1, bits=16):
    rate, frames = 16000, 160
    block = bits // 8
    fmt = struct.pack('<HHIIHH', encoding, 1, rate, rate * block, block, bits)
    body = b'fmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', frames * block) + bytes(frames * block)
    return b'RIFF' + struct.pack('<I', len(body) + 4) + b'WAVE' + body


class ClientTests(unittest.TestCase):
    def test_pcm_and_float_audio_headers_do_not_change_bytes(self):
        for encoding, bits in [(1, 16), (3, 32)]:
            blob = wav(encoding, bits)
            before = hashlib.sha256(blob).hexdigest()
            self.assertEqual(client.wav_info(blob)['duration_seconds'], .01)
            self.assertEqual(hashlib.sha256(blob).hexdigest(), before)
        with self.assertRaises(ValueError):
            client.wav_info(wav()[:-1])

    def test_wrong_reference_order_duration_and_changed_encoding_are_distinct(self):
        blob = wav()
        dataset = [{'transcription': 'English words', 'audio': {'bytes': blob}}]
        selection = {'dataset': 'google/fleurs', 'dataset_config': 'en_us', 'dataset_revision': 'pinned',
                     'upstream_rows': 1, 'count': 1}
        manifest = {**selection, 'dataset_split': 'test', 'sample_count': 1, 'indices': [0],
                    'reference_sha256': [client.sha(b'English words')]}
        old = [{'dataset_index': 0, 'reference': 'English words', 'duration_seconds': .01,
                'audio_sha256': client.sha(blob)}]
        self.assertTrue(client.prepare_selection(selection, manifest, dataset, old)[0]['audio_bytes_match_archive'])
        changed = [{**old[0], 'audio_sha256': '0' * 64}]
        self.assertFalse(client.prepare_selection(selection, manifest, dataset, changed)[0]['audio_bytes_match_archive'])
        for altered in [[{**old[0], 'reference': 'different'}], [{**old[0], 'duration_seconds': .02}],
                        [{**old[0], 'dataset_index': 1}]]:
            with self.assertRaises(ValueError):
                client.prepare_selection(selection, manifest, dataset, altered)

    def test_english_hint_ctc_and_two_warmups_even_for_one_clip(self):
        self.assertEqual(client.params('normal', 'en')['lang'], 'en')
        self.assertEqual(client.params('performance', 'th')['decode'], 'beam')
        self.assertNotIn('lang', client.params('flash', 'en'))
        self.assertEqual(client.warmup_items([{'index': 7}]), [{'index': 7}, {'index': 7}])

    def test_original_body_is_sent_and_truncated_server_audio_is_rejected(self):
        class Response:
            def raise_for_status(self): pass
            def json(self): return {'text': '', 'mode': 'decoder', 'decode': 'greedy', 'precision': 'fp32', 'audio_seconds': .01}
        class Session:
            def post(self, url, **kwargs):
                self.body, self.options = kwargs['data'], kwargs['params']
                return Response()
        session = Session()
        blob = wav(3, 32)
        result, _ = client.transcribe(session, 'http://localhost', 'normal', 'en', blob, .01, 1)
        self.assertEqual(result['text'], '')
        self.assertEqual(session.body, blob)
        self.assertEqual(session.options['lang'], 'en')
        with self.assertRaises(ValueError):
            client.transcribe(session, 'http://localhost', 'normal', 'en', blob, 1.0, 1)

    def test_archive_and_existing_results_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'result.json'
            client.write_json(path, {'kept': True})
            with self.assertRaises(FileExistsError):
                client.write_json(path, {'kept': False})
            self.assertEqual(json.loads(path.read_text()), {'kept': True})
            arguments = ['--api-key-file', 'unused', '--output-dir', str(ROOT / 'data/new-run')]
            with patch('sys.stderr', new=io.StringIO()), self.assertRaises(SystemExit):
                client.parse_args(arguments)


if __name__ == '__main__':
    unittest.main()
