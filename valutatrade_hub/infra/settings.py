"""Singleton SettingsLoader для конфигурации приложения"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class SettingsLoader:
    """
    Singleton для загрузки и кеширования конфигурации проекта.
    """

    _instance: SettingsLoader | None = None
    _initialized: bool = False

    # Ключи конфигурации по умолчанию
    DEFAULT_CONFIG = {
        # Пути к данным
        "DATA_DIR": "data",
        "USERS_FILE": "users.json",
        "PORTFOLIOS_FILE": "portfolios.json",
        "RATES_FILE": "rates.json",
        # Курсы валют
        "RATES_TTL_SECONDS": 300,  # 5 минут
        "DEFAULT_BASE_CURRENCY": "USD",
        # Логирование
        "LOG_DIR": "logs",
        "LOG_FILE": "actions.log",
        "LOG_LEVEL": "INFO",
        "LOG_MAX_BYTES": 5242880,  # 5 MB
        "LOG_BACKUP_COUNT": 3,
        # Приложение
        "APP_NAME": "ValutaTrade Hub",
        "APP_VERSION": "0.1.0",
    }

    def __new__(cls) -> SettingsLoader:
        """Создаёт единственный экземпляр класса."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Инициализирует настройки (только при первом создании)."""
        if SettingsLoader._initialized:
            return

        self._config: dict[str, Any] = self.DEFAULT_CONFIG.copy()
        self._config_file: Path | None = None

        # Определяем корневую директорию проекта
        self._project_root = Path(__file__).parent.parent.parent

        # Пытаемся загрузить конфигурацию из файла
        self._load_config()

        SettingsLoader._initialized = True

    def _load_config(self) -> None:
        """Загружает конфигурацию из config.json или pyproject.toml."""
        # Пробуем config.json
        config_json = self._project_root / "config.json"
        if config_json.exists():
            self._config_file = config_json
            with open(config_json, encoding="utf-8") as f:
                user_config = json.load(f)
                self._config.update(user_config)
            return

        # Пробуем pyproject.toml (секция [tool.valutatrade])
        pyproject = self._project_root / "pyproject.toml"
        if pyproject.exists():
            try:
                import tomllib
            except ImportError:
                # Python < 3.11
                try:
                    import tomli as tomllib
                except ImportError:
                    return

            with open(pyproject, "rb") as f:
                data = tomllib.load(f)
                if "tool" in data and "valutatrade" in data["tool"]:
                    self._config.update(data["tool"]["valutatrade"])
                    self._config_file = pyproject

    def get(self, key: str, default: Any = None) -> Any:
        """
        Получает значение конфигурации по ключу.

        Args:
            key: Ключ конфигурации.
            default: Значение по умолчанию.

        Returns:
            Значение конфигурации.
        """
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """
        Устанавливает значение конфигурации.

        Args:
            key: Ключ конфигурации.
            value: Значение.
        """
        self._config[key] = value

    def reload(self) -> None:
        """Перезагружает конфигурацию из файла."""
        self._config = self.DEFAULT_CONFIG.copy()
        self._load_config()

    @property
    def data_dir(self) -> Path:
        """Возвращает путь к директории данных."""
        return self._project_root / self.get("DATA_DIR", "data")

    @property
    def logs_dir(self) -> Path:
        """Возвращает путь к директории логов."""
        return self._project_root / self.get("LOG_DIR", "logs")

    @property
    def rates_ttl(self) -> int:
        """Возвращает TTL курсов в секундах."""
        return self.get("RATES_TTL_SECONDS", 300)

    @property
    def default_base_currency(self) -> str:
        """Возвращает валюту по умолчанию."""
        return self.get("DEFAULT_BASE_CURRENCY", "USD")

    def get_all(self) -> dict[str, Any]:
        """Возвращает все настройки."""
        return self._config.copy()


# Удобная функция для получения экземпляра
def get_settings() -> SettingsLoader:
    """Возвращает singleton экземпляр SettingsLoader."""
    return SettingsLoader()
