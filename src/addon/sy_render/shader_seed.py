# SPDX-License-Identifier: GPL-3.0-or-later
"""Install optional static Vulkan modules into the private preview cache.

The name is Blender's hash of the entire generated source including backend
preamble. Mismatched source, unsupported devices, and missing cache entries
are compiled in the normal way. No vendor pipeline cache is distributed.
"""
import hashlib
import io
import os
from pathlib import Path
import re
import struct
import tempfile
import zipfile


def binary_sha256(path):
    """Always verify every byte. Use the Windows SHA-256 provider if available."""
    with path.open('rb') as stream:
        size = os.fstat(stream.fileno()).st_size
        if os.name == 'nt' and 0 < size <= 0xffffffff:
            import ctypes as c
            import mmap
            try:
                # BCRYPT_SHA256_ALG_HANDLE, Windows 10+. The byte view is
                # private to this process and BCryptHash reads it synchronously.
                digest = c.create_string_buffer(32)
                cng_hash = c.WinDLL('bcrypt.dll', winmode=0x800).BCryptHash
                cng_hash.argtypes = (c.c_void_p, c.c_void_p, c.c_ulong, c.c_void_p,
                                     c.c_ulong, c.c_void_p, c.c_ulong)
                cng_hash.restype = c.c_long
                with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_COPY) as data:
                    address = c.addressof(c.c_char.from_buffer(data))
                    if cng_hash(0x41, None, 0, address, size, digest, 32) == 0:
                        return digest.raw.hex()
            except (OSError, AttributeError, ValueError, BufferError, MemoryError):
                pass
        stream.seek(0)
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _install_one(path, data):
    try:
        if path.stat().st_size == len(data) and path.read_bytes() == data:
            return
    except FileNotFoundError:
        pass
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            f.write(data)
        os.replace(temp, path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def seed_modules(root, cache, files):
    """Best effort. A bad or absent optional bundle cannot prevent startup."""
    archive = 'sy_static.zip'
    if archive not in files:
        return 0
    try:
        source = root / archive
        if not 0 < source.stat().st_size <= 16 * 1024 * 1024:
            return 0
        payload = source.read_bytes()
        if hashlib.sha256(payload).hexdigest() != files[archive]:
            return 0
        modules = {}
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            if len(z.infolist()) > 256:
                return 0
            for item in z.infolist():
                if (not re.fullmatch(r'[a-f0-9]{16}\.spv', item.filename)
                        or item.filename in modules or item.compress_type != zipfile.ZIP_STORED
                        or not 20 <= item.file_size <= 2 * 1024 * 1024
                        or item.file_size % 4 or item.file_size != item.compress_size):
                    return 0
                blob = z.read(item)
                if len(blob) != item.file_size or not blob.startswith(b'\x03\x02\x23\x07'):
                    return 0
                modules[item.filename] = blob
        cache.mkdir(parents=True, exist_ok=True)
        for name, data in modules.items():
            path = cache / name
            _install_one(path, data)
            _install_one(path.with_suffix('.sidecar.bin'), struct.pack('<Q', len(data)))
        return len(modules)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, EOFError):
        return 0
