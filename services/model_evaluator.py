import base64
import requests
from config import VISION_API_PROVIDER, VISION_API_KEY, VISION_API_MODEL

class ModelEvaluator:
    def status(self):
        if not VISION_API_KEY or not VISION_API_PROVIDER:
            return {'enabled': False, 'error': 'No API key/provider configured. Live evaluation is disabled.'}
        return {'enabled': True, 'provider': VISION_API_PROVIDER.lower(), 'model': VISION_API_MODEL or 'gpt-4o-mini'}

    def evaluate(self, image_path, question):
        configured = self.status()
        if not configured['enabled']:
            return configured
        if not image_path or not question:
            return {'enabled': False, 'error': 'An image and question are required for live evaluation.'}
        with open(image_path, 'rb') as image_file:
            encoded = base64.b64encode(image_file.read()).decode()
        provider = VISION_API_PROVIDER.lower()
        if provider == 'openai':
            url = 'https://api.openai.com/v1/chat/completions'
            headers = {'Authorization': f'Bearer {VISION_API_KEY}', 'Content-Type': 'application/json'}
            payload = {'model': VISION_API_MODEL or 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': question}, {'type': 'image_url', 'image_url': {'url': f'data:image/png;base64,{encoded}'}}]}]}
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            raw = response.json()['choices'][0]['message']['content']
            return {'enabled': True, 'raw': raw, 'normalized': normalize_answer(raw)}
        raise ValueError(f'Unsupported VISION_API_PROVIDER: {provider}')

def normalize_answer(text):
    return ' '.join(str(text).strip().lower().replace(',', '').replace('?', '').split())

def is_correct(raw, answer):
    return normalize_answer(raw) == normalize_answer(answer)
