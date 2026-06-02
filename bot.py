"""
Crypto Telegram Bot — Bitcoin + Ethereum + TON
Функционал: баланс, транзакции, мониторинг китов, алерты
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import wallet, transactions, whales, alerts, ton

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Регистрируем роутеры
dp.include_router(wallet.router)
dp.include_router(transactions.router)
dp.include_router(whales.router)
dp.include_router(alerts.router)
dp.include_router(ton.router)


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    text = (
        "🤖 *Crypto Monitor Bot*\n\n"
        "Поддерживаемые сети: *Bitcoin*, *Ethereum*, *TON*\n\n"
        "📋 *BTC / ETH команды:*\n"
        "/balance — баланс кошелька\n"
        "/tx — инфо о транзакции\n"
        "/history — история транзакций\n"
        "/watch — следить за кошельком\n"
        "/unwatch — перестать следить\n"
        "/watched — список отслеживаемых\n"
        "/whales — крупные транзакции (киты)\n"
        "/gas — цена газа ETH\n"
        "/price — курс BTC, ETH и TON\n\n"
        "💎 *TON команды:*\n"
        "/tonbalance — баланс TON кошелька\n"
        "/tontx — инфо о TON транзакции\n"
        "/tonhistory — история TON транзакций\n\n"
        "_TON адреса также поддерживаются в /watch_\n\n"
        "/help — помощь"
    )
    await message.answer(text, parse_mode="Markdown")


@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    await cmd_start(message)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
