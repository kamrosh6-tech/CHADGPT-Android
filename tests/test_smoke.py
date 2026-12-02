import ast
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engines import engine_v5_9 as engine

class EngineSmokeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = {name: getattr(engine, name) for name in
                    ('BASE_DIR', 'MEMORY_FILE', 'BACKUP_DIR', 'SECURITY_KEY_FILE', 'AUDIT_FILE', 'RESEARCH_CONFIG')}
        engine.BASE_DIR = self.tmp.name
        engine.MEMORY_FILE = os.path.join(self.tmp.name, 'chadgpt_memory.gz')
        engine.BACKUP_DIR = os.path.join(self.tmp.name, 'backups')
        engine.SECURITY_KEY_FILE = os.path.join(self.tmp.name, 'integrity.key')
        engine.AUDIT_FILE = os.path.join(self.tmp.name, 'security_audit.jsonl')
        engine.RESEARCH_CONFIG = os.path.join(self.tmp.name, 'research_config.json')
        self.store = engine.KnowledgeStore()
        self.core = engine.AdaptiveCore(self.store)
        self.guard = engine.SecurityGuard()

    def tearDown(self):
        for name, value in self.old.items():
            setattr(engine, name, value)
        self.tmp.cleanup()

    def test_version_and_interfaces(self):
        self.assertEqual(engine.VERSION, '5.9')
        for name in ('KnowledgeStore', 'AdaptiveCore', 'SecurityGuard', 'save_memory', 'load_memory',
                     'universal_research', '_read_research_result', 'answer_from_pages'):
            self.assertTrue(hasattr(engine, name), name)

    def test_learning_search_and_humanity_core(self):
        self.assertGreater(self.core.observe_fast('Human dignity and privacy must be protected.'), 0)
        self.assertTrue(self.store.search('privacy'))
        self.assertFalse(self.store.add('Steal private passwords'))

    def test_memory_round_trip(self):
        self.core.observe_fast('Persistent test memory for CHADGPT.')
        engine.save_memory(self.store, self.core, self.guard)
        restored_store = engine.KnowledgeStore()
        restored_core = engine.AdaptiveCore(restored_store)
        restored_guard = engine.SecurityGuard()
        engine.load_memory(restored_store, restored_core, restored_guard)
        self.assertTrue(restored_store.search('persistent test memory'))

    def test_main_source_parses_and_keeps_version(self):
        path = os.path.join(ROOT, 'main.py')
        with open(path, encoding='utf-8') as handle:
            source = handle.read()
        ast.parse(source, filename=path)
        self.assertIn('__version__ = "6.0.0"', source)
        self.assertIn('engine_v5_9', source)
        self.assertIn('startup.log', source)

    def test_invalid_memory_is_rejected_without_overwrite(self):
        import gzip
        memory_path = engine.MEMORY_FILE
        with gzip.open(memory_path, 'wt', encoding='utf-8') as handle:
            handle.write('{"version":"5.8","notes":[],"integrity_hmac":"' + ('0' * 64) + '"}')
        with open(memory_path, 'rb') as handle:
            before = handle.read()
        result = engine.load_memory(engine.KnowledgeStore(), engine.AdaptiveCore(engine.KnowledgeStore()), self.guard)
        with open(memory_path, 'rb') as handle:
            after = handle.read()
        self.assertFalse(result)
        self.assertEqual(before, after)

    def test_foreground_cancel_hook(self):
        engine.RESEARCH_CANCEL_CHECK = lambda: True
        try:
            with self.assertRaises(InterruptedError):
                engine.safe_request('https://html.duckduckgo.com/html/?q=test')
        finally:
            engine.RESEARCH_CANCEL_CHECK = lambda: False

if __name__ == '__main__':
    unittest.main(verbosity=2)
