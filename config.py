import json
import os

CONFIG_FILE = 'config.json'


def load_config():
    """Carrega as configurações do arquivo JSON."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                conteudo = f.read().strip()
                if conteudo:
                    return json.loads(conteudo)
                else:
                    return {'root_path': ''}
        except json.JSONDecodeError:
            return {'root_path': ''}
    return {'root_path': ''}


def save_config(config):
    """Salva as configurações no arquivo JSON com acentuação."""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
