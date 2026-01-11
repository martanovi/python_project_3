"""Основной модуль обновления курсов валют"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from valutatrade_hub.core.exceptions import ApiRequestError
from valutatrade_hub.logging_config import get_logger
from valutatrade_hub.parser_service.api_clients import (
    BaseApiClient,
    CoinGeckoClient,
    ExchangeRateApiClient,
)
from valutatrade_hub.parser_service.config import ParserConfig, get_parser_config
from valutatrade_hub.parser_service.storage import RatesStorage


@dataclass
class UpdateResult:
    """Результат обновления курсов"""

    success: bool
    total_rates: int
    coingecko_rates: int
    exchangerate_rates: int
    errors: list[str]
    last_refresh: str


class RatesUpdater:
    """Координатор обновления курсов валют"""

    def __init__(
        self,
        config: ParserConfig | None = None,
        storage: RatesStorage | None = None,
        coingecko_client: BaseApiClient | None = None,
        exchangerate_client: BaseApiClient | None = None,
    ):
        self.config = config or get_parser_config()
        self.storage = storage or RatesStorage(self.config)
        self.logger = get_logger("valutatrade.parser.updater")

        # Инициализация клиентов
        self.coingecko_client = coingecko_client or CoinGeckoClient(self.config)
        self.exchangerate_client = exchangerate_client or ExchangeRateApiClient(self.config)

    def run_update(
        self,
        source: str | None = None,
        save_history: bool = True,
    ) -> UpdateResult:
        """
        Запускает обновление курсов.

        Args:
            source: Источник для обновления ("coingecko", "exchangerate" или None для всех).
            save_history: Сохранять ли историю в exchange_rates.json.

        Returns:
            Результат обновления.
        """
        self.logger.info("Начало обновления курсов...")

        all_rates: dict[str, dict] = {}
        errors: list[str] = []
        coingecko_count = 0
        exchangerate_count = 0

        # Получаем курсы криптовалют
        if source is None or source.lower() == "coingecko":
            try:
                crypto_rates = self.coingecko_client.fetch_rates()
                all_rates.update(crypto_rates)
                coingecko_count = len(crypto_rates)
                self.logger.info(f"CoinGecko: OK ({coingecko_count} курсов)")
            except ApiRequestError as e:
                error_msg = f"CoinGecko: {e}"
                errors.append(error_msg)
                self.logger.error(error_msg)

        # Получаем курсы фиатных валют
        if source is None or source.lower() == "exchangerate":
            try:
                fiat_rates = self.exchangerate_client.fetch_rates()
                all_rates.update(fiat_rates)
                exchangerate_count = len(fiat_rates)
                self.logger.info(f"ExchangeRate-API: OK ({exchangerate_count} курсов)")
            except ApiRequestError as e:
                error_msg = f"ExchangeRate-API: {e}"
                errors.append(error_msg)
                self.logger.error(error_msg)

        last_refresh = datetime.now(timezone.utc).isoformat()

        # Сохраняем результаты
        if all_rates:
            # Обновляем кэш для Core Service
            self.storage.save_rates_cache(all_rates)

            # Добавляем в историю
            if save_history:
                self.storage.append_to_history(all_rates)

            self.logger.info(
                f"Обновление завершено: {len(all_rates)} курсов. "
                f"Last refresh: {last_refresh}"
            )
        else:
            self.logger.warning("Не удалось получить ни одного курса")

        return UpdateResult(
            success=len(errors) == 0,
            total_rates=len(all_rates),
            coingecko_rates=coingecko_count,
            exchangerate_rates=exchangerate_count,
            errors=errors,
            last_refresh=last_refresh,
        )

    def update_single_source(self, source: str) -> UpdateResult:
        """
        Обновляет курсы только из указанного источника.

        Args:
            source: "coingecko" или "exchangerate".

        Returns:
            Результат обновления.
        """
        return self.run_update(source=source)

    def get_cached_rates(self) -> dict:
        """Возвращает текущий кэш курсов"""
        return self.storage.load_rates_cache()

    def get_rate(self, from_currency: str, to_currency: str) -> dict | None:
        """
        Получает курс из кэша.

        Args:
            from_currency: Исходная валюта.
            to_currency: Целевая валюта.

        Returns:
            Данные о курсе или None.
        """
        pair_key = f"{from_currency.upper()}_{to_currency.upper()}"
        return self.storage.get_cached_rate(pair_key)
