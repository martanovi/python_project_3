"""Вспомогательные функции и декораторы."""

from __future__ import annotations

import functools
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Путь к директории с данными
DATA_DIR = Path(__file__).parent.parent.parent / "data"


def get_data_path(filename: str) -> Path:
    """
    Возвращает путь к файлу данных.

    Args:
        filename: Имя файла.

    Returns:
        Путь к файлу.
    """
    return DATA_DIR / filename


def load_json(filename: str) -> Any:
    """
    Загружает данные из JSON-файла.

    Args:
        filename: Имя файла.

    Returns:
        Загруженные данные.
    """
    filepath = get_data_path(filename)
    if not filepath.exists():
        # Создаём директорию и пустой файл, если не существует
        filepath.parent.mkdir(parents=True, exist_ok=True)
        if filename.endswith(".json"):
            default = [] if filename in ("users.json", "portfolios.json") else {}
            save_json(filename, default)
            return default
        return None
    with open(filepath, encoding="utf-8") as f:
        return json.load(f)


def save_json(filename: str, data: Any) -> None:
    """
    Сохраняет данные в JSON-файл.

    Args:
        filename: Имя файла.
        data: Данные для сохранения.
    """
    filepath = get_data_path(filename)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def timing_decorator(func):
    """
    Декоратор для измерения времени выполнения функции.

    Args:
        func: Функция для декорирования.

    Returns:
        Обёрнутая функция.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        elapsed = end_time - start_time
        print(f"[Время выполнения {func.__name__}: {elapsed:.4f} сек]")
        return result

    return wrapper


def confirm_action(prompt: str = "Вы уверены?"):
    """
    Декоратор для подтверждения действия.

    Args:
        prompt: Текст запроса подтверждения.

    Returns:
        Декоратор.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            response = input(f"{prompt} (y/n): ").strip().lower()
            if response in ("y", "yes", "да", "д"):
                return func(*args, **kwargs)
            print("Операция отменена.")
            return None

        return wrapper

    return decorator


def create_rate_cache(cache_duration_seconds: int = 300):
    """
    Замыкание для создания кэша курсов валют.

    Args:
        cache_duration_seconds: Время жизни кэша в секундах.

    Returns:
        Функции для работы с кэшем.
    """
    cache: dict[str, tuple[float, float]] = {}  # {key: (rate, timestamp)}

    def get_cached_rate(from_currency: str, to_currency: str) -> float | None:
        """Получает закешированный курс."""
        key = f"{from_currency}_{to_currency}"
        if key in cache:
            rate, timestamp = cache[key]
            if time.time() - timestamp < cache_duration_seconds:
                return rate
        return None

    def set_cached_rate(from_currency: str, to_currency: str, rate: float) -> None:
        """Устанавливает курс в кэш."""
        key = f"{from_currency}_{to_currency}"
        cache[key] = (rate, time.time())

    def clear_cache() -> None:
        """Очищает кэш."""
        cache.clear()

    return get_cached_rate, set_cached_rate, clear_cache


def format_currency(amount: float, currency_code: str) -> str:
    """
    Форматирует сумму с кодом валюты.

    Args:
        amount: Сумма.
        currency_code: Код валюты.

    Returns:
        Отформатированная строка.
    """
    if currency_code.upper() in ("BTC", "ETH"):
        return f"{amount:.4f} {currency_code}"
    return f"{amount:.2f} {currency_code}"


def validate_currency_code(currency_code: str) -> str:
    """
    Валидирует код валюты.

    Args:
        currency_code: Код валюты.

    Returns:
        Код валюты в верхнем регистре.

    Raises:
        ValueError: Если код пустой.
    """
    if not currency_code or not currency_code.strip():
        raise ValueError("Код валюты не может быть пустым")
    return currency_code.upper().strip()


def validate_amount(amount: Any) -> float:
    """
    Валидирует сумму.

    Args:
        amount: Сумма для валидации.

    Returns:
        Сумма как float.

    Raises:
        ValueError: Если сумма некорректна.
    """
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        raise ValueError("'amount' должен быть числом")

    if amount <= 0:
        raise ValueError("'amount' должен быть положительным числом")

    return amount


def get_rate_from_cache(
    from_currency: str, to_currency: str, rates: dict
) -> tuple[float, str] | None:
    """
    Получает курс из кэша rates.json.

    Args:
        from_currency: Исходная валюта.
        to_currency: Целевая валюта.
        rates: Словарь с курсами.

    Returns:
        Кортеж (курс, время обновления) или None.
    """
    from_currency = from_currency.upper()
    to_currency = to_currency.upper()

    # Одинаковые валюты
    if from_currency == to_currency:
        return (1.0, datetime.now().isoformat())

    # Прямой курс (например, EUR_USD для EUR->USD)
    direct_key = f"{from_currency}_{to_currency}"
    if direct_key in rates and isinstance(rates[direct_key], dict):
        rate_data = rates[direct_key]
        return (rate_data.get("rate", 0), rate_data.get("updated_at", ""))

    # Обратный курс
    reverse_key = f"{to_currency}_{from_currency}"
    if reverse_key in rates and isinstance(rates[reverse_key], dict):
        rate_data = rates[reverse_key]
        rate = rate_data.get("rate", 0)
        if rate > 0:
            return (1.0 / rate, rate_data.get("updated_at", ""))

    # Через USD (если не USD -> X или X -> USD)
    if from_currency != "USD" and to_currency != "USD":
        # from_currency -> USD -> to_currency
        from_to_usd = get_rate_from_cache(from_currency, "USD", rates)
        usd_to_to = get_rate_from_cache("USD", to_currency, rates)
        if from_to_usd and usd_to_to:
            return (from_to_usd[0] * usd_to_to[0], from_to_usd[1])

    return None
