import os
import json

DEFAULT_MOUNT_PATH = '/data/config.json'

def get_config_path():
    # Prefer mounted /data if writable, else use repo-local ./data/config.json
    try:
        if os.path.isdir('/data') and os.access('/data', os.W_OK):
            return DEFAULT_MOUNT_PATH
    except Exception:
        pass
    # fallback to workspace-local data folder
    repo_data = os.path.join(os.getcwd(), 'data', 'config.json')
    return repo_data


def read_config():
    path = get_config_path()
    try:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    # fallback: environment variable
    api_key = os.environ.get('DEEPSEEK_API_KEY') or os.environ.get('DEEPSEEK_API_KEY')
    if api_key:
        return {'api_key': api_key}
    return {}


def write_config(data: dict):
    path = get_config_path()
    dirpath = os.path.dirname(path)
    os.makedirs(dirpath, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f)
