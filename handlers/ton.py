# handlers/ton.py — TON блокчейн

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.blockchain import ton_get_balance, ton_get_tx, ton_get_history, get_prices

router = Router()


class TonState(StatesGroup):
    waiting_balance = State()
    waiting_tx      = State()
    waiting_history = State()


# ─── /tonbalance ───────────────────────────

@router.message(Command("tonbalance"))
async def cmd_ton_balance(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await fetch_ton_balance(message, args[1].strip())
    else:
        await message.answer(
            "💎 *Баланс TON кошелька*\n\n"
            "Введите адрес TON кошелька:\n\n"
            "_Поддерживаемые форматы (48 символов):_\n"
            "• `EQ...` — стандартный\n"
            "• `UQ...` — стандартный\n"
            "• `UQCC-...` — с дефисом (тоже работает)\n"
            "• `0:abc123...` — raw формат",
            parse_mode="Markdown"
        )
        await state.set_state(TonState.waiting_balance)


@router.message(TonState.waiting_balance)
async def process_ton_balance(message: types.Message, state: FSMContext):
    await state.clear()
    await fetch_ton_balance(message, message.text.strip())


async def fetch_ton_balance(message: types.Message, address: str):
    await message.answer("🔍 Запрашиваю баланс TON...")
    data = await ton_get_balance(address)
    if "error" in data:
        await message.answer(f"❌ {data['error']}")
        return

    prices = await get_prices()
    usd_val = "N/A"
    if "ton_usd" in prices:
        usd_val = f"${round(data['balance_ton'] * prices['ton_usd'], 2):,}"

    state_emoji = {
        "active": "✅ Активен",
        "uninitialized": "⚠️ Не инициализирован",
        "frozen": "❄️ Заморожен",
    }.get(data["state"], data["state"])

    text = (
        f"💎 *TON Кошелёк*\n"
        f"`{address}`\n\n"
        f"💰 Баланс: `{data['balance_ton']} TON`\n"
        f"💵 В долларах: `~{usd_val}`\n"
        f"📊 Статус: {state_emoji}\n\n"
        f"🔗 [Открыть в Tonviewer](https://tonviewer.com/{address})"
    )
    await message.answer(text, parse_mode="Markdown", disable_web_page_preview=True)


# ─── /tontx ────────────────────────────────

@router.message(Command("tontx"))
async def cmd_ton_tx(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await fetch_ton_tx(message, args[1].strip())
    else:
        await message.answer(
            "🔎 *Поиск TON транзакции*\n\n"
            "Введите хэш транзакции TON:\n\n"
            "_Хэш — base64 строка из деталей транзакции_",
            parse_mode="Markdown"
        )
        await state.set_state(TonState.waiting_tx)


@router.message(TonState.waiting_tx)
async def process_ton_tx(message: types.Message, state: FSMContext):
    await state.clear()
    await fetch_ton_tx(message, message.text.strip())


async def fetch_ton_tx(message: types.Message, tx_hash: str):
    await message.answer("🔍 Ищу транзакцию TON...")
    data = await ton_get_tx(tx_hash)
    if "error" in data:
        await message.answer(f"❌ {data['error']}")
        return

    text = (
        f"💎 *Транзакция TON*\n\n"
        f"🔑 Hash: `{data['hash']}`\n"
        f"📤 От: `{data['from']}`\n"
        f"📥 Кому: `{data['to']}`\n"
        f"💰 Сумма: `{data['value_ton']} TON`\n"
        f"💸 Комиссия: `{data['fee_ton']} TON`\n"
        f"⏱ LT: `{data['lt']}`\n\n"
        f"🔗 [Открыть в Tonviewer](https://tonviewer.com/transaction/{data['full_hash']})"
    )
    await message.answer(text, parse_mode="Markdown", disable_web_page_preview=True)


# ─── /tonhistory ───────────────────────────

@router.message(Command("tonhistory"))
async def cmd_ton_history(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await fetch_ton_history(message, args[1].strip())
    else:
        await message.answer(
            "📜 *История TON транзакций*\n\n"
            "Введите адрес TON кошелька:\n\n"
            "_Форматы: `EQ...` или `UQ...` (48 символов)_",
            parse_mode="Markdown"
        )
        await state.set_state(TonState.waiting_history)


@router.message(TonState.waiting_history)
async def process_ton_history(message: types.Message, state: FSMContext):
    await state.clear()
    await fetch_ton_history(message, message.text.strip())


async def fetch_ton_history(message: types.Message, address: str):
    await message.answer("📜 Загружаю историю TON...")
    txs = await ton_get_history(address, limit=10)
    if not txs:
        await message.answer("❌ Нет транзакций или адрес не найден")
        return

    lines = [f"💎 *История транзакций TON*\n`{address[:20]}...`\n"]
    for i, tx in enumerate(txs, 1):
        lines.append(
            f"{i}. 💰 `{tx['value_ton']} TON`\n"
            f"   📤 `{str(tx['from'])[:12]}...`\n"
            f"   🔗 [tx](https://tonviewer.com/transaction/{tx['full_hash']})"
        )

    await message.answer("\n".join(lines), parse_mode="Markdown", disable_web_page_preview=True)
