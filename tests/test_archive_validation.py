"""Exercise meaningful archive failure cases without inference or audio."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_data as archive


class ArchiveValidationTests(unittest.TestCase):
    def setUp(self):
        self.catalog = archive.read('data/catalog.json')
        self.selection = self.catalog['selections'][-1]
        self.manifest = archive.read(self.selection['manifest'])
        self.run = self.selection['runs'][1]
        self.raw = archive.read(self.run['raw'])

    def test_real_full647_identity_and_journal_are_accepted(self):
        archive.validate_manifest(self.selection, self.manifest)
        archive.validate_rows(self.raw, self.manifest, archive.MODEL, 'en')
        archive.validate_visai(self.raw, self.run, self.selection, self.manifest)

    def test_dropped_failed_or_reordered_sample_is_rejected(self):
        for mutate in (lambda raw: raw['samples'].pop(),
                       lambda raw: raw['samples'][0].update(error='timeout'),
                       lambda raw: raw['samples'].reverse()):
            raw = copy.deepcopy(self.raw)
            mutate(raw)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                archive.validate_rows(raw, self.manifest, archive.MODEL, 'en')

    def test_reference_edits_are_rejected(self):
        self.raw['samples'][0]['reference'] += ' changed'
        with self.assertRaises(ValueError):
            archive.validate_rows(self.raw, self.manifest, archive.MODEL, 'en')

    def test_wrong_model_language_or_revision_is_rejected(self):
        for key, value in [('model', 'another-checkpoint'), ('language', 'th'), ('dataset_revision', 'another-revision')]:
            raw = copy.deepcopy(self.raw)
            raw['summary'][key] = value
            with self.subTest(field=key), self.assertRaises(ValueError):
                archive.validate_rows(raw, self.manifest, archive.MODEL, 'en')

    def test_language_prompt_boost_and_pilot_are_rejected(self):
        mutations = [lambda raw: raw['meta']['request_parameters'].update(lang='th'),
                     lambda raw: raw['meta'].update(word_boost=['reference phrase']),
                     lambda raw: raw['meta'].update(pilot=True)]
        for mutate in mutations:
            raw = copy.deepcopy(self.raw)
            mutate(raw)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                archive.validate_visai(raw, self.run, self.selection, self.manifest)

    def test_different_audio_bytes_between_modes_are_rejected(self):
        changed = copy.deepcopy(self.raw['samples'])
        changed[0]['audio_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            archive.require_same_audio(self.raw['samples'], changed)

    def test_paired100_cannot_change_any_saved_request(self):
        entry = self.catalog['paired100']['runs'][1]
        paired = archive.read(entry['raw'])
        archive.validate_paired_prefix(paired, self.raw)
        paired['samples'][0]['hypothesis'] += ' altered'
        with self.assertRaises(ValueError):
            archive.validate_paired_prefix(paired, self.raw)

    def test_file_paths_cannot_escape_the_data_directory(self):
        for path in ('/tmp/file', '../data/file', 'data/../../file', 'README.md'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                archive.data_file(path)

    def test_original_seeded_selection_is_enforced(self):
        self.manifest['indices'].reverse()
        with self.assertRaises(ValueError):
            archive.validate_manifest(self.selection, self.manifest)


if __name__ == '__main__':
    unittest.main()
