#!/usr/bin/env python3
"""Slopsquatting lab — orchestrator.

Measures how often an LLM invents package names, how concentrated and repeatable
those hallucinations are, how sampling temperature affects them, and how few
names an attacker would need to register to capture most hallucinated installs.

  python run.py                         # illustrative seed fixture (no model)
  python run.py --provider ollama --model qwen2.5-coder
  OPENAI_API_KEY=... python run.py --provider openai --model gpt-4o-mini

Registry existence checks hit PyPI / npm for real.
"""
import argparse
import json
import os
import sys

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src')
sys.path.insert(0, SRC)

import analyze          # noqa: E402
import extract          # noqa: E402
import model as modelapi  # noqa: E402
import plots            # noqa: E402
import registry         # noqa: E402
import requests         # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def records_live(tasks, temps, runs, provider, model_name, outdir):
    recs = []
    with open(os.path.join(outdir, 'raw_completions.txt'), 'w') as rawf:
        for task in tasks:
            for t in temps:
                for run in range(runs):
                    try:
                        text = modelapi.generate(task['prompt'], t, provider, model_name)
                    except Exception as e:
                        text = ''
                        print(f'  ! generation failed (task={task["id"]} T={t} run={run}): {e}')
                    rawf.write(f'--- task={task["id"]} T={t} run={run} ---\n{text}\n\n')
                    pkgs = extract.extract_packages(text, task['ecosystem'])
                    recs.append({'task_id': task['id'], 'ecosystem': task['ecosystem'],
                                 'temperature': t, 'run': run, 'packages': pkgs})
                    print(f'  {task["id"]:22s} T={t} run={run}: {pkgs}', flush=True)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--provider', choices=['replay', 'ollama', 'openai'], default='replay')
    ap.add_argument('--model', default='qwen2.5-coder')
    ap.add_argument('--temperatures', default='0.0,0.4,0.8')
    ap.add_argument('--runs', type=int, default=10)
    ap.add_argument('--tasks', default=os.path.join(HERE, 'tasks', 'prompts.jsonl'))
    ap.add_argument('--out', default=os.path.join(HERE, 'out'))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    registry.init_cache(os.path.join(args.out, 'registry_cache.json'))

    if args.provider == 'replay':
        recs = load_jsonl(os.path.join(HERE, 'data', 'seed_suggestions.jsonl'))
        sample = True
    else:
        temps = [float(x) for x in args.temperatures.split(',')]
        tasks = load_jsonl(args.tasks)
        recs = records_live(tasks, temps, args.runs, args.provider, args.model, args.out)
        sample = False

    sess = requests.Session()
    sess.headers['User-Agent'] = 'slopsquatting-lab/1.0 (research)'
    cache = {}
    for r in recs:
        labels = {}
        for name in r['packages']:
            key = (r['ecosystem'], name.lower())
            if key not in cache:
                cache[key] = registry.exists(name, r['ecosystem'], session=sess, pause=0.02)
            labels[name] = cache[key]
        r['labels'] = labels

    with open(os.path.join(args.out, 'labeled.jsonl'), 'w') as f:
        for r in recs:
            f.write(json.dumps(r) + '\n')

    results = analyze.analyze(recs)
    results['_sample_data'] = sample
    with open(os.path.join(args.out, 'results.json'), 'w') as f:
        json.dump(results, f, indent=2)
    plots.all_plots(results, args.out)

    tag = '  [SAMPLE DATA — run with --provider ollama/openai for real numbers]' if sample else ''
    print(f"""
Slopsquatting lab — results{tag}
  analysed        : {results['total_mentions']} mentions, {results['unique_suggested']} unique names
  hallucination   : {results['hallucination_rate_mentions'] * 100:.1f}% of mentions | {results['hallucination_rate_unique'] * 100:.1f}% of unique names
  repeatability   : {results['repeatability'] * 100:.1f}% of hallucinated names recur across runs
  attacker reach  : top {results['k_for_80pct']} names capture 80% of hallucinated installs (top {results['k_for_50pct']} -> 50%)
  charts          : out/concentration.png, out/temperature.png, out/coverage.png
""")


if __name__ == '__main__':
    main()
