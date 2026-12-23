# SPDX-License-Identifier: GPL-3.0-or-later
"""Test the optional SY shader archive in a disposable directory without importing bpy."""
import hashlib
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import os

mod = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'src/addon/sy_render/shader_seed.py'))
seed, digest = mod['seed_modules'], mod['binary_sha256']
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    archive = root / 'sy_static.zip'
    cache = root / 'cache'
    for size in (0, 1, 63, 65, 4096, 65537, 7 * 1024 * 1024 + 1):
        data = os.urandom(size)
        archive.write_bytes(data)
        expect = hashlib.sha256(data).hexdigest()
        assert digest(archive) == expect
        if os.name == 'nt':
            with patch('mmap.mmap', side_effect=OSError):
                assert digest(archive) == expect
        assert archive.read_bytes() == data
    name = '0123456789abcdef.spv'
    other = '456789abcdef0123.spv'
    blob = struct.pack('<5I', 0x07230203, 0x10000, 1, 2, 0)
    def manifest():
        return {archive.name: hashlib.sha256(archive.read_bytes()).hexdigest()}
    def prepare(entries, compression=ZIP_STORED):
        with ZipFile(archive, 'w', compression=compression) as z:
            for key, data in entries:
                z.writestr(key, data)
        return manifest()
    assert seed(root, cache, {}) == 0
    assert seed(root, cache, manifest()) == 0
    assert seed(root, cache, prepare([(name, blob)], ZIP_DEFLATED)) == 0
    assert seed(root, cache, prepare([(name, blob), ('../' + other, blob)])) == 0
    assert not (root / other).exists()
    for malformed in (blob[:4], b'1234' + blob[4:], blob + b'x', blob + bytes(2 * 1024**2)):
        assert seed(root, cache, prepare([(name, blob), (other, malformed)])) == 0
    assert not cache.exists()
    files = prepare([(name, blob), (other, blob)])
    assert seed(root, cache, {archive.name: '0' * 64}) == 0
    file = cache / name
    side = file.with_suffix('.sidecar.bin')
    assert seed(root, cache, files) == 2
    stamp = file.stat().st_mtime_ns
    assert seed(root, cache, files) == 2 and file.stat().st_mtime_ns == stamp
    file.write_bytes(bytes(len(blob)))
    side.write_bytes(b'broken')
    assert seed(root, cache, files) == 2
    assert file.read_bytes() == blob and side.read_bytes() == struct.pack('<Q', len(blob))
    archive.write_bytes(archive.read_bytes()[:-15])
    assert seed(root, cache, manifest()) == 0
    assert file.read_bytes() == blob
    archive.unlink()
    assert seed(root, cache, files) == 0
print('PASS SHA-256, fallback, invalid archives, paths, idempotence and repair')
