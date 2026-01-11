from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ParserConfig:
    """Конфигурация для сервиса парсинга курсов валют"""

    # API ключ загружается из переменной окружения
    EXCHANGERATE_API_KEY: str = field(
        default_factory=lambda: os.getenv("EXCHANGERATE_API_KEY", "")
    )

    # Эндпоинты API
    COINGECKO_URL: str = "https://api.coingecko.com/api/v3/simple/price"
    EXCHANGERATE_API_URL: str = "https://v6.exchangerate-api.com/v6"

    # Базовая валюта для всех курсов
    BASE_CURRENCY: str = "USD"

    # Списки отслеживаемых валют
    FIAT_CURRENCIES: tuple = ("EUR", "GBP", "RUB", "JPY", "CHF", "CNY")
    CRYPTO_CURRENCIES: tuple = ("BTC", "ETH", "SOL", "LTC", "XRP", "ADA", "DOGE")

    # Сопоставление тикеров криптовалют с ID для CoinGecko
    CRYPTO_ID_MAP: dict = field(default_factory=lambda: {
        "BTC": "bitcoin",
        "ETH": "ethereum",
        "SOL": "solana",
        "LTC": "litecoin",
        "XRP": "ripple",
        "ADA": "cardano",
        "DOGE": "dogecoin",
    })

    # Пути к файлам данных
    DATA_DIR: Path = field(
        default_factory=lambda: Path(__file__).parent.parent.parent / "data"
    )

    @property
    def rates_file_path(self) -> Path:
        """Путь к файлу кэша курсов для Core Service"""
        return self.DATA_DIR / "rates.json"

    @property
    def history_file_path(self) -> Path:
        """Путь к файлу истории курсов"""
        return self.DATA_DIR / "exchange_rates.json"

    # Сетевые параметры
    REQUEST_TIMEOUT: int = 10
    MAX_RETRIES: int = 3
    RETRY_DELAY: float = 1.0

    # Интервал автообновления (в секундах)
    UPDATE_INTERVAL: int = 300  # 5 минут

    def get_coingecko_url(self) -> str:
        """Формирует URL для запроса к CoinGecko"""
        ids = ",".join(self.CRYPTO_ID_MAP.values())
        return f"{self.COINGECKO_URL}?ids={ids}&vs_currencies={self.BASE_CURRENCY.lower()}"

    def get_exchangerate_url(self) -> str:
        """Формирует URL для запроса к ExchangeRate-API"""
        if not self.EXCHANGERATE_API_KEY:
            raise ValueError(
                "EXCHANGERATE_API_KEY не установлен. "
                "Установите переменную окружения EXCHANGERATE_API_KEY"
            )
        return (f"{self.EXCHANGERATE_API_URL}/{self.EXCHANGERATE_API_KEY}/latest/"
                f"{self.BASE_CURRENCY}")

    def validate(self) -> list[str]:
        """Проверяет корректность конфигурации"""
        errors = []

        if not self.EXCHANGERATE_API_KEY:
            errors.append("EXCHANGERATE_API_KEY не установлен")

        if not self.CRYPTO_CURRENCIES:
            errors.append("Список криптовалют пуст")

        if not self.FIAT_CURRENCIES:
            errors.append("Список фиатных валют пуст")

        return errors


# Глобальный экземпляр конфигурации
_config: ParserConfig | None = None


def get_parser_config() -> ParserConfig:
    """Возвращает экземпляр конфигурации парсера"""
    global _config
    if _config is None:
        _config = ParserConfig()
    return _config
