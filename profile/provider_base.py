from abc import ABC, abstractmethod
from schemas.profile import ProfileModel

class ProfileProvider(ABC):
    @abstractmethod
    def load(self, path: str) -> ProfileModel: ...
