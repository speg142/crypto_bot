# handlers/alerts.py — отслеживание кошельков + алерты

import asyncio
from aiogram import Router, Bot, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.storage import add_watch, remove_watch, get_watched, get_all_watched, detect_chain
from services.blockchain import btc_get_history, eth_get_history, ton_get_history
from config import BOT_TOKEN, ALERT_INTERVAL

router = Router()

_last_known: dict = {}


class WatchState(StatesGroup):
    waiting_watch_address   = State()
    waiting_unwatch_address = State()


# ─── /watch ────────────────────────────────

@router.message(Command("watch"))
async def cmd_watch(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await process_add_watch(message, args[1].strip())
    else:
        await message.answer(
            "👁 *Слежка за кошельком*\n\n"
            "Введите адрес кошелька за которым хотите следить:\n\n"
            "_Поддерживаются BTC и ETH адреса.\n"
            "Вы получите уведомление при каждой новой транзакции._",
            parse_mode="Markdown"
        )
        await state.set_state(WatchState.waiting_watch_address)


@router.message(WatchState.waiting_watch_address)
async def process_watch_input(message: types.Message, state: FSMContext):
    await state.clear()
    await process_add_watch(message, message.text.strip())


async def process_add_watch(message: types.Message, address: str):
    chain = detect_chain(address)
    if chain == "unknown":
        await message.answer(
            "❓ Неизвестный формат адреса.\n\n"
            "Форматы адресов:\n"
            "• BTC: начинается с `1`, `3` или `bc1`\n"
            "• ETH: начинается с `0x`, длина 42 символа",
            parse_mode="Markdown"
        )
        return
    add_watch(message.from_user.id, address, chain)
    chain_name = "Bitcoin" if chain == "btc" else "Ethereum"
    explorer = (
        f"https://blockstream.info/address/{address}"
        if chain == "btc"
        else f"https://etherscan.io/address/{address}"
    )
    await message.answer(
        f"✅ *Слежка включена!*\n\n"
        f"🔗 Сеть: *{chain_name}*\n"
        f"📍 Адрес: `{address}`\n\n"
        f"Вы получите уведомление при новых транзакциях.\n"
        f"🔗 [Открыть в обозревателе]({explorer})\n\n"
        f"_Список отслеживаемых: /watched\n"
        f"Отключить: /unwatch_",
        parse_mode="Markdown",
        disable_web_page_preview=True,
    )


# ─── /unwatch ──────────────────────────────

@router.message(Command("unwatch"))
async def cmd_unwatch(message: types.Message, state: FSMContext):
    args = message.text.split()
    if len(args) >= 2:
        await process_remove_watch(message, args[1].strip())
    else:
        # Показываем список чтобы было удобнее выбрать
        watched = get_watched(message.from_user.id)
        btc_list = watched.get("btc", [])
        eth_list = watched.get("eth", [])

        if not btc_list and not eth_list:
            await message.answer("📭 У вас нет отслеживаемых адресов.")
            return

        lines = ["🗑 *Удаление слежки*\n\nВведите адрес который хотите удалить:\n"]
        if btc_list:
            lines.append("₿ *Bitcoin:*")
            for addr in btc_list:
                lines.append(f"  • `{addr}`")
        if eth_list:
            lines.append("\nΞ *Ethereum:*")
            for addr in eth_list:
                lines.append(f"  • `{addr}`")

        await message.answer("\n".join(lines), parse_mode="Markdown")
        await state.set_state(WatchState.waiting_unwatch_address)


@router.message(WatchState.waiting_unwatch_address)
async def process_unwatch_input(message: types.Message, state: FSMContext):
    await state.clear()
    await process_remove_watch(message, message.text.strip())


async def process_remove_watch(message: types.Message, address: str):
    remove_watch(message.from_user.id, address)
    await message.answer(
        f"✅ Адрес удалён из отслеживания:\n`{address}`",
        parse_mode="Markdown"
    )


# ─── /watched ──────────────────────────────

@router.message(Command("watched"))
async def cmd_watched(message: types.Message):
    watched = get_watched(message.from_user.id)
    btc_list = watched.get("btc", [])
    eth_list = watched.get("eth", [])

    if not btc_list and not eth_list:
        await message.answer(
            "📭 *Нет отслеживаемых адресов*\n\n"
            "Добавить адрес: /watch",
            parse_mode="Markdown"
        )
        return

    lines = ["👁 *Отслеживаемые адреса:*\n"]
    if btc_list:
        lines.append("₿ *Bitcoin:*")
        for addr in btc_list:
            lines.append(f"  • `{addr}`")
    if eth_list:
        lines.append("\nΞ *Ethereum:*")
        for addr in eth_list:
            lines.append(f"  • `{addr}`")
    ton_list = watched.get("ton", [])
    if ton_list:
        lines.append("\n💎 *TON:*")
        for addr in ton_list:
            lines.append(f"  • `{addr}`")

    total = len(btc_list) + len(eth_list)
    lines.append(f"\n_Всего: {total} адрес(ов)_")
    lines.append("_Удалить: /unwatch_")
    await message.answer("\n".join(lines), parse_mode="Markdown")


# ─────────────────────────────────────────
#  Фоновый мониторинг
# ─────────────────────────────────────────

async def monitor_loop():
    bot = Bot(token=BOT_TOKEN)
    while True:
        try:
            all_watched = get_all_watched()
            for user_id, chains in all_watched.items():
                for address in chains.get("btc", []):
                    txs = await btc_get_history(address, limit=3)
                    if not txs:
                        continue
                    latest_txid = txs[0]["full_txid"]
                    key = f"btc:{address}"
                    if key not in _last_known:
                        _last_known[key] = latest_txid
                        continue
                    if _last_known[key] != latest_txid:
                        _last_known[key] = latest_txid
                        tx = txs[0]
                        await bot.send_message(
                            user_id,
                            f"🔔 *Новая BTC транзакция!*\n\n"
                            f"📍 Адрес: `{address[:20]}...`\n"
                            f"💰 Сумма: `{tx['total_btc']} BTC`\n"
                            f"✅ Статус: {'подтверждена' if tx['confirmed'] else 'в мемпуле'}\n"
                            f"🔗 [Открыть](https://blockstream.info/tx/{tx['full_txid']})",
                            parse_mode="Markdown",
                            disable_web_page_preview=True,
                        )

                for address in chains.get("eth", []):
                    txs = await eth_get_history(address, limit=3)
                    if not txs:
                        continue
                    latest_hash = txs[0]["full_hash"]
                    key = f"eth:{address}"
                    if key not in _last_known:
                        _last_known[key] = latest_hash
                        continue
                    if _last_known[key] != latest_hash:
                        _last_known[key] = latest_hash
                        tx = txs[0]
                        await bot.send_message(
                            user_id,
                            f"🔔 *Новая ETH транзакция!*\n\n"
                            f"📍 Адрес: `{address[:20]}...`\n"
                            f"💰 Сумма: `{tx['value_eth']} ETH`\n"
                            f"✅ Статус: {tx['status']}\n"
                            f"🔗 [Открыть](https://etherscan.io/tx/{tx['full_hash']})",
                            parse_mode="Markdown",
                            disable_web_page_preview=True,
                        )

                # TON
                for address in chains.get("ton", []):
                    txs = await ton_get_history(address, limit=3)
                    if not txs:
                        continue
                    latest_hash = txs[0]["full_hash"]
                    key = f"ton:{address}"
                    if key not in _last_known:
                        _last_known[key] = latest_hash
                        continue
                    if _last_known[key] != latest_hash:
                        _last_known[key] = latest_hash
                        tx = txs[0]
                        await bot.send_message(
                            user_id,
                            f"🔔 *Новая TON транзакция!*\n\n"
                            f"📍 Адрес: `{address[:20]}...`\n"
                            f"💰 Сумма: `{tx['value_ton']} TON`\n"
                            f"📤 От: `{str(tx['from'])[:16]}...`\n"
                            f"🔗 [Открыть](https://tonviewer.com/transaction/{tx['full_hash']})",
                            parse_mode="Markdown",
                            disable_web_page_preview=True,
                        )
        except Exception as e:
            print(f"[Monitor Error] {e}")

        await asyncio.sleep(ALERT_INTERVAL)
