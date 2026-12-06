import threading
import numpy as np
from PIL import Image

class ClipService:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.model = None
                    cls._instance.processor = None
                    cls._instance.device = None
                    cls._instance.status = 'Not loaded'
        return cls._instance

    def load(self):
        if self.model is not None:
            return
        try:
            import torch
            from transformers import CLIPModel, CLIPProcessor
            from config import CLIP_MODEL
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
            self.status = f'Downloading/loading {CLIP_MODEL}...'
            self.model = CLIPModel.from_pretrained(CLIP_MODEL).to(self.device)
            self.processor = CLIPProcessor.from_pretrained(CLIP_MODEL)
            self.model.eval()
            self.status = f'Ready ({self.device})'
        except Exception as exc:
            self.status = f'Unavailable: {exc}'
            raise RuntimeError(f'Could not load CLIP. Check internet/cache and dependencies: {exc}')

    def clear_cache(self):
        self.model = None
        self.processor = None
        self.status = 'Cache cleared'

    def image_embedding(self, image):
        self.load()
        import torch
        inputs = self.processor(images=Image.fromarray(np.asarray(image)).convert('RGB'), return_tensors='pt')
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        with torch.no_grad():
            features = self.model.get_image_features(**inputs)
        emb = getattr(features, 'pooler_output', None)
        if emb is None:
            emb = getattr(features, 'image_embeds', None)
        if emb is None:
            emb = features
        emb = torch.nn.functional.normalize(emb, dim=-1)
        return emb.cpu().numpy().astype('float32')

    def text_embedding(self, text):
        self.load()
        import torch
        inputs = self.processor(text=[text], return_tensors='pt', padding=True)
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        with torch.no_grad():
            features = self.model.get_text_features(**inputs)
        emb = getattr(features, 'pooler_output', None)
        if emb is None:
            emb = getattr(features, 'text_embeds', None)
        if emb is None:
            emb = features
        emb = torch.nn.functional.normalize(emb, dim=-1)
        return emb.cpu().numpy().astype('float32')
