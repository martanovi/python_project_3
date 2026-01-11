"""API клиенты для получения курсов валют"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

import requests

from valutatrade_hub.core.exceptions import ApiRequestError
from valutatrade_hub.logging_config import get_logger
from valutatrade_hub.parser_service.config import ParserConfig, get_parser_config


class BaseApiClient(ABC):
    """Абстрактный базовый класс для API клиентов"""

    def __init__(self, config: ParserConfig | None = None):
        self.config = config or get_parser_config()
        self.logger = get_logger("valutatrade.parser")

    @abstractmethod
    def fetch_rates(self) -> dict[str, dict]:
        """
        Получает курсы валют из API.

        Returns:
            Словарь с курсами в формате:
            {
                "BTC_USD": {
                    "rate": 59337.21,
                    "timestamp": "2025-10-10T12:00:00Z",
                    "source": "CoinGecko"
                },
                ...
            }
        """
        pass

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Название источника данных"""
        pass

    def _make_request(self, url: str) -> dict[str, Any]:
        """
        Выполняет HTTP-запрос с обработкой ошибок.

        Args:
            url: URL для запроса.

        Returns:
            JSON-ответ как словарь.

        Raises:
            ApiRequestError: При ошибке запроса.
        """
        start_time = time.time()

        try:
            response = requests.get(url, timeout=self.config.REQUEST_TIMEOUT)
            request_ms = int((time.time() - start_time) * 1000)

            if response.status_code == 429:
                raise ApiRequestError("Превышен лимит запросов. Попробуйте позже.")

            if response.status_code != 200:
                raise ApiRequestError(
                    f"HTTP ошибка {response.status_code}: {response.text[:100]}"
                )

            data = response.json()
            self.logger.debug(
                f"{self.source_name}: запрос выполнен за {request_ms}ms"
            )
            return data

        except requests.exceptions.Timeout:
            raise ApiRequestError(f"Таймаут при запросе к {self.source_name}")
        except requests.exceptions.ConnectionError:
            raise ApiRequestError(f"Ошибка соединения с {self.source_name}")
        except requests.exceptions.RequestException as e:
            raise ApiRequestError(f"Ошибка запроса к {self.source_name}: {e}")
        except ValueError as e:
            raise ApiRequestError(f"Ошибка парсинга ответа от {self.source_name}: {e}")


class CoinGeckoClient(BaseApiClient):
    """Клиент для получения курсов криптовалют с CoinGecko"""

    @property
    def source_name(self) -> str:
        return "CoinGecko"

    def fetch_rates(self) -> dict[str, dict]:
        """Получает курсы криптовалют"""
        url = self.config.get_coingecko_url()
        self.logger.info(f"Запрос курсов криптовалют с {self.source_name}...")

        try:
            data = self._make_request(url)
        except ApiRequestError:
            raise

        timestamp = datetime.now(timezone.utc).isoformat()
        base = self.config.BASE_CURRENCY

        # Инвертируем CRYPTO_ID_MAP для поиска тикера по ID
        id_to_ticker = {v: k for k, v in self.config.CRYPTO_ID_MAP.items()}

        rates = {}
        for coin_id, price_data in data.items():
            ticker = id_to_ticker.get(coin_id)
            if not ticker:
                continue

            price = price_data.get(base.lower())
            if price is None:
                continue

            pair_key = f"{ticker}_{base}"
            rates[pair_key] = {
                "rate": float(price),
                "timestamp": timestamp,
                "source": self.source_name,
                "meta": {
                    "raw_id": coin_id,
                },
            }

        self.logger.info(f"{self.source_name}: получено {len(rates)} курсов")
        return rates


class ExchangeRateApiClient(BaseApiClient):
    """Клиент для получения курсов фиатных валют с ExchangeRate-API"""

    @property
    def source_name(self) -> str:
        return "ExchangeRate-API"

    def fetch_rates(self) -> dict[str, dict]:
        """Получает курсы фиатных валют"""
        try:
            url = self.config.get_exchangerate_url()
        except ValueError as e:
            raise ApiRequestError(str(e))

        self.logger.info(f"Запрос курсов фиатных валют с {self.source_name}...")

        try:
            data = self._make_request(url)
        except ApiRequestError:
            raise

        # Проверяем статус ответа
        if data.get("result") != "success":
            error_type = data.get("error-type", "unknown")
            raise ApiRequestError(f"Ошибка API: {error_type}")

        # Извлекаем время обновления
        time_str = data.get("time_last_update_utc", "")
        try:
            # Парсим формат "Fri, 10 Oct 2025 12:00:00 +0000"
            timestamp = datetime.strptime(
                time_str, "%a, %d %b %Y %H:%M:%S %z"
            ).isoformat()
        except ValueError:
            timestamp = datetime.now(timezone.utc).isoformat()

        base = data.get("base_code", self.config.BASE_CURRENCY)
        api_rates = data.get("conversion_rates", data.get("rates", {}))

        rates = {}
        for currency in self.config.FIAT_CURRENCIES:
            rate = api_rates.get(currency)
            if rate is None:
                continue

            # Сохраняем курс CURRENCY_USD (сколько USD за 1 единицу валюты)
            # API возвращает: сколько CURRENCY за 1 USD, нужно инвертировать
            pair_key = f"{currency}_{base}"
            rates[pair_key] = {
                "rate": 1.0 / float(rate) if rate != 0 else 0,
                "timestamp": timestamp,
                "source": self.source_name,
            }

        self.logger.info(f"{self.source_name}: получено {len(rates)} курсов")
        return rates
