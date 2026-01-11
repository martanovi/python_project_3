from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from valutatrade_hub.infra.settings import get_settings


class DatabaseManager:
    """
    Singleton для работы с JSON-хранилищем данных.
    """

    _instance: DatabaseManager | None = None
    _initialized: bool = False

    def __new__(cls) -> DatabaseManager:
        """Создаёт единственный экземпляр класса."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Инициализирует менеджер базы данных."""
        if DatabaseManager._initialized:
            return

        self._settings = get_settings()
        self._data_dir = self._settings.data_dir
        self._cache: dict[str, Any] = {}

        # Создаём директорию, если не существует
        self._data_dir.mkdir(parents=True, exist_ok=True)

        DatabaseManager._initialized = True

    def _get_file_path(self, collection: str) -> Path:
        """Возвращает путь к файлу коллекции."""
        if not collection.endswith(".json"):
            collection = f"{collection}.json"
        return self._data_dir / collection

    def load(self, collection: str, use_cache: bool = True) -> Any:
        """
        Загружает данные из коллекции.

        Args:
            collection: Имя коллекции (файла).
            use_cache: Использовать ли кеш.

        Returns:
            Загруженные данные.
        """
        if use_cache and collection in self._cache:
            return self._cache[collection]

        filepath = self._get_file_path(collection)

        if not filepath.exists():
            # Возвращаем пустую структуру в зависимости от коллекции
            default = [] if collection in ("users", "portfolios") else {}
            self.save(collection, default)
            return default

        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)

        if use_cache:
            self._cache[collection] = data

        return data

    def save(self, collection: str, data: Any) -> None:
        """
        Сохраняет данные в коллекцию.

        Args:
            collection: Имя коллекции.
            data: Данные для сохранения.
        """
        filepath = self._get_file_path(collection)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Обновляем кеш
        self._cache[collection] = data

    def clear_cache(self, collection: str | None = None) -> None:
        """
        Очищает кеш.

        Args:
            collection: Имя коллекции (None для очистки всего кеша).
        """
        if collection:
            self._cache.pop(collection, None)
        else:
            self._cache.clear()

    # Методы для работы с пользователями
    def get_users(self) -> list[dict]:
        """Возвращает список пользователей."""
        return self.load("users")

    def save_users(self, users: list[dict]) -> None:
        """Сохраняет список пользователей."""
        self.save("users", users)

    def find_user(self, username: str) -> dict | None:
        """Находит пользователя по имени."""
        users = self.get_users()
        for user in users:
            if user.get("username") == username:
                return user
        return None

    def add_user(self, user_data: dict) -> None:
        """Добавляет нового пользователя."""
        users = self.get_users()
        users.append(user_data)
        self.save_users(users)

    def get_next_user_id(self) -> int:
        """Возвращает следующий ID пользователя."""
        users = self.get_users()
        if not users:
            return 1
        return max(u.get("user_id", 0) for u in users) + 1

    # Методы для работы с портфелями
    def get_portfolios(self) -> list[dict]:
        """Возвращает список портфелей."""
        return self.load("portfolios")

    def save_portfolios(self, portfolios: list[dict]) -> None:
        """Сохраняет список портфелей."""
        self.save("portfolios", portfolios)

    def get_portfolio(self, user_id: int) -> dict | None:
        """Получает портфель пользователя."""
        portfolios = self.get_portfolios()
        for p in portfolios:
            if p.get("user_id") == user_id:
                return p
        return None

    def save_portfolio(self, portfolio_data: dict) -> None:
        """Сохраняет портфель."""
        portfolios = self.get_portfolios()
        user_id = portfolio_data.get("user_id")

        for i, p in enumerate(portfolios):
            if p.get("user_id") == user_id:
                portfolios[i] = portfolio_data
                self.save_portfolios(portfolios)
                return

        portfolios.append(portfolio_data)
        self.save_portfolios(portfolios)

    # Методы для работы с курсами
    def get_rates(self) -> dict:
        """Возвращает курсы валют."""
        return self.load("rates")

    def save_rates(self, rates: dict) -> None:
        """Сохраняет курсы валют."""
        self.save("rates", rates)


# Удобная функция для получения экземпляра
def get_database() -> DatabaseManager:
    """Возвращает singleton экземпляр DatabaseManager."""
    return DatabaseManager()
