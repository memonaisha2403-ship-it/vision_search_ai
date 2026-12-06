import hashlib
import json


class SeedManager:
    @staticmethod
    def normalize(seed):
        if seed is None:
            return 2026
        try:
            return int(seed)
        except (TypeError, ValueError):
            encoded = str(seed).encode('utf-8')
            return int(hashlib.sha256(encoded).hexdigest()[:8], 16)

    @staticmethod
    def derive(job_seed, image_index):
        job_seed = SeedManager.normalize(job_seed)
        material = json.dumps({'job_seed': job_seed, 'image_index': image_index}, sort_keys=True)
        value = int(hashlib.sha256(material.encode()).hexdigest()[:8], 16)
        return value % 2147483647
