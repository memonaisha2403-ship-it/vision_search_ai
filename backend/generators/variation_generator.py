DIFFICULTIES = {
    'easy': {'object_count_min': 2, 'object_count_max': 4, 'defect_count': 1, 'overlap': False, 'defect_scale': 1.0},
    'medium': {'object_count_min': 3, 'object_count_max': 7, 'defect_count': 2, 'overlap': True, 'defect_scale': 0.75},
    'hard': {'object_count_min': 5, 'object_count_max': 9, 'defect_count': 3, 'overlap': True, 'defect_scale': 0.55}
}


class VariationGenerator:
    def settings(self, difficulty, overrides=None):
        settings = dict(DIFFICULTIES.get(difficulty, DIFFICULTIES['medium']))
        if overrides:
            settings.update(overrides)
        return settings
