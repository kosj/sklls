"""python PNBerserkerGaitReportV001.py <capture.json> [segments, default Walk,Run] [seconds to skip, default 2]

What the walk and the run look like on the game's body, from a capture with tracked bones (PNBerserkerCaptureV001.ps1 -Walk -WalkSeconds 8 -RunSeconds 8 -NoRender).
Written after the user's fifth remark about the walk (2026-12-29); each line is one of the complaints in numbers:
  balance   hips, chest and head to the side of his path: mean near 0, hips move towards the standing foot (2 to 4 cm), the head hardly
  passing   nearest distance of the two shins and of the two boots (a boot is about 11 cm wide: below 12 cm between the axes they touch)
  slide     how fast the ball of the standing foot moves over the ground, cm/s (median and 90th percentile)
  own gait  share of his own clips, how far the hidden source and the body that makes the step sounds are out of step (strides)
"""
import json, sys

import numpy as np

J = json.load(open(sys.argv[1], encoding='utf-8')); SEG = (sys.argv[2] if len(sys.argv) > 2 else 'Walk,Run').split(','); SKIP = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0


def nearest(a0, a1, b0, b1):
    u = np.linspace(0, 1, 13)[:, None, None]; p = a0 + (a1 - a0) * u; q = b0 + (b1 - b0) * u
    return min(np.linalg.norm(x - y, axis=1).min() for x in p for y in q), np.min([np.linalg.norm(x - y, axis=1) for x in p for y in q], axis=0)


for name in SEG:
    R = [r for r in J['frames'] if r['segment'] == name]
    if not R: continue
    z = R[0]['location'][2]; off = next((i for i, r in enumerate(R) if abs(r['location'][2] - z) > 25), len(R))
    if off < len(R): print('== %s  left the stage after %.1f s: only the frames before that count' % (name, R[off]['t'] - R[0]['t'])); R = R[:max(off - 6, 1)]
    R = [r for r in R if r['t'] >= R[0]['t'] + SKIP]; t = np.array([r['t'] for r in R]); speed = np.array([r['speed'] for r in R])
    loc = np.array([r['location'] for r in R]); yaw = np.radians([r['yaw'] for r in R]); f = np.stack([np.cos(yaw), np.sin(yaw)], 1); right = np.stack([-f[:, 1], f[:, 0]], 1)
    W = lambda k: np.array([r['posture']['track']['PNBerserkerBody:' + k] for r in R])
    P = {k: np.stack([((W(k)[:, :2] - loc[:, :2]) * right).sum(1), ((W(k)[:, :2] - loc[:, :2]) * f).sum(1), W(k)[:, 2]], 1) for k in ('pelvis', 'spine_05', 'head', 'foot_l', 'foot_r', 'ball_l', 'ball_r', 'calf_l', 'calf_r', 'thigh_l', 'thigh_r')}
    left = P['ball_l'][:, 2] < P['ball_r'][:, 2]; print('== %s  %d frames, %.0f cm/s' % (name, len(R), np.median(speed)))
    for k in ('pelvis', 'spine_05', 'head'):
        x = P[k][:, 0]; print('  %-8s side %5.1f  range %4.1f  over the left foot %5.1f, over the right %5.1f' % (k, x.mean(), np.ptp(x), x[left].mean(), x[~left].mean()))
    for k in 'lr':
        m = left if k == 'l' else ~left; print('  foot_%s   side while it stands %5.1f, while it swings %5.1f' % (k, P['foot_' + k][m, 0].mean(), P['foot_' + k][~m, 0].mean()))
    hip = P['thigh_l'][:, 2] - P['thigh_r'][:, 2]; print('  hip line left minus right %.1f cm on the left foot, %.1f on the right; pelvis height %.1f to %.1f' % (hip[left].mean(), hip[~left].mean(), P['pelvis'][:, 2].min() - loc[:, 2].mean(), P['pelvis'][:, 2].max() - loc[:, 2].mean()))
    shin, _ = nearest(P['calf_l'], P['foot_l'], P['calf_r'], P['foot_r']); boot, each = nearest(P['foot_l'], P['ball_l'], P['foot_r'], P['ball_r'])
    print('  shins pass %.1f cm apart, boots %.1f (axis to axis), knees at least %.1f' % (shin, boot, np.abs(P['calf_l'][:, 0] - P['calf_r'][:, 0]).min()))
    slide = []
    for k in 'lr':
        b = W('ball_' + k); v = np.linalg.norm(np.gradient(b[:, :2], t, axis=0), axis=1); down = b[:, 2] < np.percentile(b[:, 2], 8) + 1.0; down &= np.roll(down, 1) & np.roll(down, -1); slide += list(v[1:-1][down[1:-1]])
    if slide: print('  standing ball slides %.0f cm/s (median), %.0f (90 %%), %d samples' % (np.median(slide), np.percentile(slide, 90), len(slide)))
    y = P['foot_l'][:, 1] - P['foot_r'][:, 1]; c = t[:-1][(y[:-1] < 0) & (y[1:] >= 0)]
    if len(c) > 1: d = np.diff(c).mean(); print('  stride %.3f s, %.0f cm; widest step %.0f cm' % (d, d * np.median(speed), np.abs(y).max()))
    own = np.array([r['posture'].get('own_gait', [0, 0, 0]) for r in R]); print('  own gait %.2f to %.2f; source out of step %.3f, step sounds %.3f strides (90 %%)' % (own[:, 0].min(), own[:, 0].max(), np.percentile(np.abs(own[:, 1]), 90), np.percentile(np.abs(own[:, 2]), 90)))
