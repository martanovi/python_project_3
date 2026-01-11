"""Бизнес-логика приложения"""

from __future__ import annotations

from datetime import datetime

from valutatrade_hub.core.currencies import get_currency, is_currency_known
from valutatrade_hub.core.exceptions import (
    ApiRequestError,
    CurrencyNotFoundError,
    InsufficientFundsError,
)
from valutatrade_hub.core.models import Portfolio, User
from valutatrade_hub.core.utils import (
    get_rate_from_cache,
    validate_amount,
    validate_currency_code,
)
from valutatrade_hub.decorators import log_action
from valutatrade_hub.infra.database import get_database
from valutatrade_hub.infra.settings import get_settings


class UserService:
    """Сервис для работы с пользователями"""

    def __init__(self):
        self._current_user: User | None = None
        self._db = get_database()

    @property
    def current_user(self) -> User | None:
        """Возвращает текущего залогиненного пользователя."""
        return self._current_user

    def is_logged_in(self) -> bool:
        """Проверяет, залогинен ли пользователь."""
        return self._current_user is not None

    def find_user_by_username(self, username: str) -> User | None:
        """
        Находит пользователя по имени.

        Args:
            username: Имя пользователя.

        Returns:
            Объект User или None.
        """
        user_data = self._db.find_user(username)
        if user_data:
            return User.from_dict(user_data)
        return None

    @log_action("REGISTER")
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
        user_id = self._db.get_next_user_id()

        try:
            user = User.create_new(user_id, username, password)
        except ValueError as e:
            return False, str(e)

        # Сохранение
        self._db.add_user(user.to_dict())

        # Создание пустого портфеля
        portfolio = Portfolio(user_id=user_id)
        self._db.save_portfolio(portfolio.to_dict())

        return True, (
            f"Пользователь '{username}' зарегистрирован (id={user_id}). "
            f"Войдите: login --username {username} --password ****"
        )

    @log_action("LOGIN")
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
    """Сервис для работы с портфелями"""

    def __init__(self):
        self._db = get_database()

    def create_portfolio(self, user_id: int) -> Portfolio:
        """
        Создаёт пустой портфель для пользователя.

        Args:
            user_id: ID пользователя.

        Returns:
            Созданный портфель.
        """
        existing = self._db.get_portfolio(user_id)
        if existing:
            return Portfolio.from_dict(existing)

        portfolio = Portfolio(user_id=user_id)
        self._db.save_portfolio(portfolio.to_dict())
        return portfolio

    def get_portfolio(self, user_id: int) -> Portfolio | None:
        """
        Получает портфель пользователя.

        Args:
            user_id: ID пользователя.

        Returns:
            Портфель или None.
        """
        data = self._db.get_portfolio(user_id)
        if data:
            return Portfolio.from_dict(data)
        return None

    def save_portfolio(self, portfolio: Portfolio) -> None:
        """
        Сохраняет портфель.

        Args:
            portfolio: Портфель для сохранения.
        """
        self._db.save_portfolio(portfolio.to_dict())


class RatesService:
    """Сервис для работы с курсами валют"""

    def __init__(self):
        self._db = get_database()
        self._settings = get_settings()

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

        Raises:
            CurrencyNotFoundError: Если валюта не найдена.
            ApiRequestError: Если не удалось получить курс.
        """
        # Валидация валют через реестр
        get_currency(from_currency)  # Бросает CurrencyNotFoundError
        get_currency(to_currency)

        rates = self._db.get_rates()
        result = get_rate_from_cache(from_currency, to_currency, rates)

        if not result:
            # Пытаемся обновить курсы (заглушка)
            raise ApiRequestError(f"Курс {from_currency}→{to_currency} недоступен")

        return result

    def get_all_rates(self) -> dict:
        """Возвращает все курсы."""
        return self._db.get_rates()

    def is_currency_known(self, currency_code: str) -> bool:
        """
        Проверяет, известна ли валюта.

        Args:
            currency_code: Код валюты.

        Returns:
            True, если валюта известна.
        """
        return is_currency_known(currency_code)


class TradingService:
    """Сервис для торговых операций"""

    def __init__(
        self,
        user_service: UserService,
        portfolio_service: PortfolioService,
        rates_service: RatesService,
    ):
        self.user_service = user_service
        self.portfolio_service = portfolio_service
        self.rates_service = rates_service
        self._settings = get_settings()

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
            # Проверяем через реестр валют
            get_currency(base_currency)
        except CurrencyNotFoundError:
            return False, f"Неизвестная базовая валюта '{base_currency}'"
        except ValueError as e:
            return False, str(e)

        user = self.user_service.current_user
        portfolio = self.portfolio_service.get_portfolio(user.user_id)

        if not portfolio or not portfolio.wallets:
            return True, f"Портфель пользователя '{user.username}' пуст."

        lines = [f"Портфель пользователя '{user.username}' (база: {base_currency}):"]

        total = 0.0
        for code, wallet in portfolio.wallets.items():
            balance = wallet.balance
            if code == base_currency:
                value_in_base = balance
            else:
                try:
                    rate_info = self.rates_service.get_rate(code, base_currency)
                    if rate_info:
                        value_in_base = balance * rate_info[0]
                    else:
                        value_in_base = 0.0
                except (CurrencyNotFoundError, ApiRequestError):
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

    @log_action("BUY")
    def buy(self, currency: str, amount: float | str) -> tuple[bool, str]:
        """
        Покупка валюты.

        Args:
            currency: Код валюты.
            amount: Количество.

        Returns:
            успех, сообщение.

        Raises:
            CurrencyNotFoundError: Если валюта не найдена.
        """
        login_check = self._require_login()
        if login_check:
            return login_check

        try:
            currency = validate_currency_code(currency)
            amount = validate_amount(amount)
        except ValueError as e:
            return False, str(e)

        # Валидация через реестр валют (может бросить CurrencyNotFoundError)
        get_currency(currency)

        # Получаем курс
        try:
            rate_info = self.rates_service.get_rate(currency, "USD")
            rate = rate_info[0] if rate_info else 0
        except ApiRequestError:
            return False, f"Не удалось получить курс для {currency}→USD"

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

    @log_action("SELL")
    def sell(self, currency: str, amount: float | str) -> tuple[bool, str]:
        """
        Продажа валюты.

        Args:
            currency: Код валюты.
            amount: Количество.

        Returns:
            успех, сообщение.

        Raises:
            CurrencyNotFoundError: Если валюта не найдена.
            InsufficientFundsError: Если недостаточно средств.
        """
        login_check = self._require_login()
        if login_check:
            return login_check

        try:
            currency = validate_currency_code(currency)
            amount = validate_amount(amount)
        except ValueError as e:
            return False, str(e)

        # Валидация через реестр валют (может бросить CurrencyNotFoundError)
        get_currency(currency)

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

        # Проверяем баланс
        if amount > old_balance:
            raise InsufficientFundsError(
                available=old_balance,
                required=amount,
                code=currency,
            )

        # Снимаем средства
        wallet.withdraw(amount)
        new_balance = wallet.balance

        # Получаем курс для оценки выручки
        try:
            rate_info = self.rates_service.get_rate(currency, "USD")
            rate = rate_info[0] if rate_info else 0
            revenue = amount * rate
        except ApiRequestError:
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

        Raises:
            CurrencyNotFoundError: Если валюта не найдена.
            ApiRequestError: Если курс недоступен.
        """
        try:
            from_currency = validate_currency_code(from_currency)
            to_currency = validate_currency_code(to_currency)
        except ValueError as e:
            return False, str(e)

        # Валидация через реестр валют
        get_currency(from_currency)
        get_currency(to_currency)

        rate_info = self.rates_service.get_rate(from_currency, to_currency)
        if not rate_info:
            raise ApiRequestError(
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
