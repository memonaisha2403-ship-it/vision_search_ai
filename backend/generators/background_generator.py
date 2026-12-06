import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


class BackgroundGenerator:
    def generate(self, width, height, rng, config):
        environment = config.get('environment', 'neutral')
        palettes = {
            'neutral': ((225, 228, 232), (245, 246, 247)),
            'industrial': ((95, 102, 108), (145, 150, 150)),
            'metallic': ((132, 138, 145), (205, 210, 212)),
            'laboratory': ((205, 215, 220), (238, 242, 243)),
            'workbench': ((116, 92, 64), (168, 137, 98)),
        }
        start, end = palettes.get(environment, palettes['neutral'])
        yy, xx = np.mgrid[0:height, 0:width]
        sx = xx / max(width - 1, 1)
        sy = yy / max(height - 1, 1)
        vertical = 0.65 * sx + 0.35 * sy
        numpy_rng = np.random.default_rng(rng.randint(0, 2147483647))
        noise = numpy_rng.normal(0, config.get('texture', 3), (height, width))
        arr = np.zeros((height, width, 3), dtype=np.float32)
        for channel in range(3):
            arr[:, :, channel] = (start[channel] * (1 - vertical) + end[channel] * vertical) + noise
        arr = np.clip(arr, 0, 255).astype(np.uint8)
        image = Image.fromarray(arr, 'RGB')

        draw = ImageDraw.Draw(image)
        if environment in ('industrial', 'metallic', 'workbench'):
            spacing = max(40, width // 10)
            for x in range(0, width, spacing):
                draw.line((x, 0, x, height), fill=(255, 255, 255, 35), width=1)
            for y in range(0, height, spacing):
                draw.line((0, y, width, y), fill=(40, 40, 40, 25), width=1)

        shadow = config.get('shadow', True)
        if shadow:
            shadow_layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shadow_layer)
            for _ in range(rng.randint(2, 5)):
                x = rng.randint(0, width)
                y = rng.randint(0, height)
                rx = rng.randint(width // 12, width // 4)
                ry = rng.randint(height // 20, height // 8)
                sd.ellipse((x-rx, y-ry, x+rx, y+ry), fill=(20, 25, 28, rng.randint(12, 28)))
            shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(max(3, width // 150)))
            image = Image.alpha_composite(image.convert('RGBA'), shadow_layer).convert('RGB')
        return image
