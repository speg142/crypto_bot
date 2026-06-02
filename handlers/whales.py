# handlers/whales.py

import datetime
from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.blockchain import (
    btc_get_mempool_txs, eth_get_whale_txs,
    btc_get_whales_by_time, eth_get_whales_by_time,
    ton_get_whales_by_time
)
from config import WHALE_BTC_THRESHOLD, WHALE_ETH_THRESHOLD, WHALE_TON_THRESHOLD

router = Router()


class WhaleState(StatesGroup):
    waiting_for_time = State()


@router.message(Command("whales"))
async def cmd_whales(message: types.Message, state: FSMContext):
    text = (
        "🐋 *Мониторинг китов*\n\n"
        "За какой период искать крупные транзакции?\n\n"
        "Введи количество минут, например:\n"
        "`15` — за последние 15 минут\n"
        "`60` — за последний час\n"
        "`360` — за последние 6 часов\n\n"
        "Или введи `0` чтобы посмотреть текущий мемпул/последний блок\n\n"
        f"_Пороги: BTC >{WHALE_BTC_THRESHOLD}, ETH >{WHALE_ETH_THRESHOLD}, TON >{WHALE_TON_THRESHOLD:,}_"
    )
    await message.answer(text, parse_mode="Markdown")
    await state.set_state(WhaleState.waiting_for_time)


@router.message(WhaleState.waiting_for_time)
async def process_whale_time(message: types.Message, state: FSMContext):
    await state.clear()

    # Валидация ввода
    try:
        minutes = int(message.text.strip())
        if minutes < 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Введи целое число минут, например: `30`", parse_mode="Markdown")
        return

    if minutes == 0:
        await message.answer(f"🔍 Ищу в мемпуле/последнем блоке (>{WHALE_BTC_THRESHOLD} BTC / >{WHALE_ETH_THRESHOLD} ETH)...")
        btc_whales = await btc_get_mempool_txs(min_value_btc=WHALE_BTC_THRESHOLD)
        eth_whales = await eth_get_whale_txs(min_eth=WHALE_ETH_THRESHOLD)
        ton_whales = []
        period_label = "мемпул / последний блок"
    else:
        if minutes > 360:
            await message.answer("⚠️ Максимум 360 минут (6 часов) — иначе запрос займёт слишком долго.")
            return

        label = f"{minutes} мин" if minutes < 60 else f"{minutes // 60} ч {minutes % 60} мин".rstrip(" мин0")
        await message.answer(f"🔍 Сканирую блоки за последние *{label}* (>{WHALE_BTC_THRESHOLD} BTC / >{WHALE_ETH_THRESHOLD} ETH / >{WHALE_TON_THRESHOLD:,} TON)...\n⏳ Это может занять 10-30 секунд", parse_mode="Markdown")

        btc_whales = await btc_get_whales_by_time(minutes, min_value_btc=WHALE_BTC_THRESHOLD)
        eth_whales = await eth_get_whales_by_time(minutes, min_eth=WHALE_ETH_THRESHOLD)
        ton_whales = await ton_get_whales_by_time(minutes, min_ton=WHALE_TON_THRESHOLD)
        period_label = label

    # Формируем ответ
    lines = [f"🐋 *Киты за: {period_label}*\n"]

    # BTC
    if btc_whales:
        lines.append(f"₿ *Bitcoin (>{WHALE_BTC_THRESHOLD} BTC):*")
        for tx in btc_whales[:5]:
            block_info = f"блок `{tx.get('block', '?')}`" if 'block' in tx else "мемпул"
            lines.append(
                f"  💰 `{tx['btc']} BTC` | {block_info}\n"
                f"  🔗 [посмотреть](https://blockstream.info/tx/{tx['txid']})"
            )
    else:
        lines.append(f"₿ Нет BTC транзакций >{WHALE_BTC_THRESHOLD} BTC за этот период")

    lines.append("")

    # ETH
    if eth_whales:
        lines.append(f"Ξ *Ethereum (>{WHALE_ETH_THRESHOLD} ETH):*")
        for tx in eth_whales[:5]:
            block_info = f"блок `{tx.get('block', '?')}`" if 'block' in tx else "текущий блок"
            lines.append(
                f"  💰 `{tx['eth']} ETH` | {block_info}\n"
                f"  📤 `{tx['from'][:12]}...`\n"
                f"  🔗 [посмотреть](https://etherscan.io/tx/{tx['txhash']})"
            )
    else:
        lines.append(f"Ξ Нет ETH транзакций >{WHALE_ETH_THRESHOLD} ETH за этот период")

    lines.append("")

    # TON
    if ton_whales:
        lines.append(f"💎 *TON (>{WHALE_TON_THRESHOLD:,} TON):*")
        for tx in ton_whales[:5]:
            lines.append(
                f"  💰 `{tx['ton']:,} TON`\n"
                f"  📤 `{str(tx['from'])[:12]}...`\n"
                f"  🔗 [посмотреть](https://tonviewer.com/transaction/{tx['hash']})"
            )
    elif minutes > 0:
        lines.append(f"💎 Нет TON транзакций >{WHALE_TON_THRESHOLD:,} TON за этот период")

    lines.append(f"\n_Пороги настраиваются в config.py_")

    await message.answer("\n".join(lines), parse_mode="Markdown", disable_web_page_preview=True)
