from __future__ import annotations

import shlex
from typing import Callable

from prettytable import PrettyTable

from valutatrade_hub.core.currencies import get_all_currencies
from valutatrade_hub.core.exceptions import (
    ApiRequestError,
    CurrencyNotFoundError,
    InsufficientFundsError,
)
from valutatrade_hub.core.usecases import (
    PortfolioService,
    RatesService,
    TradingService,
    UserService,
)
from valutatrade_hub.parser_service.config import get_parser_config
from valutatrade_hub.parser_service.storage import RatesStorage
from valutatrade_hub.parser_service.updater import RatesUpdater


class CLI:
    """Класс командного интерфейса"""

    def __init__(self):
        """Инициализация CLI"""
        self.user_service = UserService()
        self.portfolio_service = PortfolioService()
        self.rates_service = RatesService()
        self.trading_service = TradingService(
            self.user_service,
            self.portfolio_service,
            self.rates_service,
        )
        self.running = True

        # Parser Service
        self.parser_config = get_parser_config()
        self.rates_storage = RatesStorage(self.parser_config)
        self.rates_updater = RatesUpdater(self.parser_config, self.rates_storage)

        # команды
        self.commands: dict[str, Callable] = {
            "register": self.cmd_register,
            "login": self.cmd_login,
            "logout": self.cmd_logout,
            "show-portfolio": self.cmd_show_portfolio,
            "buy": self.cmd_buy,
            "sell": self.cmd_sell,
            "get-rate": self.cmd_get_rate,
            "update-rates": self.cmd_update_rates,
            "show-rates": self.cmd_show_rates,
            "currencies": self.cmd_currencies,
            "help": self.cmd_help,
            "exit": self.cmd_exit,
            "quit": self.cmd_exit,
        }

    def parse_args(self, args: list[str]) -> dict[str, str]:
        """
        Парсит аргументы командной строки.

        Args:
            args: Список аргументов.

        Returns:
            Словарь с аргументами.
        """
        result = {}
        i = 0
        while i < len(args):
            arg = args[i]
            if arg.startswith("--"):
                key = arg[2:]
                if i + 1 < len(args) and not args[i + 1].startswith("--"):
                    result[key] = args[i + 1]
                    i += 2
                else:
                    result[key] = ""
                    i += 1
            else:
                i += 1
        return result

    def _handle_currency_not_found(self, error: CurrencyNotFoundError) -> None:
        """Обрабатывает ошибку неизвестной валюты."""
        print(f"Ошибка: {error}")
        print("\nСписок поддерживаемых валют:")
        currencies = get_all_currencies()
        for curr in currencies[:10]:
            print(f"  - {curr.code}: {curr.name}")
        if len(currencies) > 10:
            print(f"  ... и ещё {len(currencies) - 10} валют")
        print("\nИспользуйте команду 'currencies' для полного списка.")

    def _handle_api_error(self, error: ApiRequestError) -> None:
        """Обрабатывает ошибку API."""
        print(f"Ошибка: {error}")
        print("\nПопробуйте повторить запрос позже или проверьте подключение к сети.")

    def _handle_insufficient_funds(self, error: InsufficientFundsError) -> None:
        """Обрабатывает ошибку недостаточных средств."""
        print(f"Ошибка: {error}")

    def cmd_register(self, args: list[str]) -> None:
        """Команда регистрации."""
        parsed = self.parse_args(args)

        username = parsed.get("username", "")
        password = parsed.get("password", "")

        if not username:
            print("Ошибка: укажите --username")
            return
        if not password:
            print("Ошибка: укажите --password")
            return

        _, message = self.user_service.register(username, password)
        print(message)

    def cmd_login(self, args: list[str]) -> None:
        """Команда входа."""
        parsed = self.parse_args(args)

        username = parsed.get("username", "")
        password = parsed.get("password", "")

        if not username:
            print("Ошибка: укажите --username")
            return
        if not password:
            print("Ошибка: укажите --password")
            return

        _, message = self.user_service.login(username, password)
        print(message)

    def cmd_logout(self, _args: list[str]) -> None:
        """Команда выхода из аккаунта."""
        _, message = self.user_service.logout()
        print(message)

    def cmd_show_portfolio(self, args: list[str]) -> None:
        """Команда показа портфеля."""
        parsed = self.parse_args(args)
        base = parsed.get("base", "USD")

        try:
            _, message = self.trading_service.show_portfolio(base)
            print(message)
        except CurrencyNotFoundError as e:
            self._handle_currency_not_found(e)

    def cmd_buy(self, args: list[str]) -> None:
        """Команда покупки валюты."""
        parsed = self.parse_args(args)

        currency = parsed.get("currency", "")
        amount_str = parsed.get("amount", "")

        if not currency:
            print("Ошибка: укажите --currency")
            return
        if not amount_str:
            print("Ошибка: укажите --amount")
            return

        try:
            amount = float(amount_str)
        except ValueError:
            print("Ошибка: 'amount' должен быть числом")
            return

        try:
            _, message = self.trading_service.buy(currency, amount)
            print(message)
        except CurrencyNotFoundError as e:
            self._handle_currency_not_found(e)
        except ApiRequestError as e:
            self._handle_api_error(e)

    def cmd_sell(self, args: list[str]) -> None:
        """Команда продажи валюты."""
        parsed = self.parse_args(args)

        currency = parsed.get("currency", "")
        amount_str = parsed.get("amount", "")

        if not currency:
            print("Ошибка: укажите --currency")
            return
        if not amount_str:
            print("Ошибка: укажите --amount")
            return

        try:
            amount = float(amount_str)
        except ValueError:
            print("Ошибка: 'amount' должен быть числом")
            return

        try:
            _, message = self.trading_service.sell(currency, amount)
            print(message)
        except InsufficientFundsError as e:
            self._handle_insufficient_funds(e)
        except CurrencyNotFoundError as e:
            self._handle_currency_not_found(e)
        except ApiRequestError as e:
            self._handle_api_error(e)

    def cmd_get_rate(self, args: list[str]) -> None:
        """Команда получения курса."""
        parsed = self.parse_args(args)

        from_curr = parsed.get("from", "")
        to_curr = parsed.get("to", "")

        if not from_curr:
            print("Ошибка: укажите --from")
            return
        if not to_curr:
            print("Ошибка: укажите --to")
            return

        try:
            _, message = self.trading_service.get_rate(from_curr, to_curr)
            print(message)
        except CurrencyNotFoundError as e:
            self._handle_currency_not_found(e)
        except ApiRequestError as e:
            self._handle_api_error(e)

    def cmd_update_rates(self, args: list[str]) -> None:
        """Команда обновления курсов валют."""
        parsed = self.parse_args(args)
        source = parsed.get("source", None)

        # Валидация источника
        if source and source.lower() not in ("coingecko", "exchangerate"):
            print("Ошибка: --source должен быть 'coingecko' или 'exchangerate'")
            return

        print("INFO: Starting rates update...")

        try:
            result = self.rates_updater.run_update(source=source)

            if result.coingecko_rates > 0:
                print(f"INFO: Fetching from CoinGecko... OK ({result.coingecko_rates} rates)")
            if result.exchangerate_rates > 0:
                print("INFO: Fetching from ExchangeRate-API... OK "
                f"({result.exchangerate_rates} rates)")

            for error in result.errors:
                print(f"ERROR: {error}")

            if result.success:
                print(
                    f"Update successful. Total rates updated: {result.total_rates}. "
                    f"Last refresh: {result.last_refresh}"
                )
            else:
                print("Update completed with errors. Check logs/actions.log for details.")

        except ApiRequestError as e:
            self._handle_api_error(e)

    def cmd_show_rates(self, args: list[str]) -> None:
        """Показывает актуальные курсы из кэша."""
        parsed = self.parse_args(args)

        currency_filter = parsed.get("currency", "").upper()
        top_n = parsed.get("top", "")
        base = parsed.get("base", "USD").upper()

        # Загружаем кэш
        cache = self.rates_storage.load_rates_cache()
        pairs = cache.get("pairs", {})
        last_refresh = cache.get("last_refresh", "N/A")

        if not pairs:
            print("Локальный кеш курсов пуст. Выполните 'update-rates', чтобы загрузить данные.")
            return

        # Фильтрация
        filtered_pairs = {}
        for pair_key, rate_data in pairs.items():
            from_curr, to_curr = pair_key.split("_") if "_" in pair_key else (pair_key, "")

            # Фильтр по валюте
            if currency_filter and currency_filter not in (from_curr, to_curr):
                continue

            # Фильтр по базе
            if base and to_curr != base:
                continue

            filtered_pairs[pair_key] = rate_data

        if not filtered_pairs:
            if currency_filter:
                print(f"Курс для '{currency_filter}' не найден в кеше.")
            else:
                print("Нет курсов, соответствующих фильтрам.")
            return

        # Сортировка по курсу (для --top)
        sorted_pairs = sorted(
            filtered_pairs.items(),
            key=lambda x: x[1].get("rate", 0),
            reverse=True
        )

        # Ограничение количества
        if top_n:
            try:
                limit = int(top_n)
                sorted_pairs = sorted_pairs[:limit]
            except ValueError:
                print("Ошибка: --top должен быть числом")
                return

        # Вывод
        print(f"Rates from cache (updated at {last_refresh}):")

        table = PrettyTable()
        table.field_names = ["Пара", "Курс", "Источник", "Обновлено"]
        table.align = "l"

        for pair_key, rate_data in sorted_pairs:
            rate = rate_data.get("rate", 0)
            source = rate_data.get("source", "unknown")
            updated = rate_data.get("updated_at", "N/A")

            # Форматируем время
            if updated and "T" in updated:
                updated = updated.split("T")[0] + " " + updated.split("T")[1][:8]

            table.add_row([pair_key, f"{rate:.8f}", source, updated])

        print(table)

    def cmd_currencies(self, _args: list[str]) -> None:
        """Показывает список поддерживаемых валют."""
        currencies = get_all_currencies()

        table = PrettyTable()
        table.field_names = ["Код", "Название", "Тип", "Информация"]
        table.align = "l"

        for curr in currencies:
            info = curr.get_display_info()
            curr_type = "FIAT" if "[FIAT]" in info else "CRYPTO"
            table.add_row([curr.code, curr.name, curr_type, info])

        print("\n╔══════════════════════════════════════════════════════════════╗")
        print("║              Поддерживаемые валюты                           ║")
        print("╚══════════════════════════════════════════════════════════════╝\n")
        print(table)
        print()

    def cmd_help(self, _args: list[str]) -> None:
        """Выводит справку по командам."""
        table = PrettyTable()
        table.field_names = ["Команда", "Описание", "Аргументы"]
        table.align = "l"

        commands_info = [
            (
                "register",
                "Регистрация нового пользователя",
                "--username <имя> --password <пароль>",
            ),
            (
                "login",
                "Вход в систему",
                "--username <имя> --password <пароль>",
            ),
            ("logout", "Выход из аккаунта", ""),
            (
                "show-portfolio",
                "Показать портфель пользователя",
                "[--base <валюта>]",
            ),
            (
                "buy",
                "Купить валюту",
                "--currency <код> --amount <количество>",
            ),
            (
                "sell",
                "Продать валюту",
                "--currency <код> --amount <количество>",
            ),
            (
                "get-rate",
                "Получить курс обмена",
                "--from <валюта> --to <валюта>",
            ),
            (
                "update-rates",
                "Обновить курсы из API",
                "[--source <coingecko|exchangerate>]",
            ),
            (
                "show-rates",
                "Показать курсы из кэша",
                "[--currency <код>] [--top <N>] [--base <валюта>]",
            ),
            ("currencies", "Показать список валют", ""),
            ("help", "Показать справку", ""),
            ("exit", "Выйти из приложения", ""),
        ]

        for cmd, desc, args_desc in commands_info:
            table.add_row([cmd, desc, args_desc])

        print("\n╔══════════════════════════════════════════════════════════════╗")
        print("║           ValutaTrade Hub - Справка по командам              ║")
        print("╚══════════════════════════════════════════════════════════════╝\n")
        print(table)
        print("\nПримеры:")
        print("  > register --username alice --password 1234")
        print("  > login --username alice --password 1234")
        print("  > buy --currency BTC --amount 0.05")
        print("  > sell --currency BTC --amount 0.01")
        print("  > show-portfolio --base USD")
        print("  > get-rate --from EUR --to USD")
        print("  > update-rates")
        print("  > show-rates --top 5")
        print()

    def cmd_exit(self, _args: list[str]) -> None:
        """Выход из приложения."""
        print("До свидания!")
        self.running = False

    def get_prompt(self) -> str:
        """Возвращает приглашение командной строки."""
        if self.user_service.current_user:
            return f"{self.user_service.current_user.username}> "
        return "> "

    def execute_command(self, line: str) -> None:
        """
        Выполняет команду.

        Args:
            line: Строка команды.
        """
        line = line.strip()
        if not line:
            return

        try:
            # Используем shlex для безопасного парсинга (Unix-подобная оболочка)
            parts = shlex.split(line)
        except ValueError as e:
            print(f"Ошибка парсинга команды: {e}")
            return

        if not parts:
            return

        command = parts[0].lower()
        args = parts[1:]

        if command in self.commands:
            self.commands[command](args)
        else:
            print(f"Неизвестная команда: '{command}'. Введите 'help' для справки.")

    def run(self) -> None:
        """Запускает интерактивный режим CLI."""
        print("╔══════════════════════════════════════════════════════════════╗")
        print("║                    ValutaTrade Hub v0.1                      ║")
        print("║       Платформа для симуляции торговли валютами              ║")
        print("╠══════════════════════════════════════════════════════════════╣")
        print("║  Введите 'help' для получения списка команд                  ║")
        print("║  Введите 'exit' для выхода                                   ║")
        print("╚══════════════════════════════════════════════════════════════╝")
        print()

        while self.running:
            try:
                line = input(self.get_prompt())
                self.execute_command(line)
            except KeyboardInterrupt:
                print("\nИспользуйте 'exit' для выхода.")
            except EOFError:
                print()
                self.cmd_exit([])
