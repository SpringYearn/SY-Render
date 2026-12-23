# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise generation checks and storage ownership without GPU or bpy."""
import runpy
from pathlib import Path
from unittest.mock import patch

import numpy as np

wire = runpy.run_path(str(Path(__file__).resolve().parents[1]/'src/addon/sy_render/sy_wire.py'))
Images = wire['Images']
with patch.dict(Images.__init__.__globals__, shared=lambda _, length: bytearray(length)):
    frames = Images('test', (7, 11))

def publish(i, half=True):
    frames.begin_write(i, half)[:] = np.arange(frames.count) + i
    frames.publish(i)

publish(1)
owned = frames.read(1, True)
scratch = frames.read(1, True, transient=True)
assert not np.shares_memory(scratch, owned)
assert np.array_equal(scratch, owned)
publish(2)
assert frames.read(2, True, transient=True) is scratch
assert np.array_equal(owned, np.arange(frames.count) + 1)
assert np.array_equal(scratch, np.arange(frames.count) + 2)
copy = np.copyto
def invalidate(*a, **kw):
    copy(*a, **kw)
    publish(4)
with patch.object(np, 'copyto', invalidate):
    assert frames.read(2, True, transient=True) is None
assert frames.read(2) is None
assert np.array_equal(frames.read(4), np.arange(frames.count) + 4)
publish(5, False)
other = frames.read(5, True, transient=True)
assert other is not scratch and other.dtype == np.float32
publish(7, False)
assert np.array_equal(other, np.arange(frames.count) + 5)
print('PASS owned snapshots, reuse, torn-frame rejection, float fallback')
