from __future__ import annotations

from abc import ABC, abstractmethod

from valutatrade_hub.core.exceptions import CurrencyNotFoundError


class Currency(ABC):
    """Абстрактный базовый класс валюты"""

    def __init__(self, name: str, code: str):
        """
        Инициализация валюты.

        Args:
            name: Человекочитаемое имя валюты.
            code: ISO-код или тикер (2-5 символов, верхний регистр).

        Raises:
            ValueError: Если code или name не соответствуют требованиям.
        """
        # Валидация name
        if not name or not name.strip():
            raise ValueError("Имя валюты не может быть пустым")
        self.name = name.strip()

        # Валидация code
        code = code.strip().upper()
        if not code:
            raise ValueError("Код валюты не может быть пустым")
        if len(code) < 2 or len(code) > 5:
            raise ValueError("Код валюты должен содержать от 2 до 5 символов")
        if " " in code:
            raise ValueError("Код валюты не должен содержать пробелов")
        self.code = code

    @abstractmethod
    def get_display_info(self) -> str:
        """
        Возвращает строковое представление для UI/логов.

        Returns:
            Форматированная строка с информацией о валюте.
        """
        pass


class FiatCurrency(Currency):
    """Фиатная валюта"""

    def __init__(self, name: str, code: str, issuing_country: str):
        """
        Инициализация фиатной валюты.

        Args:
            name: Человекочитаемое имя.
            code: ISO-код.
            issuing_country: Страна или зона эмиссии.
        """
        super().__init__(name, code)
        if not issuing_country or not issuing_country.strip():
            raise ValueError("Страна эмиссии не может быть пустой")
        self.issuing_country = issuing_country.strip()

    def get_display_info(self) -> str:
        """Возвращает информацию о фиатной валюте."""
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"


class CryptoCurrency(Currency):
    """Криптовалюта"""

    def __init__(self, name: str, code: str, algorithm: str, market_cap: float = 0.0):
        """
        Инициализация криптовалюты.

        Args:
            name: Человекочитаемое имя.
            code: Тикер.
            algorithm: Алгоритм консенсуса/хеширования.
            market_cap: Рыночная капитализация.
        """
        super().__init__(name, code)
        if not algorithm or not algorithm.strip():
            raise ValueError("Алгоритм не может быть пустым")
        self.algorithm = algorithm.strip()
        self.market_cap = max(0.0, float(market_cap))

    def get_display_info(self) -> str:
        """Возвращает информацию о криптовалюте."""
        mcap_str = f"{self.market_cap:.2e}" if self.market_cap > 0 else "N/A"
        return f"[CRYPTO] {self.code} — {self.name} (Algo: {self.algorithm}, MCAP: {mcap_str})"


# Реестр валют
_CURRENCY_REGISTRY: dict[str, Currency] = {}


def _init_registry() -> None:
    """Инициализирует реестр валют предустановленными значениями."""
    global _CURRENCY_REGISTRY

    # Фиатные валюты
    fiat_currencies = [
        FiatCurrency("US Dollar", "USD", "United States"),
        FiatCurrency("Euro", "EUR", "Eurozone"),
        FiatCurrency("British Pound", "GBP", "United Kingdom"),
        FiatCurrency("Japanese Yen", "JPY", "Japan"),
        FiatCurrency("Russian Ruble", "RUB", "Russia"),
        FiatCurrency("Chinese Yuan", "CNY", "China"),
        FiatCurrency("Swiss Franc", "CHF", "Switzerland"),
    ]

    # Криптовалюты
    crypto_currencies = [
        CryptoCurrency("Bitcoin", "BTC", "SHA-256", 1.12e12),
        CryptoCurrency("Ethereum", "ETH", "Ethash", 4.5e11),
        CryptoCurrency("Litecoin", "LTC", "Scrypt", 5.2e9),
        CryptoCurrency("Ripple", "XRP", "RPCA", 2.8e10),
        CryptoCurrency("Cardano", "ADA", "Ouroboros", 1.5e10),
        CryptoCurrency("Dogecoin", "DOGE", "Scrypt", 1.1e10),
    ]

    for currency in fiat_currencies + crypto_currencies:
        _CURRENCY_REGISTRY[currency.code] = currency


def get_currency(code: str) -> Currency:
    """
    Возвращает объект валюты по коду.

    Args:
        code: Код валюты.

    Returns:
        Объект Currency.

    Raises:
        CurrencyNotFoundError: Если валюта не найдена.
    """
    if not _CURRENCY_REGISTRY:
        _init_registry()

    code = code.strip().upper()
    if code not in _CURRENCY_REGISTRY:
        raise CurrencyNotFoundError(code)

    return _CURRENCY_REGISTRY[code]


def is_currency_known(code: str) -> bool:
    """
    Проверяет, известна ли валюта.

    Args:
        code: Код валюты.

    Returns:
        True, если валюта известна.
    """
    if not _CURRENCY_REGISTRY:
        _init_registry()

    return code.strip().upper() in _CURRENCY_REGISTRY


def get_all_currencies() -> list[Currency]:
    """Возвращает список всех зарегистрированных валют."""
    if not _CURRENCY_REGISTRY:
        _init_registry()

    return list(_CURRENCY_REGISTRY.values())


def register_currency(currency: Currency) -> None:
    """
    Регистрирует новую валюту.

    Args:
        currency: Объект валюты.
    """
    if not _CURRENCY_REGISTRY:
        _init_registry()

    _CURRENCY_REGISTRY[currency.code] = currency
