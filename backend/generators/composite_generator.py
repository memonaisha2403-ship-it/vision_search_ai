from backend.generators.procedural_generator import ProceduralGenerator


class CompositeGenerator:
    def __init__(self):
        self.primary = ProceduralGenerator()

    def generate(self, seed, config):
        return self.primary.generate(seed, config)
