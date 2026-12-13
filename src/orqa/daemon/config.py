import json
import os
from pathlib import Path
from typing import Any

from orqa.store.store import data_home


def config_path() -> Path:
    return data_home() / "config.json"

def load_config() -> dict[str , Any]:
    try :
        return json.loads(config_path().read_text(encoding = "utf-8"))
    except (OSError , ValueError) :
        return {}

def save_config(data : dict[str , Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents = True , exist_ok = True)
    tmp = path.parent.with_name("config.json.tmp")
    tmp.write_text(json.dumps(data , indent = 2) , encoding = "utf-8")
    os.chmod(tmp , 0o600)
    os.replace(tmp , path)


