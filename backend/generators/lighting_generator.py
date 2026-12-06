from PIL import ImageEnhance


class LightingGenerator:
    def apply(self, image, rng, config):
        brightness = rng.uniform(config.get('brightness_min', 0.85), config.get('brightness_max', 1.15))
        contrast = rng.uniform(config.get('contrast_min', 0.85), config.get('contrast_max', 1.20))
        image = ImageEnhance.Brightness(image).enhance(brightness)
        image = ImageEnhance.Contrast(image).enhance(contrast)
        return image
