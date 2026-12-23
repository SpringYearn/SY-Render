# SPDX-License-Identifier: GPL-3.0-or-later
"""Single-producer, latest-value mailboxes for the local Windows x64 session.

The writer publishes an aligned, even version after writing the payload. The
reader checks again *after* copying. Commands never queue behind old poses.
Each image slot has a separate generation and no Python objects cross processes.
"""
import json
import mmap
import struct

REPLY = 2 * 1024 * 1024
PAGE = 8192
PHASE = REPLY + PAGE
HEADER = struct.Struct('<II')
WORD = struct.Struct('<I')


def shared(name, size):
    return mmap.mmap(-1, size, tagname='Local\\SYRender_' + name)


def control(uid):
    return shared(uid, PHASE + PAGE)


# Each word has a single writer. The host publishes the requested pose.
# The viewer sets the active pose and clears the two counters before drawing.
# The native worker updates submitted samples and signals discarded refinements.
REQUESTED, ACTIVE, SUBMITTED, CANCELLED = 0, 4, 8, 12


def progress(uid):
    return shared(uid + '_progress', 16)


def send(buf, message, offset=0):
    raw = json.dumps(message, separators=(',', ':'), allow_nan=False).encode('utf8')
    if len(raw) > (PAGE if offset else REPLY) - HEADER.size:
        raise OverflowError('SY snapshot needed for large update')
    seq = WORD.unpack_from(buf, offset)[0] + 2
    HEADER.pack_into(buf, offset, seq - 1, len(raw))
    start = offset + HEADER.size
    buf[start:start+len(raw)] = raw
    WORD.pack_into(buf, offset, seq)
    return seq


def get(buf, offset=0, previous=0):
    seq = WORD.unpack_from(buf, offset)[0]
    if not seq or seq == previous or seq & 1:
        return None
    length = WORD.unpack_from(buf, offset + 4)[0]
    start = offset + HEADER.size
    if length > (PAGE if offset else REPLY) - HEADER.size:
        return None
    raw = buf[start:start+length]
    if WORD.unpack_from(buf, offset)[0] != seq:
        return None
    return seq, json.loads(raw)


class Images:
    def __init__(self, uid, size):
        self.uid, self.size = uid, list(size)
        self.count = size[0] * size[1] * 4
        self.stride = self.count * 4 + 16
        self.buf = shared(uid, self.stride * 2)
        self.scratch = None

    def begin_write(self, serial, half=False):
        """Invalidate the destination before the GPU writes the new image."""
        import numpy as np
        pos = (serial & 1) * self.stride
        WORD.pack_into(self.buf, pos, 0)
        WORD.pack_into(self.buf, pos + 4, int(half))
        return np.frombuffer(self.buf, np.float16 if half else np.float32, self.count, pos + 16)

    def publish(self, serial):
        WORD.pack_into(self.buf, (serial & 1) * self.stride, serial)

    def put(self, serial, pixels):
        self.begin_write(serial)[:] = pixels
        self.publish(serial)

    def read(self, serial, packed=False, *, transient=False):
        """A transient result is valid until the next transient read on this host.
        Cached passes, tests and other consumers always own their snapshots.
        """
        import numpy as np
        pos = (serial & 1) * self.stride
        if WORD.unpack_from(self.buf, pos)[0] == serial:
            half = WORD.unpack_from(self.buf, pos + 4)[0] == 1
            array = np.frombuffer(self.buf, np.float16 if half else np.float32, self.count, pos + 16)
            if transient and half and packed and array.nbytes <= 64 * 1024**2:
                # No shared memory escapes. A failed generation check discards
                # the copy before it can be uploaded. This path is synchronous.
                if self.scratch is None:
                    self.scratch = np.empty_like(array)
                np.copyto(self.scratch, array, casting='no')
                copy = self.scratch
            else:
                copy = array.copy() if packed or not half else array.astype(np.float32)
            if WORD.unpack_from(self.buf, pos)[0] == serial:
                return copy
        return None

    def close(self):
        self.scratch = None
        self.buf.close()


def stages(full, drop, draw_seconds, cadence):
    """Targets, not a guaranteed number of completed samples during motion."""
    import math
    load = min(1.0, max(0.0, draw_seconds / max(cadence, .008)))
    target = max(1, full - int(full * drop * load / 100))
    # Each checkpoint is a real native pass. Never average different poses or
    # mislabel the total number of samples from separate passes as convergence.
    result = [(1, target, 0.0)]
    if target > 4:
        result.append((min(4, math.isqrt(target)), target, .045))
    if target > 1:
        result.append((target, target, .105))
    if target != full:
        result.append((full, full, .22))
    return result
