"""Операции чтения/записи файлов курсов валют"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from valutatrade_hub.logging_config import get_logger
from valutatrade_hub.parser_service.config import ParserConfig, get_parser_config


class RatesStorage:
    """Хранилище курсов валют"""

    def __init__(self, config: ParserConfig | None = None):
        self.config = config or get_parser_config()
        self.logger = get_logger("valutatrade.parser.storage")

    def _atomic_write(self, filepath: Path, data: Any) -> None:
        """
        Атомарная запись в файл (через временный файл + rename).

        Args:
            filepath: Путь к файлу.
            data: Данные для записи.
        """
        filepath.parent.mkdir(parents=True, exist_ok=True)

        # Создаём временный файл в той же директории
        fd, temp_path = tempfile.mkstemp(
            dir=filepath.parent,
            prefix=f".{filepath.stem}_",
            suffix=".tmp"
        )

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            # Атомарное переименование
            os.replace(temp_path, filepath)
            self.logger.debug(f"Файл {filepath.name} успешно записан")

        except Exception as e:
            # Удаляем временный файл при ошибке
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise e

    def _read_json(self, filepath: Path, default: Any = None) -> Any:
        """
        Читает JSON-файл.

        Args:
            filepath: Путь к файлу.
            default: Значение по умолчанию, если файл не существует.

        Returns:
            Прочитанные данные.
        """
        if not filepath.exists():
            return default

        with open(filepath, encoding="utf-8") as f:
            return json.load(f)

    # === Работа с rates.json (кэш для Core Service) ===

    def load_rates_cache(self) -> dict:
        """Загружает кэш курсов"""
        return self._read_json(self.config.rates_file_path, default={})

    def save_rates_cache(self, rates: dict[str, dict]) -> None:
        """
        Сохраняет курсы в кэш для Core Service.

        Args:
            rates: Словарь курсов в формате {"BTC_USD": {"rate": ..., ...}, ...}
        """
        # Формируем структуру для Core Service
        pairs = {}
        for pair_key, rate_data in rates.items():
            pairs[pair_key] = {
                "rate": rate_data.get("rate", 0),
                "updated_at": rate_data.get("timestamp", ""),
                "source": rate_data.get("source", "unknown"),
            }

        cache_data = {
            "pairs": pairs,
            "last_refresh": datetime.now(timezone.utc).isoformat(),
        }

        self._atomic_write(self.config.rates_file_path, cache_data)
        self.logger.info(
            f"Кэш курсов обновлён: {len(pairs)} пар в {self.config.rates_file_path.name}"
        )

    def get_cached_rate(self, pair_key: str) -> dict | None:
        """
        Получает курс из кэша.

        Args:
            pair_key: Ключ пары (например, "BTC_USD").

        Returns:
            Данные о курсе или None.
        """
        cache = self.load_rates_cache()
        pairs = cache.get("pairs", {})
        return pairs.get(pair_key)

    # === Работа с exchange_rates.json (история) ===

    def load_history(self) -> list[dict]:
        """Загружает историю курсов"""
        return self._read_json(self.config.history_file_path, default=[])

    def save_history(self, history: list[dict]) -> None:
        """Сохраняет историю курсов"""
        self._atomic_write(self.config.history_file_path, history)

    def append_to_history(self, rates: dict[str, dict]) -> int:
        """
        Добавляет новые записи в историю.

        Args:
            rates: Словарь курсов.

        Returns:
            Количество добавленных записей.
        """
        history = self.load_history()
        existing_ids = {record.get("id") for record in history}

        added = 0
        for pair_key, rate_data in rates.items():
            # Формируем уникальный ID
            timestamp = rate_data.get("timestamp", datetime.now(timezone.utc).isoformat())
            # Убираем микросекунды для более чистого ID
            timestamp_short = timestamp.split(".")[0].replace(":", "-")
            record_id = f"{pair_key}_{timestamp_short}"

            if record_id in existing_ids:
                continue

            # Парсим пару
            parts = pair_key.split("_")
            from_currency = parts[0] if len(parts) > 0 else ""
            to_currency = parts[1] if len(parts) > 1 else ""

            record = {
                "id": record_id,
                "from_currency": from_currency,
                "to_currency": to_currency,
                "rate": rate_data.get("rate", 0),
                "timestamp": timestamp,
                "source": rate_data.get("source", "unknown"),
                "meta": rate_data.get("meta", {}),
            }

            history.append(record)
            added += 1

        if added > 0:
            self.save_history(history)
            self.logger.info(f"Добавлено {added} записей в историю")

        return added

    def get_latest_rates_from_history(self) -> dict[str, dict]:
        """
        Получает последние курсы из истории.

        Returns:
            Словарь с последними курсами для каждой пары.
        """
        history = self.load_history()
        latest = {}

        for record in history:
            pair_key = f"{record.get('from_currency')}_{record.get('to_currency')}"
            timestamp = record.get("timestamp", "")

            if pair_key not in latest:
                latest[pair_key] = record
            elif timestamp > latest[pair_key].get("timestamp", ""):
                latest[pair_key] = record

        return latest

    def get_rate_history(self, pair_key: str, limit: int = 10) -> list[dict]:
        """
        Получает историю курса для конкретной пары.

        Args:
            pair_key: Ключ пары.
            limit: Максимальное количество записей.

        Returns:
            Список записей истории.
        """
        history = self.load_history()
        pair_history = [
            r for r in history
            if f"{r.get('from_currency')}_{r.get('to_currency')}" == pair_key
        ]

        # Сортируем по времени (новые первыми)
        pair_history.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        return pair_history[:limit]
