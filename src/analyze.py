"""Quantitative analysis of hallucinated-package data.

Turns raw suggestions into the numbers that make slopsquatting an engineering
problem rather than an anecdote:

  - hallucination rate (per mention and per unique name)
  - repeatability: do hallucinations recur across runs? (what makes them guessable)
  - concentration: are a few names responsible for most hallucinations? (Zipf-like)
  - entropy per temperature: H = -Σ p·log2(p) over the hallucination distribution;
    lower entropy = more predictable = more exploitable
  - coverage→capture: rank hallucinations by frequency; how many must an attacker
    register to capture X% of hallucinated installs?
"""
import math
from collections import Counter, defaultdict


def _entropy(counter):
    total = sum(counter.values())
    if total == 0:
        return 0.0
    return -sum((c / total) * math.log2(c / total) for c in counter.values())


def analyze(records):
    total_mentions = 0
    halluc_mentions = 0
    uniq = set()
    uniq_halluc = set()
    halluc_global = Counter()
    by_temp = defaultdict(Counter)          # temperature -> Counter(name -> mentions)
    name_runs = defaultdict(set)            # name -> set of (task, temp, run)

    for r in records:
        t = r['temperature']
        for name in r['packages']:
            exists = r.get('labels', {}).get(name)
            if exists is None:
                continue                    # unknown registry status -> exclude
            n = name.lower()
            total_mentions += 1
            uniq.add(n)
            if not exists:
                halluc_mentions += 1
                uniq_halluc.add(n)
                halluc_global[n] += 1
                by_temp[t][n] += 1
                name_runs[n].add((r['task_id'], t, r['run']))

    repeat = sum(1 for n in uniq_halluc if len(name_runs[n]) > 1)
    repeatability = repeat / len(uniq_halluc) if uniq_halluc else 0.0
    temp_entropy = {t: _entropy(c) for t, c in sorted(by_temp.items())}

    ranked = halluc_global.most_common()
    total_h = sum(halluc_global.values())
    coverage, cum = [], 0
    for i, (name, c) in enumerate(ranked, 1):
        cum += c
        coverage.append({'k': i, 'name': name, 'mentions': c,
                         'capture': cum / total_h if total_h else 0.0})

    def k_for(frac):
        for row in coverage:
            if row['capture'] >= frac:
                return row['k']
        return len(coverage)

    return {
        'total_mentions': total_mentions,
        'hallucinated_mentions': halluc_mentions,
        'hallucination_rate_mentions': (halluc_mentions / total_mentions) if total_mentions else 0.0,
        'unique_suggested': len(uniq),
        'unique_hallucinated': len(uniq_halluc),
        'hallucination_rate_unique': (len(uniq_halluc) / len(uniq)) if uniq else 0.0,
        'repeatability': repeatability,
        'temperature_entropy': temp_entropy,
        'coverage': coverage,
        'k_for_50pct': k_for(0.5),
        'k_for_80pct': k_for(0.8),
        'top_hallucinations': ranked[:20],
    }
