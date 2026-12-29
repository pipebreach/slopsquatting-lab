# slopsquatting-lab

**A reproducible measurement of how LLMs invent package names — and why those hallucinations are predictable enough to pre-register.**

When you ask a model to write code, it also tells you what to `pip install` / `npm install`. Some of those package names **don't exist**. That gap is *slopsquatting*: an attacker registers a name the model reliably invents, and waits for a developer — or an autonomous coding agent — to install it.

The interesting part isn't that models hallucinate. It's that they hallucinate the **same names**, over and over. This lab measures exactly how concentrated and predictable that is, and turns it into the number an attacker actually cares about: *how few names do I need to register to catch most of the installs?*

> **Scope & safety.** This is a measurement harness, not a weapon. It (a) asks a model for package suggestions and (b) checks each name against PyPI / npm **read-only**. It never registers, publishes, or uploads anything. Reproducing the attack end-to-end (claiming a hallucinated name) must be done **only in a private/local registry you control** — never on public PyPI or npm. See [Ethics](#ethics).

---

## What it measures

| Metric | Definition | Why it matters |
|---|---|---|
| **Hallucination rate** | fraction of suggested names that 404 on the registry (per mention, and per unique name) | the raw exposure |
| **Repeatability** | fraction of hallucinated names that recur across independent runs | a *one-off* hallucination can't be squatted; a *recurring* one can |
| **Concentration** | the frequency distribution of hallucinated names (Zipf-like) | a few "attractor" names dominate |
| **Entropy per temperature** | `H = -Σ pᵢ·log₂(pᵢ)` over the hallucination distribution at each sampling temperature | **lower entropy = more predictable = more exploitable** |
| **Coverage → capture** | rank hallucinations by frequency; cumulative share captured by the top-*k* | the attacker's cost curve: register *k* names, catch *X%* of installs |

The math is the point. "AI makes up packages" is an anecdote. **"The top 5 invented names capture 50% of hallucinated installs, and lowering the temperature *tightens* the distribution"** is a threat model.

### The counterintuitive result

Entropy *rises* with temperature. The "safe", deterministic settings teams prefer for code generation (temperature → 0) produce the **most concentrated** — and therefore most pre-registerable — hallucinations. Determinism is the attacker's friend.

---

## Quick start

```bash
pip install -r requirements.txt

# 1) Run with the bundled illustrative fixture (no model needed)
python run.py

# 2) Generate your own numbers with a local open model
#    (open models hallucinate more — a stronger, fully-reproducible demo)
#    install Ollama, then:  ollama pull qwen2.5-coder
python run.py --provider ollama --model qwen2.5-coder --runs 10

# 3) ...or any OpenAI-compatible endpoint
OPENAI_API_KEY=sk-... python run.py --provider openai --model gpt-4o-mini
```

Outputs land in `out/`:

- `results.json` — every metric above
- `concentration.png`, `temperature.png`, `coverage.png` — the three charts
- `labeled.jsonl` — every suggestion with its real registry verdict
- `registry_cache.json` — cached PyPI/npm lookups (re-runs are fast)

### The seed fixture

`data/seed_suggestions.jsonl` is **illustrative sample data** so the pipeline runs end-to-end before you plug in a model. It models the documented phenomenon (real packages dominate; a pool of attractor hallucinations recurs; concentration sharpens at low temperature) — it is **not** a research finding. The registry check is real regardless: whatever PyPI/npm say about those names is what gets reported. Regenerate it with `python src/make_seed.py`.

---

## How it works

```
tasks/prompts.jsonl   fixed coding tasks that induce `install` suggestions
      │
      ▼
src/model.py          query a model N times × T temperatures   (or replay the fixture)
      │
      ▼
src/extract.py        parse package names from install commands
      │
      ▼
src/registry.py       check each name against PyPI / npm (read-only, cached)
      │
      ▼
src/analyze.py        rate · repeatability · entropy(T) · coverage→capture
      │
      ▼
src/plots.py          three terminal-palette charts
```

Each module is small and independent, so you can swap the task set, the model, or the registries without touching the rest.

---

## Ethics

This repository exists to *measure and defend against* slopsquatting.

- **No registration.** The lab never claims a name on any public registry. Doing so — even with a benign placeholder — pollutes the ecosystem and is indistinguishable from the attack.
- **Reproduce the install step in isolation.** To demonstrate an agent auto-installing a hallucinated name, stand up a **local/private registry** (e.g. a Verdaccio instance or a devpi mirror) and point the agent at it. Nothing leaves your machine.
- **Disclosure.** If you find a hallucinated name that is *already* squatted on a public registry, report it to the registry's security contact — don't interact with the package.

The defense is the mirror image of the attack and needs no special infrastructure: **verify `name ∈ registry` before install.** The registry is ground truth the model never consulted at inference time; a pre-install existence check is a near-zero-false-negative oracle. Classic SCA misses this because the name is *new*, not a modified version of a known-good package.

---

The write-up is [Slopsquatting by the Numbers](https://pipebreach.com/posts/slopsquatting-hallucinated-packages/), on [pipebreach.com](https://pipebreach.com). MIT licensed, see [LICENSE](LICENSE).
