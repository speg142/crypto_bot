# 🤖 Crypto Telegram Bot — Bitcoin + Ethereum

## 📁 Структура проекта
```
crypto_bot/
├── bot.py                  # Точка входа
├── config.py               # Все ключи и настройки
├── requirements.txt
├── handlers/
│   ├── wallet.py           # /balance, /price, /gas
│   ├── transactions.py     # /tx, /history
│   ├── whales.py           # /whales
│   └── alerts.py           # /watch, /unwatch, /watched + фоновый мониторинг
├── services/
│   ├── blockchain.py       # Все запросы к BTC/ETH API
│   └── storage.py          # Хранение отслеживаемых адресов
└── data/
    └── watched.json        # Автоматически создаётся
```

---

## 🔑 Что нужно получить

### 1. Telegram Bot Token
1. Открой [@BotFather](https://t.me/BotFather) в Telegram
2. Напиши `/newbot`
3. Следуй инструкциям
4. Скопируй токен вида `1234567890:ABCDEFabcdef...`

### 2. Infura (для Ethereum RPC)
1. Зарегистрируйся на [infura.io](https://infura.io)
2. Создай проект → скопируй URL вида `https://mainnet.infura.io/v3/YOUR_KEY`
3. Бесплатный план — 100,000 запросов/день

### 3. Etherscan API Key (для истории ETH транзакций)
1. Зарегистрируйся на [etherscan.io](https://etherscan.io)
2. Профиль → API Keys → Add
3. Бесплатно — 5 запросов/сек

### 4. Bitcoin API — ключ НЕ нужен
Используется `blockstream.info` — полностью бесплатный публичный API.

---

## 🚀 Установка и запуск

```bash
# 1. Клонируй/скачай проект
cd crypto_bot

# 2. Создай виртуальное окружение
python3 -m venv venv
source venv/Scripts/activate

# 3. Установи зависимости
pip install -r requirements.txt

# 4. Заполни config.py своими ключами
nano config.py

# 5. Запусти бота
python bot.py
```

---

## 📋 Команды бота

| Команда | Описание |
|---------|----------|
| `/balance <адрес>` | Баланс BTC или ETH кошелька |
| `/tx <txid>` | Информация о транзакции |
| `/history <адрес>` | Последние 10 транзакций |
| `/watch <адрес>` | Следить за адресом (алерты) |
| `/unwatch <адрес>` | Перестать следить |
| `/watched` | Список отслеживаемых адресов |
| `/whales` | Крупные транзакции (киты) |
| `/gas` | Текущая цена газа ETH |
| `/price` | Курс BTC и ETH в USD |

---

## ⚙️ Настройки мониторинга (config.py)

```python
WHALE_BTC_THRESHOLD = 100   # Порог для кита в BTC
WHALE_ETH_THRESHOLD = 1000  # Порог для кита в ETH
ALERT_INTERVAL = 60         # Проверка каждые 60 секунд
```
