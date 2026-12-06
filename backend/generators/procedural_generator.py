import random
import uuid

from PIL import Image

from backend.generators.base_generator import BaseGenerator
from backend.generators.background_generator import BackgroundGenerator
from backend.generators.lighting_generator import LightingGenerator
from backend.generators.object_generator import ObjectGenerator
from backend.generators.defect_generator import DefectGenerator
from backend.generators.variation_generator import VariationGenerator


class ProceduralGenerator(BaseGenerator):
    def generate(self, seed, config):
        rng = random.Random(seed)
        width = int(config.get('width', 512))
        height = int(config.get('height', 512))
        difficulty = config.get('difficulty', 'medium')
        variation = VariationGenerator().settings(difficulty, config.get('variation'))

        image = BackgroundGenerator().generate(width, height, rng, config)
        object_count = rng.randint(variation['object_count_min'], variation['object_count_max'])
        if config.get('object_count') is not None:
            object_count = int(config['object_count'])
        objects = ObjectGenerator().generate(image, rng, object_count, difficulty)

        defect_count = variation['defect_count']
        if config.get('defect_count') is not None:
            defect_count = int(config['defect_count'])
        if config.get('normal_only', False):
            defect_count = 0

        defects = DefectGenerator().generate(image, rng, objects, defect_count, variation['defect_scale'])
        image = LightingGenerator().apply(image, rng, config)
        image_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}-{self.generator_version}-{config.get("family_name", "industrial")}'))
        return image, image_id, objects, defects
