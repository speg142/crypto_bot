# handlers/transactions.py

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.blockchain import (
    btc_get_tx, btc_get_history,
    eth_get_tx, eth_get_history
)
from services.storage import detect_chain

router = Router()


class TxState(StatesGroup):
    waiting_txid    = State()
    waiting_history = State()


def _is_eth_tx(txid: str) -> bool:
    return txid.startswith("0x") and len(txid) == 66


# ─── /tx ───────────────────────────────────

@router.message(Command("tx"))
async def cmd_tx(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await fetch_tx(message, args[1].strip())
    else:
        await message.answer(
            "🔎 *Поиск транзакции*\n\n"
            "Введите хэш транзакции:\n\n"
            "• BTC TXID: 64 символа\n"
            "• ETH Hash: начинается с `0x`, 66 символов",
            parse_mode="Markdown"
        )
        await state.set_state(TxState.waiting_txid)


@router.message(TxState.waiting_txid)
async def process_txid(message: types.Message, state: FSMContext):
    await state.clear()
    await fetch_tx(message, message.text.strip())


async def fetch_tx(message: types.Message, txid: str):
    await message.answer("🔍 Ищу транзакцию...")

    if _is_eth_tx(txid):
        data = await eth_get_tx(txid)
        if "error" in data:
            await message.answer(f"❌ {data['error']}")
            return
        text = (
            f"Ξ *Транзакция Ethereum*\n\n"
            f"🔑 Hash: `{data['txhash']}`\n"
            f"📤 От: `{data['from']}`\n"
            f"📥 Кому: `{data['to']}`\n"
            f"💰 Сумма: `{data['value_eth']} ETH`\n"
            f"⛽ Газ: `{data['gas_price_gwei']} Gwei`\n"
            f"💸 Комиссия: `{data['fee_eth']} ETH`\n"
            f"📦 Блок: `{data['block']}`\n"
            f"✅ Статус: {data['status']}\n\n"
            f"🔗 [Etherscan](https://etherscan.io/tx/{txid})"
        )
    else:
        data = await btc_get_tx(txid)
        if "error" in data:
            await message.answer(f"❌ {data['error']}")
            return
        status = "✅ Подтверждена" if data["confirmed"] else "⏳ В мемпуле"
        text = (
            f"₿ *Транзакция Bitcoin*\n\n"
            f"🔑 TXID: `{data['txid']}`\n"
            f"📦 Блок: `{data['block']}`\n"
            f"💰 Сумма: `{data['total_btc']} BTC`\n"
            f"💸 Комиссия: `{data['fee_btc']} BTC`\n"
            f"📥 Входов: `{data['inputs']}`\n"
            f"📤 Выходов: `{data['outputs']}`\n"
            f"✅ Статус: {status}\n\n"
            f"🔗 [Blockstream](https://blockstream.info/tx/{txid})"
        )

    await message.answer(text, parse_mode="Markdown", disable_web_page_preview=True)


# ─── /history ──────────────────────────────

@router.message(Command("history"))
async def cmd_history(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await fetch_history(message, args[1].strip())
    else:
        await message.answer(
            "📜 *История транзакций*\n\n"
            "Введите адрес кошелька для просмотра последних 10 транзакций:\n\n"
            "_Поддерживаются BTC и ETH адреса_",
            parse_mode="Markdown"
        )
        await state.set_state(TxState.waiting_history)


@router.message(TxState.waiting_history)
async def process_history_address(message: types.Message, state: FSMContext):
    await state.clear()
    await fetch_history(message, message.text.strip())


async def fetch_history(message: types.Message, address: str):
    chain = detect_chain(address)
    await message.answer("📜 Загружаю историю...")

    if chain == "btc":
        txs = await btc_get_history(address, limit=10)
        if not txs:
            await message.answer("❌ Нет транзакций или адрес не найден")
            return
        lines = [f"₿ *История транзакций BTC*\n`{address[:20]}...`\n"]
        for i, tx in enumerate(txs, 1):
            status = "✅" if tx["confirmed"] else "⏳"
            lines.append(
                f"{i}. {status} `{tx['txid']}`\n"
                f"   💰 `{tx['total_btc']} BTC` | Блок: `{tx['block']}`\n"
                f"   🔗 [tx](https://blockstream.info/tx/{tx['full_txid']})"
            )
        await message.answer("\n".join(lines), parse_mode="Markdown", disable_web_page_preview=True)

    elif chain == "eth":
        txs = await eth_get_history(address, limit=10)
        if not txs:
            await message.answer("❌ Нет транзакций или адрес не найден")
            return
        lines = [f"Ξ *История транзакций ETH*\n`{address[:20]}...`\n"]
        for i, tx in enumerate(txs, 1):
            lines.append(
                f"{i}. {tx['status']} `{tx['txhash']}`\n"
                f"   💰 `{tx['value_eth']} ETH` | Блок: `{tx['block']}`\n"
                f"   🔗 [tx](https://etherscan.io/tx/{tx['full_hash']})"
            )
        await message.answer("\n".join(lines), parse_mode="Markdown", disable_web_page_preview=True)
    else:
        await message.answer(
            "❓ Не удалось определить сеть.\n\n"
            "Форматы адресов:\n"
            "• BTC: начинается с `1`, `3` или `bc1`\n"
            "• ETH: начинается с `0x`, длина 42 символа",
            parse_mode="Markdown"
        )
