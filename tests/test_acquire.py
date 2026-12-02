import hashlib
import tempfile
import unittest
from pathlib import Path

from acquire import get_source, SOURCE_NAME


class AcquireTests(unittest.TestCase):
    def test_verified_cache_does_not_call_network(self):
        body = b'hello'
        lock = {'url': 'file:///should-not-be-opened', 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            cached = Path(tmp) / SOURCE_NAME
            cached.write_bytes(body)
            self.assertEqual(get_source(Path(tmp), lock=lock), cached)

    def test_same_length_cache_mismatch_is_not_replaced(self):
        body = b'hello'
        lock = {'url': 'file:///should-not-be-opened', 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            cached = Path(tmp) / SOURCE_NAME
            cached.write_bytes(b'jello')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                get_source(Path(tmp), lock=lock)
            self.assertEqual(cached.read_bytes(), b'jello')

    def test_drifted_download_does_not_install_bad_cache(self):
        body = b'hello'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root / 'fixture.csv'
            fixture.write_bytes(b'jello')
            lock = {'url': fixture.as_uri(), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                get_source(root / 'cache', lock=lock)
            self.assertEqual(list((root / 'cache').iterdir()), [])
