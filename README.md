# Платформа для отслеживания и симуляции торговли валютами

Консольное приложение для управления виртуальным портфелем фиатных и криптовалют с получением актуальных курсов из внешних API.

## Структура проекта

```
finalproject_novikova_group11/
├── data/
│   ├── users.json              # пользователи
│   ├── portfolios.json         # портфели
│   ├── rates.json              # кэш курсов
│   └── exchange_rates.json     # история курсов
├── valutatrade_hub/
│   ├── core/                   # модели, бизнес-логика
│   ├── cli/                    # командный интерфейс
│   ├── infra/                  # SettingsLoader, DatabaseManager
│   └── parser_service/         # получение курсов из API
├── main.py
├── Makefile
└── pyproject.toml
```

## Установка

```bash
make install
```

## Запуск

```bash
make project
# или
poetry run project
```

## Линтинг

```bash
make lint
```


## Команды CLI

### Регистрация и вход

```bash
> register --username alice --password 1234
Пользователь 'alice' зарегистрирован (id=1). Войдите: login --username alice --password ****

> login --username alice --password 1234
Вы вошли как 'alice'
```

### Операции с портфелем

```bash
> buy --currency BTC --amount 0.05
Покупка выполнена: 0.0500 BTC по курсу 59300.00 USD/BTC

> sell --currency BTC --amount 0.01
Продажа выполнена: 0.0100 BTC по курсу 59800.00 USD/BTC

> show-portfolio
Портфель пользователя 'alice' (база: USD):
- BTC: 0.0400  → 2392.00 USD
ИТОГО: 2,392.00 USD
```

### Курсы валют

```bash
> get-rate --from USD --to BTC
Курс USD→BTC: 0.00001685 (обновлено: 2025-10-09 10:30:00)

> show-rates --top 3
> update-rates
```

## Кэш и TTL

Курсы хранятся в `data/rates.json`. TTL по умолчанию — 300 секунд (5 минут). Настраивается в `SettingsLoader`:

```python
RATES_TTL_SECONDS = 300
```

При устаревании кэша система предложит обновить данные командой `update-rates`.

## Parser Service

Сервис получает курсы из:
- **CoinGecko** — криптовалюты (BTC, ETH, SOL и др.)
- **ExchangeRate-API** — фиатные валюты (EUR, GBP, RUB и др.)

### Настройка API-ключа

Для ExchangeRate-API требуется ключ. Получить можно на сайте https://www.exchangerate-api.com/

```bash
export EXCHANGERATE_API_KEY="ваш_ключ"
```

Или добавьте в `.env`.

### Обновление курсов

```bash
> update-rates                          # все источники
> update-rates --source coingecko       # только крипто
> update-rates --source exchangerate    # только фиат
```

## Демонстрация

- [Asciinema: Примеры выполнения команд](https://asciinema.org/a/IVKI9zwrzVBBnAEj)
