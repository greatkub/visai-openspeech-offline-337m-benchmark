import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ScoreCliTests(unittest.TestCase):
    def test_visai_export_matches_preserved_english_run_and_refuses_overwrite(self):
        raw = ROOT / 'data/derived/english/paired-100/raw/normal/fleurs-en-us.json'
        expected = json.loads((ROOT / 'data/derived/english/paired-100/wer/normal/fleurs-en-us.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'scored.json'
            command = [sys.executable, str(ROOT / 'benchmark/score_run.py'), '--input', str(raw), '--output', str(output)]
            completed = subprocess.run(command, text=True, capture_output=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            scored = json.loads(output.read_text())
            self.assertEqual(scored['summary'], expected['summary'])
            self.assertEqual(scored['samples'], expected['samples'])
            self.assertEqual(scored['summary']['errors'], 222)
            self.assertEqual(scored['summary']['reference_words'], 2225)
            self.assertEqual(scored['independent_jiwer_validation'], 'passed')
            self.assertEqual(scored['source_scope']['scope'], 'paired-100-derived-from-full-test647')
            before = output.read_bytes()
            repeated = subprocess.run(command, text=True, capture_output=True)
            self.assertNotEqual(repeated.returncode, 0)
            self.assertEqual(output.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
