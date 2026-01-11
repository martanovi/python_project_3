"""Модели данных"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime

from valutatrade_hub.core.exceptions import InsufficientFundsError


class User:
    """Класс пользователя системы"""

    def __init__(
        self,
        user_id: int,
        username: str,
        hashed_password: str,
        salt: str,
        registration_date: datetime | None = None,
    ):
        """
        Инициализация пользователя.

        Args:
            user_id: Уникальный идентификатор пользователя.
            username: Имя пользователя.
            hashed_password: Пароль в зашифрованном виде.
            salt: Уникальная соль для пользователя.
            registration_date: Дата регистрации пользователя.
        """
        self._user_id = user_id
        self._username = ""
        self._hashed_password = hashed_password
        self._salt = salt
        self._registration_date = registration_date or datetime.now()

        # Используем сеттер для валидации
        self.username = username

    @property
    def user_id(self) -> int:
        """Геттер для user_id."""
        return self._user_id

    @property
    def username(self) -> str:
        """Геттер для username."""
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        """
        Сеттер для username с проверкой.

        Args:
            value: Новое имя пользователя.

        Raises:
            ValueError: Если имя пустое.
        """
        if not value or not value.strip():
            raise ValueError("Имя не может быть пустым")
        self._username = value.strip()

    @property
    def hashed_password(self) -> str:
        """Геттер для hashed_password."""
        return self._hashed_password

    @property
    def salt(self) -> str:
        """Геттер для salt."""
        return self._salt

    @property
    def registration_date(self) -> datetime:
        """Геттер для registration_date."""
        return self._registration_date

    @staticmethod
    def generate_salt() -> str:
        """Генерирует случайную соль."""
        return secrets.token_hex(8)

    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        """
        Хеширует пароль с солью.

        Args:
            password: Пароль для хеширования.
            salt: Соль для хеширования.

        Returns:
            Хешированный пароль.
        """
        return hashlib.sha256((password + salt).encode()).hexdigest()

    def get_user_info(self) -> dict:
        """
        Возвращает информацию о пользователе (без пароля).

        Returns:
            Словарь с информацией о пользователе.
        """
        return {
            "user_id": self._user_id,
            "username": self._username,
            "registration_date": self._registration_date.isoformat(),
        }

    def change_password(self, new_password: str) -> None:
        """
        Изменяет пароль пользователя.

        Args:
            new_password: Новый пароль.

        Raises:
            ValueError: Если пароль короче 4 символов.
        """
        if len(new_password) < 4:
            raise ValueError("Пароль должен быть не короче 4 символов")
        self._salt = self.generate_salt()
        self._hashed_password = self.hash_password(new_password, self._salt)

    def verify_password(self, password: str) -> bool:
        """
        Проверяет введённый пароль на совпадение.

        Args:
            password: Пароль для проверки.

        Returns:
            True, если пароль верный.
        """
        return self._hashed_password == self.hash_password(password, self._salt)

    def to_dict(self) -> dict:
        """Преобразует объект в словарь для сериализации."""
        return {
            "user_id": self._user_id,
            "username": self._username,
            "hashed_password": self._hashed_password,
            "salt": self._salt,
            "registration_date": self._registration_date.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        """
        Создаёт объект User из словаря.

        Args:
            data: Словарь с данными пользователя.

        Returns:
            Объект User.
        """
        return cls(
            user_id=data["user_id"],
            username=data["username"],
            hashed_password=data["hashed_password"],
            salt=data["salt"],
            registration_date=datetime.fromisoformat(data["registration_date"]),
        )

    @classmethod
    def create_new(cls, user_id: int, username: str, password: str) -> "User":
        """
        Создаёт нового пользователя с хешированием пароля.

        Args:
            user_id: ID пользователя.
            username: Имя пользователя.
            password: Пароль (будет захеширован).

        Returns:
            Новый объект User.

        Raises:
            ValueError: Если пароль короче 4 символов.
        """
        if len(password) < 4:
            raise ValueError("Пароль должен быть не короче 4 символов")
        salt = cls.generate_salt()
        hashed_password = cls.hash_password(password, salt)
        return cls(
            user_id=user_id,
            username=username,
            hashed_password=hashed_password,
            salt=salt,
            registration_date=datetime.now(),
        )


class Wallet:
    """Класс кошелька пользователя для одной конкретной валюты"""

    def __init__(self, currency_code: str, balance: float = 0.0):
        """
        Инициализация кошелька.

        Args:
            currency_code: Код валюты (например, "USD", "BTC").
            balance: Баланс в данной валюте.
        """
        if not currency_code or not currency_code.strip():
            raise ValueError("Код валюты не может быть пустым")
        self._currency_code = currency_code.upper().strip()
        self._balance = 0.0
        # Используем сеттер для валидации
        self.balance = balance

    @property
    def currency_code(self) -> str:
        """Геттер для currency_code."""
        return self._currency_code

    @property
    def balance(self) -> float:
        """Геттер для balance."""
        return self._balance

    @balance.setter
    def balance(self, value: float) -> None:
        """
        Сеттер для balance с проверками.

        Args:
            value: Новое значение баланса.

        Raises:
            TypeError: Если значение не число.
            ValueError: Если значение отрицательное.
        """
        if not isinstance(value, (int, float)):
            raise TypeError("Баланс должен быть числом")
        if value < 0:
            raise ValueError("Баланс не может быть отрицательным")
        self._balance = float(value)

    def deposit(self, amount: float) -> None:
        """
        Пополнение баланса.

        Args:
            amount: Сумма пополнения.

        Raises:
            ValueError: Если сумма не положительная.
        """
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("Сумма пополнения должна быть положительным числом")
        self._balance += amount

    def withdraw(self, amount: float) -> None:
        """
        Снятие средств.

        Args:
            amount: Сумма снятия.

        Raises:
            ValueError: Если сумма не положительная.
            InsufficientFundsError: Если сумма превышает баланс.
        """
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("Сумма снятия должна быть положительным числом")
        if amount > self._balance:
            raise InsufficientFundsError(
                available=self._balance,
                required=amount,
                code=self._currency_code,
            )
        self._balance -= amount

    def get_balance_info(self) -> str:
        """
        Возвращает информацию о текущем балансе.

        Returns:
            Строка с информацией о балансе.
        """
        return f"{self._currency_code}: {self._balance:.4f}"

    def to_dict(self) -> dict:
        """Преобразует объект в словарь для сериализации."""
        return {
            "currency_code": self._currency_code,
            "balance": self._balance,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Wallet":
        """
        Создаёт объект Wallet из словаря.

        Args:
            data: Словарь с данными кошелька.

        Returns:
            Объект Wallet.
        """
        return cls(
            currency_code=data["currency_code"],
            balance=data.get("balance", 0.0),
        )


class Portfolio:
    """Класс управления всеми кошельками одного пользователя"""

    def __init__(self, user_id: int, wallets: dict[str, Wallet] | None = None):
        """
        Инициализация портфеля.

        Args:
            user_id: Уникальный идентификатор пользователя.
            wallets: Словарь кошельков.
        """
        self._user_id = user_id
        self._wallets: dict[str, Wallet] = wallets or {}

    @property
    def user_id(self) -> int:
        """Геттер для user_id (без возможности перезаписи)."""
        return self._user_id

    @property
    def wallets(self) -> dict[str, Wallet]:
        """Геттер для wallets - возвращает копию словаря."""
        return self._wallets.copy()

    def add_currency(self, currency_code: str) -> Wallet:
        """
        Добавляет новый кошелёк в портфель.

        Args:
            currency_code: Код валюты.

        Returns:
            Созданный кошелёк.

        Raises:
            ValueError: Если кошелёк с таким кодом уже существует.
        """
        currency_code = currency_code.upper().strip()
        if currency_code in self._wallets:
            raise ValueError(f"Кошелёк '{currency_code}' уже существует в портфеле")
        wallet = Wallet(currency_code=currency_code, balance=0.0)
        self._wallets[currency_code] = wallet
        return wallet

    def get_wallet(self, currency_code: str) -> Wallet | None:
        """
        Возвращает объект Wallet по коду валюты.

        Args:
            currency_code: Код валюты.

        Returns:
            Объект Wallet или None, если не найден.
        """
        return self._wallets.get(currency_code.upper().strip())

    def get_or_create_wallet(self, currency_code: str) -> Wallet:
        """
        Возвращает существующий кошелёк или создаёт новый.

        Args:
            currency_code: Код валюты.

        Returns:
            Объект Wallet.
        """
        currency_code = currency_code.upper().strip()
        if currency_code not in self._wallets:
            return self.add_currency(currency_code)
        return self._wallets[currency_code]

    def get_total_value(self, base_currency: str, rates: dict) -> float:
        """
        Возвращает общую стоимость всех валют в базовой валюте.

        Args:
            base_currency: Базовая валюта для конвертации.
            rates: Словарь с курсами валют.

        Returns:
            Общая стоимость в базовой валюте.
        """
        total = 0.0
        base_currency = base_currency.upper()

        for currency_code, wallet in self._wallets.items():
            if wallet.balance == 0:
                continue

            if currency_code == base_currency:
                total += wallet.balance
            else:
                # Ищем курс CURRENCY_BASE
                rate_key = f"{currency_code}_{base_currency}"
                if rate_key in rates and isinstance(rates[rate_key], dict):
                    rate = rates[rate_key].get("rate", 0)
                    total += wallet.balance * rate
                else:
                    # Пробуем обратный курс
                    reverse_key = f"{base_currency}_{currency_code}"
                    if reverse_key in rates and isinstance(rates[reverse_key], dict):
                        rate = rates[reverse_key].get("rate", 0)
                        if rate > 0:
                            total += wallet.balance / rate

        return total

    def to_dict(self) -> dict:
        """Преобразует объект в словарь для сериализации."""
        return {
            "user_id": self._user_id,
            "wallets": {
                code: {"balance": wallet.balance}
                for code, wallet in self._wallets.items()
            },
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Portfolio":
        """
        Создаёт объект Portfolio из словаря.

        Args:
            data: Словарь с данными портфеля.

        Returns:
            Объект Portfolio.
        """
        wallets = {}
        for code, wallet_data in data.get("wallets", {}).items():
            wallets[code] = Wallet(
                currency_code=code,
                balance=wallet_data.get("balance", 0.0),
            )
        return cls(user_id=data["user_id"], wallets=wallets)
