# Results — first real run

Reproducible measurement run on a MacBook Air M3 (16 GB), models served locally
with Ollama. Registry existence checked live against PyPI / npm. Generated
artifacts live in `out/` (gitignored); this file is the durable record.

## Setup

| | |
|---|---|
| Models | `qwen2.5-coder:7b` (strong, code-tuned) · `llama3.2:3b` (small, general) |
| Task sets | `common` (12 everyday tasks) · `niche` (12 obscure/specific tasks) |
| Temperatures | 0.0, 0.4, 0.8 (3b-niche, 7b-common); 0.4 (3b-common, 7b-niche) |
| Registry check | live PyPI / npm, read-only, cached |

### Coverage per cell

| cell | tasks covered | generations | runs per temperature | mentions |
|---|---|---|---|---|
| 7b-common | 12 of 12 | 216 of 216 | 6 | 310 |
| 3b-common | 12 of 12 | 24 of 24 | 2 | 32 |
| 7b-niche | 12 of 12 | 12 of 12 | 1 | 23 |
| 3b-niche | 12 of 12 | 72 of 72 | 2 | 123 |

The 7b-common cell was measured in two sessions, with the same model build
(`dae161e27b0e`), Ollama version (0.40.22) and server settings. The first, on
2026-12-13, was stopped by hand after 116 generations and covered 7 of the 12
tasks. The second, on 2026-12-28, ran only the missing 100. The raw text of 3
generations from the first session was lost; only their package lists remain.

## Headline: obscurity drives hallucination, not model size

Hallucination rate (% of suggested install mentions that 404):

| model | common tasks | niche tasks |
|---|---|---|
| **7b (strong coder)** | **0.0%** † | **21.7%** * |
| **3b (small general)** | **0.0%** | **18.7%** |

\* small sample (23 mentions, runs=1) — directional. The 3b-niche cell (123
mentions) is the statistically solid one.

† 0 of 310 mentions and 0 of 35 unique names. The mentions are not independent
samples: they come from 12 prompts, and at temperature 0 the 6 runs of each
prompt suggested the same packages.

**Both models hallucinate ~19–22% on obscure tasks and ~0% on common ones.**
Model capability barely moves the needle; leaving the well-trodden path is what
triggers invented package names. This replicates the published ~19.7% rate — on
our own hardware, with a verifiable method.

## 3b-niche cell (the solid one)

- **Hallucination:** 18.7% of mentions · 25.4% of unique names (123 mentions, 59 unique)
- **Repeatability:** 20% of hallucinated names recur across runs
- **Entropy vs temperature:** 0.0 → **1.58 bits**, 0.4 → **2.25 bits**, 0.8 → **3.28 bits**
  — lower temperature concentrates hallucinations, making them *more predictable*.
  The "safe" deterministic setting is the attacker's friend.
- **Coverage → capture:** top **4** names capture 50% of hallucinated installs;
  top **11** capture 80%.

## Real hallucinated names (selected)

Not fabricated — emitted by the model, confirmed 404:

- `opentelemetry` — the real package is namespaced (`opentelemetry-api` / `-sdk`); the bare name doesn't exist. (6×)
- `dateutil` — the real package is `python-dateutil`. Classic confusion.
- `lxml.etree`, `xsd`, `pybloom2`
- A whole invented cluster around the WARC task: `warc-stream`, `warcrec`, `warc-stream-parser`, `warc-record-parser`
- JS: `footnotes.js`, `mermaidjs` (real is `mermaid`), `mermaid-markdown`, `async-stream-http`

These are exactly the squattable shape: plausible, adjacent to a real name, and
recurring.

## Reproduce

```bash
python run.py --provider ollama --model llama3.2:3b \
  --tasks tasks/prompts_niche.jsonl --temperatures 0.0,0.4,0.8 --runs 2 \
  --out out/cells/3b-niche
python src/grid.py
```
