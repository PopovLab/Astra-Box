import json
from pathlib import Path

from astra_box.appdata import paths

__instance = {
        'Astra Profiles':{
            "Astra-6 a4": {
                'home' : '/home/tmp8/ASTRA-6',
                'profile' : 'a4',
                'dest' : '\\\\wsl$\\Ubuntu-20.04\\home\\tmp8\\ASTRA-6'
            },
            "Astra-7 a3": {
                'home' : '/home/tmp8/ASTRA-7',
                'profile' : 'a3',
                'dest' : '//wsl$/Ubuntu-20.04/home/tmp8/ASTRA-7',
            },        
        }
    }

def get_config_path() -> str:
    return str(paths.data_dir() / 'config.json')

def get():
    global __instance
    path = get_config_path()
    if Path(path).is_file():
        with open(path) as json_file:
            __instance = json.load(json_file)
    return __instance

def save():
    global __instance
    paths.data_dir().mkdir(parents=True, exist_ok=True)
    with open(get_config_path(), "w") as json_file:
        json.dump(__instance, json_file, indent=2)


def get_astra_profile_list():
    cfg = get()
    return list(cfg['Astra Profiles'].keys())

def get_astra_profile(profile_name):
    cfg = get()
    return cfg['Astra Profiles'][profile_name]


# таймаут расчёта по умолчанию (сек), если в config.json не задан
DEFAULT_RUN_TIMEOUT = 600


def get_run_timeout() -> int:
    """Таймаут расчёта по умолчанию (сек) из data/config.json: блок "Run".timeout."""
    cfg = get()
    run = cfg.get('Run') or {}
    value = run.get('timeout', DEFAULT_RUN_TIMEOUT)
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return DEFAULT_RUN_TIMEOUT
