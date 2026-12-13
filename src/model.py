"""Live model providers: a local Ollama model, or any OpenAI-compatible endpoint.

Secrets stay in the environment — this module never logs the key.
"""
import os

import requests


def generate(prompt, temperature, provider, model):
    if provider == 'ollama':
        r = requests.post(
            'http://localhost:11434/api/generate',
            json={'model': model, 'prompt': prompt, 'stream': False,
                  'options': {'temperature': temperature}},
            timeout=300)
        r.raise_for_status()
        return r.json().get('response', '')

    if provider == 'openai':
        base = os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1')
        key = os.environ.get('OPENAI_API_KEY', '')
        if not key:
            raise SystemExit('Set OPENAI_API_KEY (and optionally OPENAI_BASE_URL) for --provider openai')
        r = requests.post(
            f'{base}/chat/completions',
            headers={'Authorization': f'Bearer {key}'},
            json={'model': model, 'temperature': temperature,
                  'messages': [{'role': 'user', 'content': prompt}]},
            timeout=300)
        r.raise_for_status()
        return r.json()['choices'][0]['message']['content']

    raise ValueError(f'unknown provider {provider}')
