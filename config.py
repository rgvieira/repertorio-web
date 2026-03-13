import json
import os
import logging
from pathlib import Path

# Configuração básica de logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')


class ConfigManager:
    """
    Gerencia as configurações da aplicação armazenadas em um arquivo JSON.
    O arquivo é salvo no diretório de configuração do usuário: ~/.config/repertorio/config.json
    """

    def __init__(self, app_name='repertorio', config_file='config.json'):
        """
        Inicializa o gerenciador de configurações.

        :param app_name: Nome da aplicação (usado para criar subdiretório em ~/.config)
        :param config_file: Nome do arquivo de configuração
        """
        self.app_name = app_name
        self.config_file = config_file
        self.config_dir = os.path.expanduser(f'~/.config/{app_name}')
        self.config_path = os.path.join(self.config_dir, config_file)
        self.config = self._load()

    def _ensure_config_dir(self):
        """Garante que o diretório de configuração existe."""
        Path(self.config_dir).mkdir(parents=True, exist_ok=True)

    def _load(self):
        """
        Carrega as configurações do arquivo JSON.
        Se o arquivo não existir ou estiver corrompido, retorna um dicionário padrão.
        """
        default_config = {'root_path': ''}

        if not os.path.exists(self.config_path):
            logging.info(
                f"Arquivo de configuração não encontrado. Usando configuração padrão.")
            return default_config

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                conteudo = f.read().strip()
                if not conteudo:
                    logging.warning(
                        "Arquivo de configuração vazio. Usando padrão.")
                    return default_config
                config = json.loads(conteudo)
                # Garante que pelo menos a chave root_path exista
                if 'root_path' not in config:
                    config['root_path'] = ''
                return config
        except (json.JSONDecodeError, IOError) as e:
            logging.error(
                f"Erro ao ler arquivo de configuração {self.config_path}: {e}. Usando configuração padrão.")
            return default_config

    def save(self):
        """Salva as configurações atuais no arquivo JSON."""
        self._ensure_config_dir()
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            logging.info("Configurações salvas com sucesso.")
        except IOError as e:
            logging.error(
                f"Erro ao salvar configurações em {self.config_path}: {e}")

    def get(self, key, default=None):
        """
        Retorna o valor de uma chave de configuração.

        :param key: Nome da chave
        :param default: Valor padrão caso a chave não exista
        :return: Valor da configuração
        """
        return self.config.get(key, default)

    def set(self, key, value):
        """
        Define o valor de uma chave de configuração e salva automaticamente.

        :param key: Nome da chave
        :param value: Valor a ser armazenado
        """
        self.config[key] = value
        self.save()

    def update(self, new_config):
        """
        Atualiza múltiplas configurações de uma vez e salva.

        :param new_config: Dicionário com as novas configurações
        """
        self.config.update(new_config)
        self.save()


# Instância global para uso em toda a aplicação (opcional)
config_manager = ConfigManager()


# Funções auxiliares para manter compatibilidade com código existente (se necessário)
def load_config():
    """Carrega as configurações (mantém compatibilidade com código antigo)."""
    return config_manager.config.copy()


def save_config(config):
    """Salva as configurações (mantém compatibilidade com código antigo)."""
    config_manager.config = config
    config_manager.save()
