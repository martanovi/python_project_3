from __future__ import annotations

import shlex
from typing import Callable

from prettytable import PrettyTable

from valutatrade_hub.core.usecases import (
    PortfolioService,
    RatesService,
    TradingService,
    UserService,
)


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

        # команды
        self.commands: dict[str, Callable] = {
            "register": self.cmd_register,
            "login": self.cmd_login,
            "logout": self.cmd_logout,
            "show-portfolio": self.cmd_show_portfolio,
            "buy": self.cmd_buy,
            "sell": self.cmd_sell,
            "get-rate": self.cmd_get_rate,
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

        success, message = self.user_service.register(username, password)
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

        success, message = self.user_service.login(username, password)
        print(message)

    def cmd_logout(self, args: list[str]) -> None:
        """Команда выхода из аккаунта."""
        success, message = self.user_service.logout()
        print(message)

    def cmd_show_portfolio(self, args: list[str]) -> None:
        """Команда показа портфеля."""
        parsed = self.parse_args(args)
        base = parsed.get("base", "USD")

        success, message = self.trading_service.show_portfolio(base)
        print(message)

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

        success, message = self.trading_service.buy(currency, amount)
        print(message)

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

        success, message = self.trading_service.sell(currency, amount)
        print(message)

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

        success, message = self.trading_service.get_rate(from_curr, to_curr)
        print(message)

    def cmd_help(self, args: list[str]) -> None:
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
        print()

    def cmd_exit(self, args: list[str]) -> None:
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
