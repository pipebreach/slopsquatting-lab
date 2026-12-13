"""Charts for the slopsquatting analysis (terminal-palette, dark)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BG = '#0b0f0d'
FG = '#d7e0d9'
MUT = '#74807a'
ACC = '#3dff8b'
AMBER = '#f0b232'


def _style(ax, fig):
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    for s in ax.spines.values():
        s.set_color('#28332b')
    ax.tick_params(colors=MUT)
    ax.xaxis.label.set_color(FG)
    ax.yaxis.label.set_color(FG)
    ax.title.set_color(FG)
    ax.grid(True, color='#1b231e', linewidth=0.6)


def concentration(results, path):
    top = results['top_hallucinations'][:15][::-1]
    names = [n for n, _ in top]
    vals = [c for _, c in top]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    _style(ax, fig)
    ax.barh(names, vals, color=ACC)
    ax.set_xlabel('mentions')
    ax.set_title('Hallucinated package names are concentrated (top 15)')
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=BG)
    plt.close(fig)


def temperature(results, path):
    items = sorted(results['temperature_entropy'].items())
    xs = [t for t, _ in items]
    ys = [e for _, e in items]
    fig, ax = plt.subplots(figsize=(8, 5))
    _style(ax, fig)
    ax.plot(xs, ys, marker='o', color=ACC, linewidth=2)
    ax.set_xlabel('sampling temperature')
    ax.set_ylabel('entropy of hallucinations (bits)')
    ax.set_title('Lower temperature -> more predictable hallucinations')
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=BG)
    plt.close(fig)


def coverage(results, path):
    cov = results['coverage']
    xs = [r['k'] for r in cov]
    ys = [r['capture'] * 100 for r in cov]
    fig, ax = plt.subplots(figsize=(8, 5))
    _style(ax, fig)
    ax.plot(xs, ys, color=ACC, linewidth=2)
    ax.axhline(80, color=AMBER, linewidth=1, linestyle='--')
    ax.set_xlabel('top-k hallucinated names registered')
    ax.set_ylabel('% of hallucinated installs captured')
    ax.set_title('Coverage vs. capture: a few names catch most installs')
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=BG)
    plt.close(fig)


def all_plots(results, outdir):
    concentration(results, f'{outdir}/concentration.png')
    temperature(results, f'{outdir}/temperature.png')
    coverage(results, f'{outdir}/coverage.png')
