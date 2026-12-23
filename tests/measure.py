# SPDX-License-Identifier: GPL-3.0-or-later
"""Summarize viewport timings and compare raw linear RGBA images without recording paths.
Usage: python tests/measure.py <qa21> v025_fog_t1 package_fog_t1 eevee_fog_t1
"""
import json
from pathlib import Path
import sys
import numpy as np


def sustained(info, seconds=10):
    """Frame spacing is measured at POST_PIXEL, independent of pose submission."""
    start = info.get('motion_start')
    duration = info['seconds']
    if start is None or duration < seconds or duration % seconds or len(info['shown']) < 2:
        return None
    marks = np.asarray([item[2] - start for item in info['shown']], dtype=np.float64)
    assert np.all(np.diff(marks) > 0) and marks[0] >= 0
    # A timer tick can cross the endpoint while the last view is drawn.
    edges = np.arange(int(duration / seconds) + 1) * seconds
    counts = np.histogram(marks, bins=edges)[0]
    gaps = np.diff(marks) * 1000
    memory = np.asarray(info.get('memory', []), dtype=np.float64)
    peaks = []
    if len(memory):
        delta = memory[:, 0] - start
        for a, b in zip(edges, edges[1:]):
            samples = memory[(delta >= a) & (delta < b), 1]
            peaks.append(int(samples.max()) if len(samples) else None)
    return dict(interval_s=seconds, interval_fps=(counts / seconds).tolist(),
                interval_desktop_peak_mib=peaks, late_frames=int(len(marks)-counts.sum()),
                spacing_ms_p50_p95_p99_max=np.round(np.percentile(gaps, [50, 95, 99, 100]), 3).tolist())


def stats(folder, name, expected=32):
    info = json.loads((folder / (name + '.json')).read_text('utf8'))
    lines = (folder / (name + '.log')).read_text('utf8', errors='replace').splitlines()
    if info.get('fixed_steps'):
        raise ValueError("Lockstep images are for quality comparisons only")
    assert not info['errors'] and not info['alive'] and info['count'] > 0, name
    assert len(info['shown']) == info['count']
    records = [row for row in info['details'] if row.get('phase') == 'move']
    result = {key: info[key] for key in ('mode', 'kind', 'size', 'seconds', 'count', 'input', 'peak')}
    result['fps'] = round(info['fps'], 3)
    series = sustained(info)
    if series:
        result['sustained'] = series
    if info['mode'] == 'eevee':
        result['options'] = next((json.loads(line.split(' ', 1)[1]) for line in lines
                                  if line.startswith('SY_EEVEE_MATCH ')), None)
        return result
    assert records
    result['pose_to_display_ms'] = [round(x, 3) for x in info['latency']]
    result['median_post_to_display_ms'] = round(float(np.median(
        [(row['present'] - row['sent']) * 1000 for row in records])), 3)
    assert len(set(x[0] for x in info['shown'])) == info['count']
    assert all(a[0] < b[0] for a, b in zip(info['shown'], info['shown'][1:]))
    assert all(not row.get('cached') for row in records)
    result['moving_samples'] = sorted(set(row[3] for row in info['shown']))
    finals = [d for d in info['details'] if d.get('phase') == 'settle' and d.get('final')]
    assert finals and finals[-1]['samples'] == expected, (name, finals[-1] if finals else None)
    result['settled_samples'] = finals[-1]['samples']
    result['settle_ms'] = round(1000 * (finals[-1]['present'] - finals[-1]['sent']), 3)
    result['startup'] = next((json.loads(line.split(' ', 1)[1]) for line in lines
                              if line.startswith('SY_PREVIEW_STARTUP ')), {})
    path = ('sent', 'picked', 'submitted', 'ready', 'received', 'copied', 'uploaded', 'display', 'present')
    if all(all(k in row for k in path) for row in records):
        stamps = np.array([[row[k] for k in path] for row in records])
        intervals = np.diff(stamps, axis=1)
        assert np.isfinite(intervals).all() and np.all(intervals >= 0), name
        result['median_path_ms'] = {end + '-' + begin: round(float(med), 4)
            for begin, end, med in zip(path, path[1:], np.median(intervals, axis=0)*1000)}
    return result


def compare(folder, previous, candidate, stage='settle'):
    def rgba(name):
        image = np.load(folder / (name + '_' + stage + '_raw.npy'), allow_pickle=False)
        pixels = image.reshape(-1, 4).astype(np.float32)
        assert np.isfinite(pixels).all()
        return pixels
    a = rgba(previous)
    b = rgba(candidate)
    assert a.shape == b.shape
    delta = np.abs(a - b)
    # Raw linear RGB is unbounded. Report actual outliers, not a peak-normalized score.
    rgb = delta[:, :3]
    return dict(pixels=len(a), rgb_mae=float(rgb.mean()), rgb_p99=float(np.quantile(rgb, .99)),
                rgb_p999=float(np.quantile(rgb, .999)), rgb_max=float(rgb.max()),
                pixels_over_0p01=int(np.count_nonzero(rgb.max(axis=1) > .01)),
                alpha_max=float(delta[:, 3].max()))


def display_error(folder, previous, candidate, stage='settle'):
    """Use Blender's config.ocio via OCIO. Measured separately from viewport timings."""
    import os
    assert Path(os.environ['OCIO']).is_file()
    import OpenImageIO as oi
    def rgb(name):
        w, h = json.loads((folder / (name + '.json')).read_text('utf8'))['size']
        raw = np.load(folder / (name + '_' + stage + '_raw.npy'), allow_pickle=False)
        src = oi.ImageBuf(raw.astype(np.float32, copy=False).reshape(h, w, 4))
        view = oi.ImageBufAlgo.ociodisplay(src, 'sRGB', 'AgX', 'Linear Rec.709', nthreads=1)
        if view.has_error:
            raise RuntimeError(view.geterror())
        return 255 * view.get_pixels()[:, :, :3].clip(0, 1)
    a, b = rgb(previous), rgb(candidate)
    assert a.shape == b.shape
    diff = np.abs(a - b)
    peak = diff.max(axis=-1)
    return dict(rgb_mae=float(diff.mean()), rgb_p99=float(np.quantile(diff, .99)),
                rgb_max=float(diff.max()), pixels_above_1=int((peak > 1).sum()),
                pixels_above_4=int((peak > 4).sum()), pixels_above_8=int((peak > 8).sum()))


if __name__ == '__main__':
    root, old, new, *others = sys.argv[1:]
    root = Path(root)
    report = {name: stats(root, name) for name in (old, new, *others)}
    report['difference'] = {phase: compare(root, old, new, phase) for phase in ('warm', 'settle')}
    import os
    if os.environ.get('OCIO'):
        report['display_agx_255'] = display_error(root, old, new)
    print(json.dumps(report, indent=2, allow_nan=False))
