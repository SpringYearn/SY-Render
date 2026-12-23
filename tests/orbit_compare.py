# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare lockstep poses only, using Blender OCIO. Never use these for FPS."""
import json
import sys
from pathlib import Path
from measure import compare, display_error


def orbit(folder, a, b):
    runs = []
    for name in (a, b):
        data = json.loads((folder / (name + '.json')).read_text('utf8'))
        assert data['fps'] is None and data['fixed_steps'] >= 2
        assert data['alive'] == 0 and not data['errors']
        assert all(row[3] == 1 for row in data['shown'])
        assert not any(row.get('cached') for row in data['details'])
        runs.append(data)
    for key in ('size', 'seconds', 'kind', 'fixed_steps', 'capture_pose', 'orbit_rate', 'orbit_start'):
        assert runs[0][key] == runs[1][key], key
    steps = runs[0]['fixed_steps']
    assert set(runs[0]['capture_pose']) == {'warm', 'settle'} | set(map(str, range(1, steps)))
    frames = ['warm', *('step' + str(i) for i in range(1, steps)), 'settle']
    results = {}
    for stage in frames:
        linear = compare(folder, a, b, stage)
        assert linear['alpha_max'] == 0
        results[stage] = dict(linear=linear, agx255=display_error(folder, a, b, stage))
    return results


if __name__ == '__main__':
    folder, a, b = sys.argv[1:]
    print(json.dumps(orbit(Path(folder), a, b), allow_nan=False, indent=2))
