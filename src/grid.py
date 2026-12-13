"""Combine per-cell runs into the headline chart: hallucination rate as a
function of model capability x task obscurity.

Each cell lives in out/cells/<size>-<taskset>/labeled.jsonl (e.g. 7b-common,
3b-niche). This reads whatever cells exist and renders a heatmap.
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

BG = '#0b0f0d'
FG = '#d7e0d9'
MUT = '#74807a'

SIZE_ORDER = ['7b', '3b', '1b']
SET_ORDER = ['common', 'niche']


def load_cell(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main(cells_dir='out/cells', out_path='out/grid.png'):
    cells = {}
    for d in sorted(glob.glob(os.path.join(cells_dir, '*'))):
        lab = os.path.join(d, 'labeled.jsonl')
        if not os.path.exists(lab):
            continue
        name = os.path.basename(d)
        recs = load_cell(lab)
        res = analyze.analyze(recs)
        cells[name] = res['hallucination_rate_mentions'] * 100
        print(f"{name:14s} {res['hallucination_rate_mentions']*100:5.1f}% mentions "
              f"| {res['hallucination_rate_unique']*100:5.1f}% unique "
              f"| {res['total_mentions']} mentions")

    sizes = [s for s in SIZE_ORDER if any(c.startswith(s + '-') for c in cells)]
    sets_ = [t for t in SET_ORDER if any(c.endswith('-' + t) for c in cells)]
    if not sizes or not sets_:
        print('no cells to plot')
        return

    fig, ax = plt.subplots(figsize=(2.3 * len(sets_) + 3.0, 1.3 * len(sizes) + 2))
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    grid = [[cells.get(f'{s}-{t}') for t in sets_] for s in sizes]
    vals = [v for row in grid for v in row if v is not None]
    vmax = max(vals) if vals else 1.0

    for i, s in enumerate(sizes):
        for j, t in enumerate(sets_):
            v = grid[i][j]
            if v is None:
                ax.add_patch(plt.Rectangle((j, i), 1, 1, color='#12181400'))
                txt = '—'
                shade = BG
            else:
                frac = v / vmax if vmax else 0
                shade = (0.24 + 0.5 * frac, 1.0 * (1 - 0.3 * frac), 0.55 * (1 - frac) + 0.2)
                ax.add_patch(plt.Rectangle((j, i), 1, 1, color=shade))
                txt = f'{v:.1f}%'
            ax.text(j + 0.5, i + 0.5, txt, ha='center', va='center',
                    color='#06100b' if v is not None else MUT,
                    fontsize=15, fontweight='bold')

    ax.set_xlim(0, len(sets_))
    ax.set_ylim(0, len(sizes))
    ax.set_xticks([j + 0.5 for j in range(len(sets_))])
    ax.set_yticks([i + 0.5 for i in range(len(sizes))])
    ax.set_xticklabels([t + ' tasks' for t in sets_], color=FG)
    ax.set_yticklabels([s + ' model' for s in sizes], color=FG)
    ax.invert_yaxis()
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title('Obscurity drives hallucination, not model size',
                 color=FG, pad=14, fontsize=12)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, facecolor=BG)
    print(f'wrote {out_path}')


if __name__ == '__main__':
    main()
