from abc import ABC, abstractmethod


class BaseAnnotation(ABC):
    @abstractmethod
    def validate(self):
        raise NotImplementedError

    @abstractmethod
    def to_dict(self):
        raise NotImplementedError
