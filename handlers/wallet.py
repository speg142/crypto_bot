# handlers/wallet.py

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.blockchain import btc_get_balance, eth_get_balance, get_prices, eth_get_gas
from services.storage import detect_chain

router = Router()


class WalletState(StatesGroup):
    waiting_balance = State()


@router.message(Command("balance"))
async def cmd_balance(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        # Адрес передан сразу — обрабатываем без вопроса
        await fetch_balance(message, args[1].strip())
    else:
        await message.answer(
            "💳 *Проверка баланса*\n\n"
            "Введите адрес кошелька:\n\n"
            "_Поддерживаются BTC и ETH адреса_",
            parse_mode="Markdown"
        )
        await state.set_state(WalletState.waiting_balance)


@router.message(WalletState.waiting_balance)
async def process_balance_address(message: types.Message, state: FSMContext):
    await state.clear()
    await fetch_balance(message, message.text.strip())


async def fetch_balance(message: types.Message, address: str):
    chain = detect_chain(address)
    await message.answer("🔍 Запрашиваю баланс...")

    if chain == "btc":
        data = await btc_get_balance(address)
        if "error" in data:
            await message.answer(f"❌ {data['error']}")
            return
        prices = await get_prices()
        usd_val = round(data["balance_btc"] * prices["btc_usd"], 2) if "btc_usd" in prices else "N/A"
        text = (
            f"₿ *Bitcoin Адрес*\n"
            f"`{address}`\n\n"
            f"💰 Баланс: `{data['balance_btc']} BTC`\n"
            f"💵 В долларах: `~${usd_val:,}`\n"
            f"📊 Транзакций: `{data['tx_count']}`\n\n"
            f"🔗 [Открыть в Blockstream](https://blockstream.info/address/{address})"
        )

    elif chain == "eth":
        data = await eth_get_balance(address)
        if "error" in data:
            await message.answer(f"❌ {data['error']}")
            return
        prices = await get_prices()
        usd_val = round(data["balance_eth"] * prices["eth_usd"], 2) if "eth_usd" in prices else "N/A"
        text = (
            f"Ξ *Ethereum Адрес*\n"
            f"`{address}`\n\n"
            f"💰 Баланс: `{data['balance_eth']} ETH`\n"
            f"💵 В долларах: `~${usd_val:,}`\n\n"
            f"🔗 [Открыть в Etherscan](https://etherscan.io/address/{address})"
        )
    else:
        await message.answer(
            "❓ Не удалось определить сеть.\n\n"
            "Форматы адресов:\n"
            "• BTC: начинается с `1`, `3` или `bc1`\n"
            "• ETH: начинается с `0x`, длина 42 символа",
            parse_mode="Markdown"
        )
        return

    await message.answer(text, parse_mode="Markdown", disable_web_page_preview=True)


@router.message(Command("price"))
async def cmd_price(message: types.Message):
    await message.answer("📈 Получаю курсы...")
    data = await get_prices()
    if "error" in data:
        await message.answer(f"❌ {data['error']}")
        return
    btc_emoji = "📈" if data["btc_change"] >= 0 else "📉"
    eth_emoji = "📈" if data["eth_change"] >= 0 else "📉"
    text = (
        f"💹 *Курсы криптовалют*\n\n"
        f"₿ *Bitcoin:* `${data['btc_usd']:,}` {btc_emoji} `{data['btc_change']}%`\n"
        f"Ξ *Ethereum:* `${data['eth_usd']:,}` {eth_emoji} `{data['eth_change']}%`\n\n"
        f"_Данные: CoinGecko_"
    )
    await message.answer(text, parse_mode="Markdown")


@router.message(Command("gas"))
async def cmd_gas(message: types.Message):
    await message.answer("⛽ Запрашиваю цену газа...")
    data = await eth_get_gas()
    if "error" in data:
        await message.answer(f"❌ {data['error']}")
        return
    text = (
        f"⛽ *Газ Ethereum*\n\n"
        f"🐢 Медленно: `{data['slow']} Gwei`\n"
        f"🚗 Стандарт: `{data['standard']} Gwei`\n"
        f"🚀 Быстро: `{data['fast']} Gwei`"
    )
    await message.answer(text, parse_mode="Markdown")
