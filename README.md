# Deribit Ticker Service

Микросервис для получения и хранения цен криптовалют с биржи Deribit.

## Функциональность

1. **Сбор данных**: Каждую минуту получает текущие цены BTC-USD и ETH-USD с биржи Deribit
2. **Хранение**: Сохраняет данные в PostgreSQL (тикер, цена, timestamp)
3. **API**: Предоставляет REST API для доступа к сохраненным данным

## Требования

- Docker и Docker Compose
- Python 3.11+ (для локальной разработки)

## Установка и запуск

### Способ 1: Docker Compose (рекомендуется)

1. **Клонируйте репозиторий:**

    ```bash
    git clone <repository-url>
    cd deribit_ticker
    ```

2. **Создайте файл .env на основе .env.example:**

    ```bash
    cp .env.example .env
    ```

3. **Создайте файл .env на основе .env.example:**

    ```bash
    docker-compose up --build
    ```

**Приложение будет доступно по адресу: http://localhost:8000**