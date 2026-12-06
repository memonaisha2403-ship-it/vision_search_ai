import threading


def chunk_labels(labels, batch_size=12):
    if batch_size < 1:
        raise ValueError('batch_size must be positive')
    unique = list(dict.fromkeys(' '.join(str(label).lower().split()) for label in labels if str(label).strip()))
    return [unique[index:index + batch_size] for index in range(0, len(unique), batch_size)]

class GroundingDinoService:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.model = None
                    cls._instance.processor = None
                    cls._instance.status = 'Not loaded'
                    cls._instance.device = None
        return cls._instance

    def load(self):
        if self.model is not None:
            return
        try:
            import torch
            from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
            from config import GROUNDING_DINO_MODEL
            self.status = f'Downloading/loading {GROUNDING_DINO_MODEL}...'
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
            self.processor = AutoProcessor.from_pretrained(GROUNDING_DINO_MODEL)
            self.model = AutoModelForZeroShotObjectDetection.from_pretrained(
                GROUNDING_DINO_MODEL,
                low_cpu_mem_usage=False,
                device_map=None,
            )
            self.model = self.model.to(self.device)
            self.model.eval()
            self.status = f'Ready ({self.device})'
        except Exception as exc:
            self.status = f'Unavailable: {exc}'
            raise RuntimeError(f'Could not load Grounding DINO. Check internet/cache and dependencies: {exc}')

    def clear_cache(self):
        self.model = None
        self.processor = None
        self.status = 'Cache cleared'

    def detect(self, image, labels, threshold=0.25, progress=None):
        self.load()
        import torch
        from config import DINO_LABEL_BATCH_SIZE
        label_chunks = chunk_labels(labels, DINO_LABEL_BATCH_SIZE)
        if not label_chunks:
            return []
        detections = []
        width, height = image.size
        for batch_index, prompt_labels in enumerate(label_chunks):
            text = ' . '.join(prompt_labels) + '.'
            inputs = self.processor(images=image, text=text, return_tensors='pt').to(self.device)
            with torch.no_grad():
                outputs = self.model(**inputs)
            target_sizes = torch.tensor([image.size[::-1]], device=self.device)
            results = self.processor.post_process_grounded_object_detection(
                outputs, inputs.input_ids, threshold=threshold,
                text_threshold=threshold, target_sizes=target_sizes
            )[0]
            if progress:
                progress((batch_index + 1) / len(label_chunks))
            labels_out = results.get('text_labels', results.get('labels', []))
            for score, label, box in zip(results['scores'], labels_out, results['boxes']):
                x1, y1, x2, y2 = [float(v) for v in box.cpu().tolist()]
                bbox = [max(0.0, min(float(width), x1)), max(0.0, min(float(height), y1)),
                        max(0.0, min(float(width), x2)), max(0.0, min(float(height), y2))]
                if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                    continue
                detections.append({'label': str(label).strip().lower().rstrip('.'), 'confidence': float(score), 'bbox': bbox})

        detections.sort(key=lambda item: item['confidence'], reverse=True)
        kept = []
        for candidate in detections:
            duplicate = False
            for existing in kept:
                if candidate['label'] != existing['label']:
                    continue
                ax1, ay1, ax2, ay2 = candidate['bbox']
                bx1, by1, bx2, by2 = existing['bbox']
                ix1, iy1, ix2, iy2 = max(ax1, bx1), max(ay1, by1), min(ax2, bx2), min(ay2, by2)
                intersection = max(0.0, ix2-ix1) * max(0.0, iy2-iy1)
                area_a = (ax2-ax1) * (ay2-ay1)
                area_b = (bx2-bx1) * (by2-by1)
                union = area_a + area_b - intersection
                if union and intersection / union >= 0.65:
                    duplicate = True
                    break
            if not duplicate:
                kept.append(candidate)
        return kept
