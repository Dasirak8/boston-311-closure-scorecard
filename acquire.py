"""Fetch and verify the locked City of Boston source without publishing raw records."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

SOURCE_NAME = 'boston-311-2024.csv'
LOCK_PATH = Path(__file__).resolve().with_name('source-lock.json')


def verify_bytes(handle, lock):
    digest = hashlib.sha256()
    received = 0
    for block in iter(lambda: handle.read(1024 * 1024), b''):
        received += len(block)
        if received > lock['bytes']:
            raise ValueError('download or cache exceeds pinned byte size')
        digest.update(block)
    if received != lock['bytes'] or digest.hexdigest() != lock['sha256']:
        raise ValueError('source byte length or SHA-256 mismatch; pinned snapshot not available')


def get_source(cache, *, lock=None):
    if lock is None:
        lock = json.loads(LOCK_PATH.read_text(encoding='utf-8'))
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / SOURCE_NAME
    if target.exists():
        with target.open('rb') as handle:
            verify_bytes(handle, lock)
        return target
    with tempfile.NamedTemporaryFile(prefix=SOURCE_NAME + '.', suffix='.part', dir=cache, delete=False) as output:
        partial = Path(output.name)
    try:
        # The publisher redirects to a signed object URL. curl preserves its exact encoding.
        subprocess.run([
            'curl', '--disable', '--fail', '--silent', '--show-error', '--location',
            '--retry', '2', '--retry-max-time', '180', '--connect-timeout', '15', '--max-time', '150',
            '--max-filesize', str(lock['bytes']), '--output', str(partial), '--', lock['url'],
        ], check=True, timeout=215)
        with partial.open('rb') as handle:
            verify_bytes(handle, lock)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return target
