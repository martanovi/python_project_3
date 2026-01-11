"""Настройка логирования"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

# папка для логов
LOGS_DIR = Path(__file__).parent.parent / "logs"

# Параметры по умолчанию
DEFAULT_LOG_LEVEL = logging.INFO
DEFAULT_LOG_FORMAT = (
    "%(levelname)s %(asctime)s %(name)s %(message)s"
)
DEFAULT_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"
DEFAULT_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
DEFAULT_BACKUP_COUNT = 3


def setup_logging(
    level: int = DEFAULT_LOG_LEVEL,
    log_format: str = DEFAULT_LOG_FORMAT,
    date_format: str = DEFAULT_DATE_FORMAT,
    log_file: str = "actions.log",
    max_bytes: int = DEFAULT_MAX_BYTES,
    backup_count: int = DEFAULT_BACKUP_COUNT,
) -> logging.Logger:
    """
    Настраивает логирование приложения.

    Args:
        level: Уровень логирования.
        log_format: Формат сообщений.
        date_format: Формат даты.
        log_file: Имя файла логов.
        max_bytes: Максимальный размер файла для ротации.
        backup_count: Количество резервных копий.

    Returns:
        Настроенный логгер.
    """
    # Создаём директорию для логов
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    # Получаем корневой логгер приложения
    logger = logging.getLogger("valutatrade")
    logger.setLevel(level)

    # Удаляем существующие обработчики
    logger.handlers.clear()

    # Формат
    formatter = logging.Formatter(log_format, datefmt=date_format)

    # Консольный обработчик
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Файловый обработчик с ротацией
    log_path = LOGS_DIR / log_file
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "valutatrade") -> logging.Logger:
    """
    Получает логгер по имени.

    Args:
        name: Имя логгера.

    Returns:
        Логгер.
    """
    return logging.getLogger(name)


# Инициализация логгера при импорте модуля
_logger = setup_logging()
