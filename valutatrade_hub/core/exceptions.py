"""Пользовательские исключения"""

from __future__ import annotations


class ValutaTradeError(Exception):
    """Базовое исключение для всех ошибок приложения"""

    pass


class InsufficientFundsError(ValutaTradeError):
    """Недостаточно средств на счёте"""

    def __init__(self, available: float, required: float, code: str):
        self.available = available
        self.required = required
        self.code = code
        message = (
            f"Недостаточно средств: доступно {available:.4f} {code}, "
            f"требуется {required:.4f} {code}"
        )
        super().__init__(message)


class CurrencyNotFoundError(ValutaTradeError):
    """Неизвестная валюта"""

    def __init__(self, code: str):
        self.code = code
        message = f"Неизвестная валюта '{code}'"
        super().__init__(message)


class ApiRequestError(ValutaTradeError):
    """Ошибка при обращении к внешнему API"""

    def __init__(self, reason: str):
        self.reason = reason
        message = f"Ошибка при обращении к внешнему API: {reason}"
        super().__init__(message)


class AuthenticationError(ValutaTradeError):
    """Ошибка аутентификации"""

    pass


class ValidationError(ValutaTradeError):
    """Ошибка валидации данных"""

    pass
