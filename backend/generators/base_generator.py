from abc import ABC, abstractmethod


class BaseGenerator(ABC):
    generator_version = 'phase02.1'

    @abstractmethod
    def generate(self, seed, config):
        raise NotImplementedError
