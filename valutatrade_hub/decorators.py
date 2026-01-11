from __future__ import annotations

import functools
from datetime import datetime
from typing import Any, Callable

from valutatrade_hub.logging_config import get_logger


def log_action(
    action_name: str | None = None,
    verbose: bool = False,
) -> Callable:
    """
    Декоратор для логирования доменных операций.

    Args:
        action_name: Название действия (если None, используется имя функции).
        verbose: Добавлять ли подробный контекст.

    Returns:
        Декоратор.

    Пример записи:
        INFO 2025-10-09T12:05:22 BUY user='alice' currency='BTC' amount=0.0500
             rate=59300.00 base='USD' result=OK
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger = get_logger("valutatrade.actions")
            action = action_name or func.__name__.upper()
            timestamp = datetime.now().isoformat()

            # Извлекаем параметры для логирования
            log_params = _extract_log_params(args, kwargs, func)

            try:
                result = func(*args, **kwargs)

                # Логируем успешное выполнение
                log_message = _format_log_message(
                    action=action,
                    params=log_params,
                    result="OK",
                    verbose=verbose,
                    extra_data=result if verbose else None,
                )
                logger.info(log_message)

                return result

            except Exception as e:
                # Логируем ошибку
                log_message = _format_log_message(
                    action=action,
                    params=log_params,
                    result="ERROR",
                    error_type=type(e).__name__,
                    error_message=str(e),
                    verbose=verbose,
                )
                logger.error(log_message)

                # Пробрасываем исключение дальше
                raise

        return wrapper

    return decorator


def _extract_log_params(args: tuple, kwargs: dict, func: Callable) -> dict:
    """Извлекает параметры для логирования из аргументов функции."""
    params = {}

    # Пытаемся извлечь известные параметры
    param_names = ["username", "user_id", "currency", "currency_code", "amount", "rate", "base"]

    for name in param_names:
        if name in kwargs:
            params[name] = kwargs[name]

    # Если есть self, пытаемся получить current_user
    if args and hasattr(args[0], "user_service"):
        service = args[0]
        if hasattr(service, "user_service") and hasattr(service.user_service, "current_user"):
            user = service.user_service.current_user
            if user:
                params["username"] = user.username
                params["user_id"] = user.user_id

    return params


def _format_log_message(
    action: str,
    params: dict,
    result: str,
    error_type: str | None = None,
    error_message: str | None = None,
    verbose: bool = False,
    extra_data: Any = None,
) -> str:
    """Форматирует сообщение для лога."""
    parts = [action]

    # Добавляем параметры
    for key, value in params.items():
        if isinstance(value, float):
            parts.append(f"{key}={value:.4f}")
        else:
            parts.append(f"{key}='{value}'")

    # Добавляем результат
    parts.append(f"result={result}")

    # Добавляем информацию об ошибке
    if error_type:
        parts.append(f"error_type={error_type}")
    if error_message:
        parts.append(f"error_message='{error_message}'")

    # Добавляем подробную информацию
    if verbose and extra_data:
        parts.append(f"data={extra_data}")

    return " ".join(parts)


def confirm_action(prompt: str = "Вы уверены?") -> Callable:
    """
    Декоратор для подтверждения действия.

    Args:
        prompt: Текст запроса подтверждения.

    Returns:
        Декоратор.
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            response = input(f"{prompt} (y/n): ").strip().lower()
            if response in ("y", "yes", "да", "д"):
                return func(*args, **kwargs)
            print("Операция отменена.")
            return None

        return wrapper

    return decorator
