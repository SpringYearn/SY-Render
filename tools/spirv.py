# SPDX-License-Identifier: GPL-3.0-or-later
"""Pack only source-keyed built-in SY shaders from isolated release tests."""
import argparse
from pathlib import Path
import re
import struct
import zipfile


def collect(source, cache, logs, output):
    names = set(re.findall(r'return "(sy_render_[a-z0-9_]+)";', source.read_text('utf8')))
    modules = {}
    used = set()
    for log in logs:
        text = log.read_text('utf8', errors='replace')
        if 'SY loaded VULKAN' not in text or 'SY_TIMING draw_samples' not in text:
            raise ValueError('Use a completed isolated preview log from Vulkan.')
        for name, key in re.findall(
                r'(?m)^SY_SPIRV (sy_render_[a-z0-9_]+) ([0-9a-f]{16}) opt \d+ [\d.]+$',text):
            if name not in names:
                continue
            path = cache / (key + '.spv')
            content = path.read_bytes()
            size = struct.unpack('<Q', path.with_suffix('.sidecar.bin').read_bytes())[0]
            if (size != len(content) or not 20 <= size <= 2 * 1024 * 1024
                    or size % 4 or not content.startswith(b'\x03\x02\x23\x07')):
                raise ValueError('Invalid SPIR-V module: ' + key)
            used.add(name)
            modules[path.name] = content
    required = {'sy_render_horizon_shade', 'sy_render_horizon_queue',
                'sy_render_ray_trace_surface', 'sy_render_ray_trace_screen'}
    if not required.issubset(used) or len(modules) > 256:
        raise ValueError('Expected clean compilation of SY world transport shaders.')
    with zipfile.ZipFile(output, 'x') as z:
        for name, data in sorted(modules.items()):
            z.writestr(zipfile.ZipInfo(name), data)
    if output.stat().st_size > 16 * 1024 * 1024:
        raise ValueError('Seed exceeds the optional runtime cache budget.')
    print('Packed', len(modules), 'modules for', len(used), 'built-in shaders')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path, help='Patched sy_render_shader.cc')
    p.add_argument('cache', type=Path, help='Isolated sy-vk24 directory')
    p.add_argument('output', type=Path)
    p.add_argument('logs', type=Path, nargs='+', help='Cold worker logs from public fixtures')
    collect(**vars(p.parse_args()))
