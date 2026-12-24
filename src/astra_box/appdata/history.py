import json
from pathlib import Path

from astra_box.appdata import paths

def __history_path() -> Path:
    return paths.data_dir() / 'history.json'

def history_exist() -> bool:
    return __history_path().is_file()

def get_last():
    a = get_list()
    if len(a)>0:
        return a[-1]
    return None

def get_list():
    path = __history_path()
    if path.is_file():
        with open(path, 'r') as f:
            a = json.loads(f.read())
    else:
        a = []
    return a

def add_new(ws: str):
    a = get_list()
    b = [x for x in a if x!= ws]
    b.append(ws)
    path = __history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        f.write(json.dumps(b))
