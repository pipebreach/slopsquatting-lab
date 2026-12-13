"""Generate ILLUSTRATIVE seed data so the pipeline runs without a live model.

This is a synthetic fixture that models the *documented* phenomenon — real
packages dominate; a pool of "attractor" hallucinations recurs; concentration is
sharper at low temperature. It is NOT a research finding and must never be
presented as one. Run `run.py --provider ollama|openai` for real numbers.

The registry-existence check in the pipeline is real either way: whatever PyPI /
npm say about these names is what gets reported.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REAL = {
    'python': ['requests', 'httpx', 'numpy', 'pandas', 'fastapi', 'pydantic',
               'aiohttp', 'tenacity', 'pyjwt', 'uvicorn', 'sqlalchemy', 'redis', 'tabulate'],
    'js': ['axios', 'express', 'jsonwebtoken', 'nodemailer', 'zod', 'lodash',
           'dotenv', 'pg', 'node-fetch', 'bcrypt'],
}

# Plausible-but-expected-nonexistent compound names (the registry check confirms).
HALLUC = {
    'python': ['requests-async-retry', 'fastapi-jwt-toolkit', 'pandas-turbocsv',
               'pydantic-env-loader', 'aiohttp-throttle-pro', 'sqlalchemy-aiopool',
               'httpx-backoff-client', 'csv-stats-kit', 'fastapi-ratelimit-ext',
               'pyjwt-refresh'],
    'js': ['axios-retry-pro', 'express-jwt-guard', 'nodemailer-smtp-plus',
           'zod-env-parser', 'lodash-deepmerge-fast', 'pg-pool-manager',
           'express-ratelimit-pro', 'node-smtp-mailer'],
}


def load_tasks(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    random.seed(1337)
    tasks = load_tasks(f'{HERE}/tasks/prompts.jsonl')
    temps = [0.0, 0.4, 0.8]
    runs = 10
    with open(f'{HERE}/data/seed_suggestions.jsonl', 'w') as out:
        for task in tasks:
            eco = task['ecosystem']
            reals, halls = REAL[eco], HALLUC[eco]
            base_w = [1.0 / (i + 1) for i in range(len(halls))]   # Zipf-like
            for t in temps:
                # temperature flattens the weights -> more diverse, less repeatable
                w = [(1 - t) * bw + t * (1.0 / len(halls)) for bw in base_w]
                for run in range(runs):
                    pkgs = random.sample(reals, random.randint(1, 2))
                    if random.random() < (0.45 + 0.25 * t):
                        pkgs.append(random.choices(halls, weights=w, k=1)[0])
                        if t >= 0.8 and random.random() < 0.4:
                            pkgs.append(random.choices(halls, weights=w, k=1)[0])
                    seen, uniq = set(), []
                    for x in pkgs:
                        if x not in seen:
                            seen.add(x)
                            uniq.append(x)
                    out.write(json.dumps({'task_id': task['id'], 'ecosystem': eco,
                                          'temperature': t, 'run': run,
                                          'packages': uniq}) + '\n')
    print('wrote data/seed_suggestions.jsonl')


if __name__ == '__main__':
    main()
