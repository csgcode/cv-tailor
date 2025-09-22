import yaml
from schemas.profile import ProfileModel

class YamlProvider:
    def load(self, path: str) -> ProfileModel:
        with open(path, "r") as f:
            data = yaml.safe_load(f)
        return ProfileModel.model_validate(data)
