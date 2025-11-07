from typing import Final

import yaml

CONFIG: Final = yaml.safe_load(open("src/resources/config.yaml", encoding="UTF-8"))

def load_config():
    return CONFIG