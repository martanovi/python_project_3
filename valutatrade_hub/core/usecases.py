"""Бизнес-логика приложения"""

from __future__ import annotations

from datetime import datetime

from valutatrade_hub.core.models import Portfolio, User
from valutatrade_hub.core.utils import (
    get_rate_from_cache,
    load_json,
    save_json,
    validate_amount,
    validate_currency_code,
)


class UserService:
    """Сервис для работы с пользователями."""

    USERS_FILE = "users.json"

    def __init__(self):
        self._current_user: User | None = None

    @property
    def current_user(self) -> User | None:
        """Возвращает текущего залогиненного пользователя."""
        return self._current_user

    def is_logged_in(self) -> bool:
        """Проверяет, залогинен ли пользователь."""
        return self._current_user is not None

    def _load_users(self) -> list[dict]:
        """Загружает список пользователей."""
        return load_json(self.USERS_FILE) or []

    def _save_users(self, users: list[dict]) -> None:
        """Сохраняет список пользователей."""
        save_json(self.USERS_FILE, users)

    def _get_next_user_id(self, users: list[dict]) -> int:
        """Возвращает следующий ID пользователя."""
        if not users:
            return 1
        return max(u["user_id"] for u in users) + 1

    def find_user_by_username(self, username: str) -> User | None:
        """
        Находит пользователя по имени.

        Args:
            username: Имя пользователя.

        Returns:
            Объект User или None.
        """
        users = self._load_users()
        for user_data in users:
            if user_data["username"] == username:
                return User.from_dict(user_data)
        return None

    def register(self, username: str, password: str) -> tuple[bool, str]:
        """
        Регистрирует нового пользователя.

        Args:
            username: Имя пользователя.
            password: Пароль.

        Returns:
            успех, сообщение.
        """
        # Валидация
        if not username or not username.strip():
            return False, "Имя пользователя не может быть пустым"

        if len(password) < 4:
            return False, "Пароль должен быть не короче 4 символов"

        username = username.strip()

        # Проверка уникальности
        if self.find_user_by_username(username):
            return False, f"Имя пользователя '{username}' уже занято"

        # Создание пользователя
        users = self._load_users()
        user_id = self._get_next_user_id(users)

        try:
            user = User.create_new(user_id, username, password)
        except ValueError as e:
            return False, str(e)

        # Сохранение
        users.append(user.to_dict())
        self._save_users(users)

        # Создание пустого портфеля
        portfolio_service = PortfolioService()
        portfolio_service.create_portfolio(user_id)

        return True, (
            f"Пользователь '{username}' зарегистрирован (id={user_id}). "
            f"Войдите: login --username {username} --password ****"
        )

    def login(self, username: str, password: str) -> tuple[bool, str]:
        """
        Выполняет вход пользователя.

        Args:
            username: Имя пользователя.
            password: Пароль.

        Returns:
            успех, сообщение.
        """
        user = self.find_user_by_username(username)
        if not user:
            return False, f"Пользователь '{username}' не найден"

        if not user.verify_password(password):
            return False, "Неверный пароль"

        self._current_user = user
        return True, f"Вы вошли как '{username}'"

    def logout(self) -> tuple[bool, str]:
        """
        Выполняет выход пользователя.

        Returns:
            успех, сообщение.
        """
        if not self._current_user:
            return False, "Вы не были залогинены"

        username = self._current_user.username
        self._current_user = None
        return True, f"Вы вышли из аккаунта '{username}'"


class PortfolioService:
    """Сервис для работы с портфелями."""

    PORTFOLIOS_FILE = "portfolios.json"

    def _load_portfolios(self) -> list[dict]:
        """Загружает список портфелей."""
        return load_json(self.PORTFOLIOS_FILE) or []

    def _save_portfolios(self, portfolios: list[dict]) -> None:
        """Сохраняет список портфелей."""
        save_json(self.PORTFOLIOS_FILE, portfolios)

    def create_portfolio(self, user_id: int) -> Portfolio:
        """
        Создаёт пустой портфель для пользователя.

        Args:
            user_id: ID пользователя.

        Returns:
            Созданный портфель.
        """
        portfolios = self._load_portfolios()

        # Проверяем, что портфель ещё не существует
        for p in portfolios:
            if p["user_id"] == user_id:
                return Portfolio.from_dict(p)

        portfolio = Portfolio(user_id=user_id)
        portfolios.append(portfolio.to_dict())
        self._save_portfolios(portfolios)
        return portfolio

    def get_portfolio(self, user_id: int) -> Portfolio | None:
        """
        Получает портфель пользователя.

        Args:
            user_id: ID пользователя.

        Returns:
            Портфель или None.
        """
        portfolios = self._load_portfolios()
        for p in portfolios:
            if p["user_id"] == user_id:
                return Portfolio.from_dict(p)
        return None

    def save_portfolio(self, portfolio: Portfolio) -> None:
        """
        Сохраняет портфель.

        Args:
            portfolio: Портфель для сохранения.
        """
        portfolios = self._load_portfolios()
        for i, p in enumerate(portfolios):
            if p["user_id"] == portfolio.user_id:
                portfolios[i] = portfolio.to_dict()
                self._save_portfolios(portfolios)
                return

        # Если не нашли - добавляем
        portfolios.append(portfolio.to_dict())
        self._save_portfolios(portfolios)


class RatesService:
    """Сервис для работы с курсами валют."""

    RATES_FILE = "rates.json"

    def _load_rates(self) -> dict:
        """Загружает курсы."""
        return load_json(self.RATES_FILE) or {}

    def _save_rates(self, rates: dict) -> None:
        """Сохраняет курсы."""
        save_json(self.RATES_FILE, rates)

    def get_rate(
        self, from_currency: str, to_currency: str
    ) -> tuple[float, str] | None:
        """
        Получает курс обмена.

        Args:
            from_currency: Исходная валюта.
            to_currency: Целевая валюта.

        Returns:
            курс, время обновления или None.
        """
        rates = self._load_rates()
        return get_rate_from_cache(from_currency, to_currency, rates)

    def get_all_rates(self) -> dict:
        """Возвращает все курсы."""
        return self._load_rates()

    def is_currency_known(self, currency_code: str) -> bool:
        """
        Проверяет, известна ли валюта.

        Args:
            currency_code: Код валюты.

        Returns:
            True, если валюта известна.
        """
        currency_code = currency_code.upper()
        if currency_code == "USD":
            return True

        rates = self._load_rates()
        for key in rates:
            if isinstance(rates[key], dict):
                if currency_code in key.split("_"):
                    return True
        return False


class TradingService:
    """Сервис для торговых операций."""

    def __init__(
        self,
        user_service: UserService,
        portfolio_service: PortfolioService,
        rates_service: RatesService,
    ):
        """Инициализация сервиса."""
        self.user_service = user_service
        self.portfolio_service = portfolio_service
        self.rates_service = rates_service

    def _require_login(self) -> tuple[bool, str] | None:
        """Проверяет, что пользователь залогинен."""
        if not self.user_service.is_logged_in():
            return False, "Сначала выполните login"
        return None

    def show_portfolio(self, base_currency: str = "USD") -> tuple[bool, str]:
        """
        Показывает портфель пользователя.

        Args:
            base_currency: Базовая валюта для отображения.

        Returns:
            успех, сообщение.
        """
        login_check = self._require_login()
        if login_check:
            return login_check

        try:
            base_currency = validate_currency_code(base_currency)
        except ValueError as e:
            return False, str(e)

        # Проверяем, что базовая валюта известна
        if not self.rates_service.is_currency_known(base_currency):
            return False, f"Неизвестная базовая валюта '{base_currency}'"

        user = self.user_service.current_user
        portfolio = self.portfolio_service.get_portfolio(user.user_id)

        if not portfolio or not portfolio.wallets:
            return True, f"Портфель пользователя '{user.username}' пуст."

        rates = self.rates_service.get_all_rates()
        lines = [f"Портфель пользователя '{user.username}' (база: {base_currency}):"]

        total = 0.0
        for code, wallet in portfolio.wallets.items():
            balance = wallet.balance
            if code == base_currency:
                value_in_base = balance
            else:
                rate_info = self.rates_service.get_rate(code, base_currency)
                if rate_info:
                    value_in_base = balance * rate_info[0]
                else:
                    value_in_base = 0.0

            total += value_in_base

            if code in ("BTC", "ETH"):
                lines.append(
                    f"- {code}: {balance:.4f}  → {value_in_base:.2f} {base_currency}"
                )
            else:
                lines.append(
                    f"- {code}: {balance:.2f}  → {value_in_base:.2f} {base_currency}"
                )

        lines.append("---------------------------------")
        lines.append(f"ИТОГО: {total:,.2f} {base_currency}")

        return True, "\n".join(lines)

    def buy(self, currency: str, amount: float | str) -> tuple[bool, str]:
        """
        Покупка валюты.

        Args:
            currency: Код валюты.
            amount: Количество.

        Returns:
            успех, сообщение.
        """
        login_check = self._require_login()
        if login_check:
            return login_check

        try:
            currency = validate_currency_code(currency)
            amount = validate_amount(amount)
        except ValueError as e:
            return False, str(e)

        # Получаем курс
        rate_info = self.rates_service.get_rate(currency, "USD")
        if not rate_info:
            return False, f"Не удалось получить курс для {currency}→USD"

        rate = rate_info[0]

        user = self.user_service.current_user
        portfolio = self.portfolio_service.get_portfolio(user.user_id)
        if not portfolio:
            portfolio = self.portfolio_service.create_portfolio(user.user_id)

        # Получаем или создаём кошелёк
        wallet = portfolio.get_wallet(currency)
        old_balance = wallet.balance if wallet else 0.0

        if not wallet:
            wallet = portfolio.add_currency(currency)

        # Пополняем баланс
        wallet.deposit(amount)
        new_balance = wallet.balance

        # Сохраняем
        self.portfolio_service.save_portfolio(portfolio)

        # Оценочная стоимость
        cost = amount * rate

        lines = [
            f"Покупка выполнена: {amount:.4f} {currency} по курсу {rate:.2f} USD/{currency}",
            "Изменения в портфеле:",
            f"- {currency}: было {old_balance:.4f} → стало {new_balance:.4f}",
            f"Оценочная стоимость покупки: {cost:,.2f} USD",
        ]

        return True, "\n".join(lines)

    def sell(self, currency: str, amount: float | str) -> tuple[bool, str]:
        """
        Продажа валюты.

        Args:
            currency: Код валюты.
            amount: Количество.

        Returns:
            успех, сообщение.
        """
        login_check = self._require_login()
        if login_check:
            return login_check

        try:
            currency = validate_currency_code(currency)
            amount = validate_amount(amount)
        except ValueError as e:
            return False, str(e)

        user = self.user_service.current_user
        portfolio = self.portfolio_service.get_portfolio(user.user_id)

        if not portfolio:
            return False, (
                f"У вас нет кошелька '{currency}'. "
                "Добавьте валюту: она создаётся автоматически при первой покупке."
            )

        wallet = portfolio.get_wallet(currency)
        if not wallet:
            return False, (
                f"У вас нет кошелька '{currency}'. "
                "Добавьте валюту: она создаётся автоматически при первой покупке."
            )

        old_balance = wallet.balance

        # Проверяем баланс и снимаем средства
        try:
            wallet.withdraw(amount)
        except ValueError as e:
            return False, str(e)

        new_balance = wallet.balance

        # Получаем курс для оценки выручки
        rate_info = self.rates_service.get_rate(currency, "USD")
        if rate_info:
            rate = rate_info[0]
            revenue = amount * rate
        else:
            rate = 0
            revenue = 0

        # Сохраняем
        self.portfolio_service.save_portfolio(portfolio)

        lines = [
            f"Продажа выполнена: {amount:.4f} {currency} по курсу {rate:.2f} USD/{currency}",
            "Изменения в портфеле:",
            f"- {currency}: было {old_balance:.4f} → стало {new_balance:.4f}",
            f"Оценочная выручка: {revenue:,.2f} USD",
        ]

        return True, "\n".join(lines)

    def get_rate(self, from_currency: str, to_currency: str) -> tuple[bool, str]:
        """
        Получает курс обмена.

        Args:
            from_currency: Исходная валюта.
            to_currency: Целевая валюта.

        Returns:
            успех, сообщение.
        """
        try:
            from_currency = validate_currency_code(from_currency)
            to_currency = validate_currency_code(to_currency)
        except ValueError as e:
            return False, str(e)

        rate_info = self.rates_service.get_rate(from_currency, to_currency)
        if not rate_info:
            return False, (
                f"Курс {from_currency}→{to_currency} недоступен. "
                "Повторите попытку позже."
            )

        rate, updated_at = rate_info

        # Форматируем время
        try:
            dt = datetime.fromisoformat(updated_at)
            time_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError):
            time_str = updated_at

        # Обратный курс
        if rate > 0:
            reverse_rate = 1.0 / rate
        else:
            reverse_rate = 0

        lines = [
            f"Курс {from_currency}→{to_currency}: {rate:.8f} (обновлено: {time_str})",
            f"Обратный курс {to_currency}→{from_currency}: {reverse_rate:.2f}",
        ]

        return True, "\n".join(lines)
