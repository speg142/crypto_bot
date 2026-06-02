# services/blockchain.py — работа с BTC и ETH API

import time
import aiohttp
from web3 import AsyncWeb3
from config import BTC_API_BASE, ETH_RPC_URL, ETHERSCAN_API_KEY, COINGECKO_API


# ─────────────────────────────────────────
#  BITCOIN (через blockstream.info)
# ─────────────────────────────────────────

async def btc_get_balance(address: str) -> dict:
    """Возвращает баланс BTC-адреса в сатоши и BTC."""
    url = f"{BTC_API_BASE}/address/{address}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return {"error": "Адрес не найден или ошибка API"}
            data = await resp.json()
    
    funded = data["chain_stats"]["funded_txo_sum"]
    spent  = data["chain_stats"]["spent_txo_sum"]
    balance_sat = funded - spent
    balance_btc = balance_sat / 1e8
    tx_count = data["chain_stats"]["tx_count"]
    return {
        "address": address,
        "balance_sat": balance_sat,
        "balance_btc": round(balance_btc, 8),
        "tx_count": tx_count,
    }


async def btc_get_tx(txid: str) -> dict:
    """Информация о транзакции по txid."""
    url = f"{BTC_API_BASE}/tx/{txid}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return {"error": "Транзакция не найдена"}
            data = await resp.json()

    total_out = sum(o["value"] for o in data["vout"]) / 1e8
    fee = data.get("fee", 0) / 1e8
    confirmed = data["status"]["confirmed"]
    block = data["status"].get("block_height", "mempool")

    return {
        "txid": txid[:16] + "...",
        "confirmed": confirmed,
        "block": block,
        "total_btc": round(total_out, 8),
        "fee_btc": round(fee, 8),
        "inputs": len(data["vin"]),
        "outputs": len(data["vout"]),
    }


async def btc_get_history(address: str, limit: int = 10) -> list:
    """Последние транзакции адреса."""
    url = f"{BTC_API_BASE}/address/{address}/txs"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()

    result = []
    for tx in data[:limit]:
        total_out = sum(o["value"] for o in tx["vout"]) / 1e8
        result.append({
            "txid": tx["txid"][:16] + "...",
            "full_txid": tx["txid"],
            "confirmed": tx["status"]["confirmed"],
            "block": tx["status"].get("block_height", "mempool"),
            "total_btc": round(total_out, 8),
        })
    return result


async def btc_get_mempool_txs(min_value_btc: float = 100) -> list:
    """Крупные транзакции в мемпуле (киты)."""
    url = f"{BTC_API_BASE}/mempool/txs"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()

    whales = []
    for tx in data:
        total = sum(o["value"] for o in tx["vout"]) / 1e8
        if total >= min_value_btc:
            whales.append({
                "txid": tx["txid"],
                "btc": round(total, 2),
            })
    return sorted(whales, key=lambda x: x["btc"], reverse=True)[:10]


async def btc_get_whales_by_time(minutes: int, min_value_btc: float = 100) -> list:
    """Крупные BTC транзакции за последние N минут через подтверждённые блоки."""
    since_ts = int(time.time()) - minutes * 60
    result = []

    async with aiohttp.ClientSession() as session:
        # Получаем последние блоки
        async with session.get(f"{BTC_API_BASE}/blocks") as resp:
            if resp.status != 200:
                return []
            blocks = await resp.json()

        for block in blocks:
            if block["timestamp"] < since_ts:
                break
            block_hash = block["id"]
            async with session.get(f"{BTC_API_BASE}/block/{block_hash}/txs") as resp:
                if resp.status != 200:
                    continue
                txs = await resp.json()
            for tx in txs:
                total = sum(o["value"] for o in tx["vout"]) / 1e8
                if total >= min_value_btc:
                    result.append({
                        "txid": tx["txid"],
                        "btc": round(total, 2),
                        "block": block["height"],
                        "time": block["timestamp"],
                    })

    return sorted(result, key=lambda x: x["btc"], reverse=True)[:10]


# ─────────────────────────────────────────
#  ETHEREUM (через web3.py + Etherscan)
# ─────────────────────────────────────────

def get_w3():
    return AsyncWeb3(AsyncWeb3.AsyncHTTPProvider(ETH_RPC_URL))


async def eth_get_balance(address: str) -> dict:
    """Баланс ETH-адреса."""
    w3 = get_w3()
    try:
        checksum = AsyncWeb3.to_checksum_address(address)
        balance_wei = await w3.eth.get_balance(checksum)
        balance_eth = w3.from_wei(balance_wei, "ether")
        return {
            "address": address,
            "balance_eth": round(float(balance_eth), 6),
            "balance_wei": balance_wei,
        }
    except Exception as e:
        return {"error": str(e)}


async def eth_get_tx(txhash: str) -> dict:
    """Информация об ETH транзакции."""
    w3 = get_w3()
    try:
        tx = await w3.eth.get_transaction(txhash)
        receipt = await w3.eth.get_transaction_receipt(txhash)
        value_eth = float(w3.from_wei(tx["value"], "ether"))
        gas_used = receipt["gasUsed"]
        gas_price = float(w3.from_wei(tx["gasPrice"], "gwei"))
        fee_eth = float(w3.from_wei(gas_used * tx["gasPrice"], "ether"))
        return {
            "txhash": txhash[:16] + "...",
            "from": tx["from"],
            "to": tx["to"],
            "value_eth": round(value_eth, 6),
            "gas_price_gwei": round(gas_price, 2),
            "fee_eth": round(fee_eth, 6),
            "block": tx["blockNumber"],
            "status": "✅ Успешно" if receipt["status"] == 1 else "❌ Ошибка",
        }
    except Exception as e:
        return {"error": str(e)}


async def eth_get_history(address: str, limit: int = 10) -> list:
    """История транзакций через Etherscan API."""
    url = (
        f"https://api.etherscan.io/api?module=account&action=txlist"
        f"&address={address}&startblock=0&endblock=99999999"
        f"&page=1&offset={limit}&sort=desc&apikey={ETHERSCAN_API_KEY}"
    )
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            data = await resp.json()

    if data["status"] != "1":
        return []

    result = []
    w3 = get_w3()
    for tx in data["result"][:limit]:
        value_eth = float(w3.from_wei(int(tx["value"]), "ether"))
        result.append({
            "txhash": tx["hash"][:16] + "...",
            "full_hash": tx["hash"],
            "from": tx["from"],
            "to": tx["to"],
            "value_eth": round(value_eth, 6),
            "block": tx["blockNumber"],
            "status": "✅" if tx["txreceipt_status"] == "1" else "❌",
        })
    return result


async def eth_get_gas() -> dict:
    """Текущая цена газа."""
    w3 = get_w3()
    try:
        gas_price = await w3.eth.gas_price
        gwei = float(w3.from_wei(gas_price, "gwei"))
        return {
            "gwei": round(gwei, 2),
            "slow": round(gwei * 0.8, 2),
            "standard": round(gwei, 2),
            "fast": round(gwei * 1.2, 2),
        }
    except Exception as e:
        return {"error": str(e)}


async def eth_get_whale_txs(min_eth: float = 1000) -> list:
    """Крупные транзакции в последнем блоке (киты)."""
    w3 = get_w3()
    try:
        block = await w3.eth.get_block("latest", full_transactions=True)
        whales = []
        for tx in block["transactions"]:
            value = float(w3.from_wei(tx["value"], "ether"))
            if value >= min_eth:
                whales.append({
                    "txhash": tx["hash"].hex(),
                    "from": tx["from"],
                    "to": tx["to"],
                    "eth": round(value, 2),
                })
        return sorted(whales, key=lambda x: x["eth"], reverse=True)[:10]
    except Exception as e:
        return []


async def eth_get_whales_by_time(minutes: int, min_eth: float = 1000) -> list:
    """Крупные ETH транзакции за последние N минут — сканирует блоки назад."""
    since_ts = int(time.time()) - minutes * 60
    w3 = get_w3()
    try:
        latest = await w3.eth.block_number
        result = []
        # Ethereum ~12 сек/блок, берём с запасом
        max_blocks = max(1, (minutes * 60) // 12 + 5)

        for block_num in range(latest, max(0, latest - max_blocks), -1):
            block = await w3.eth.get_block(block_num, full_transactions=True)
            if block["timestamp"] < since_ts:
                break
            for tx in block["transactions"]:
                value = float(w3.from_wei(tx["value"], "ether"))
                if value >= min_eth:
                    result.append({
                        "txhash": tx["hash"].hex(),
                        "from": tx["from"],
                        "to": tx["to"],
                        "eth": round(value, 2),
                        "block": block_num,
                        "time": block["timestamp"],
                    })

        return sorted(result, key=lambda x: x["eth"], reverse=True)[:10]
    except Exception:
        return []


# ─────────────────────────────────────────
#  TON (через toncenter.com API v2)
# ─────────────────────────────────────────

def _ton_headers() -> dict:
    from config import TON_API_KEY
    if TON_API_KEY and TON_API_KEY != "YOUR_TONCENTER_API_KEY":
        return {"X-API-Key": TON_API_KEY}
    return {}  # Без ключа — работает, но лимит 1 req/сек


async def ton_get_balance(address: str) -> dict:
    """Баланс TON-адреса."""
    from config import TON_API_BASE
    # Пробуем основной эндпоинт
    url = f"{TON_API_BASE}/getAddressInformation?address={address}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=_ton_headers()) as resp:
                if resp.status == 403:
                    # Пробуем публичный эндпоинт без ключа
                    async with session.get(
                        f"https://toncenter.com/api/v2/getAddressInformation?address={address}"
                    ) as resp2:
                        if resp2.status != 200:
                            return {"error": f"Ошибка API (код {resp2.status}). Проверьте TON_API_KEY в config.py"}
                        data = await resp2.json()
                elif resp.status == 400:
                    return {"error": "Неверный формат адреса TON"}
                elif resp.status != 200:
                    return {"error": f"Ошибка API (код {resp.status})"}
                else:
                    data = await resp.json()
    except Exception as e:
        return {"error": f"Ошибка соединения: {e}"}

    if not data.get("ok"):
        err = data.get("error", "Неизвестная ошибка")
        return {"error": f"API: {err}"}

    result = data["result"]
    balance_nano = int(result.get("balance", 0))
    balance_ton = balance_nano / 1e9
    state = result.get("state", "unknown")

    return {
        "address": address,
        "balance_ton": round(balance_ton, 4),
        "balance_nano": balance_nano,
        "state": state,
    }


async def ton_get_tx(tx_hash: str) -> dict:
    """Информация о TON транзакции по хэшу."""
    from config import TON_API_BASE
    # TON использует lt (logical time) + hash, ищем через getTransactions
    # Для одиночного хэша используем tryLocateResultTx
    url = f"{TON_API_BASE}/tryLocateResultTx?hash={tx_hash}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=_ton_headers()) as resp:
            if resp.status != 200:
                return {"error": "Транзакция не найдена"}
            data = await resp.json()

    if not data.get("ok"):
        return {"error": "Транзакция не найдена. Проверьте хэш."}

    tx = data["result"]
    in_msg = tx.get("in_msg", {})
    value_nano = int(in_msg.get("value", 0))
    value_ton = round(value_nano / 1e9, 4)
    fee_nano = int(tx.get("fee", 0))
    fee_ton = round(fee_nano / 1e9, 6)

    return {
        "hash": tx_hash[:16] + "...",
        "full_hash": tx_hash,
        "from": in_msg.get("source", "N/A"),
        "to": in_msg.get("destination", "N/A"),
        "value_ton": value_ton,
        "fee_ton": fee_ton,
        "lt": tx.get("transaction_id", {}).get("lt", "N/A"),
    }


async def ton_get_history(address: str, limit: int = 10) -> list:
    """История транзакций TON-адреса."""
    from config import TON_API_BASE
    url = f"{TON_API_BASE}/getTransactions?address={address}&limit={limit}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=_ton_headers()) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()

    if not data.get("ok"):
        return []

    result = []
    for tx in data["result"][:limit]:
        in_msg = tx.get("in_msg", {})
        value_nano = int(in_msg.get("value", 0))
        value_ton = round(value_nano / 1e9, 4)
        tx_hash = tx.get("transaction_id", {}).get("hash", "")
        result.append({
            "hash": tx_hash[:16] + "..." if tx_hash else "N/A",
            "full_hash": tx_hash,
            "from": in_msg.get("source", "N/A"),
            "to": in_msg.get("destination", "N/A"),
            "value_ton": value_ton,
            "lt": tx.get("transaction_id", {}).get("lt", "N/A"),
        })
    return result


async def ton_get_whales_by_time(minutes: int, min_ton: float = 100000) -> list:
    """
    Крупные TON транзакции за последние N минут.
    Сканирует последние блоки через getMasterchainBlockSignatures.
    """
    import time as _time
    from config import TON_API_BASE
    since_ts = int(_time.time()) - minutes * 60
    result = []

    async with aiohttp.ClientSession() as session:
        # Получаем последний мастерблок
        async with session.get(
            f"{TON_API_BASE}/getMasterchainInfo",
            headers=_ton_headers()
        ) as resp:
            if resp.status != 200:
                return []
            info = await resp.json()

        if not info.get("ok"):
            return []

        last_seqno = info["result"]["last"]["seqno"]

        # Сканируем блоки назад (~5 сек/блок в TON)
        max_blocks = max(1, (minutes * 60) // 5 + 5)

        for seqno in range(last_seqno, max(0, last_seqno - max_blocks), -1):
            # Получаем транзакции блока
            async with session.get(
                f"{TON_API_BASE}/getBlockTransactions?workchain=-1&shard=-9223372036854775808&seqno={seqno}&count=100",
                headers=_ton_headers()
            ) as resp:
                if resp.status != 200:
                    continue
                block_data = await resp.json()

            if not block_data.get("ok"):
                continue

            for tx_info in block_data["result"].get("transactions", []):
                addr = tx_info.get("account", "")
                lt = tx_info.get("lt", "")
                hash_ = tx_info.get("hash", "")

                # Получаем детали транзакции
                async with session.get(
                    f"{TON_API_BASE}/getTransactions?address={addr}&lt={lt}&hash={hash_}&limit=1",
                    headers=_ton_headers()
                ) as resp2:
                    if resp2.status != 200:
                        continue
                    tx_detail = await resp2.json()

                if not tx_detail.get("ok") or not tx_detail["result"]:
                    continue

                tx = tx_detail["result"][0]
                utime = tx.get("utime", 0)
                if utime < since_ts:
                    return sorted(result, key=lambda x: x["ton"], reverse=True)[:10]

                in_msg = tx.get("in_msg", {})
                value_nano = int(in_msg.get("value", 0))
                value_ton = value_nano / 1e9

                if value_ton >= min_ton:
                    result.append({
                        "hash": hash_,
                        "from": in_msg.get("source", "N/A"),
                        "to": in_msg.get("destination", "N/A"),
                        "ton": round(value_ton, 2),
                    })

    return sorted(result, key=lambda x: x["ton"], reverse=True)[:10]


# ─────────────────────────────────────────
#  ЦЕНЫ
# ─────────────────────────────────────────

async def get_prices() -> dict:
    """Текущие цены BTC, ETH и TON в USD через CoinGecko."""
    url = f"{COINGECKO_API}/simple/price?ids=bitcoin,ethereum,the-open-network&vs_currencies=usd&include_24hr_change=true"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return {"error": "Ошибка получения цен"}
            data = await resp.json()
    return {
        "btc_usd": data["bitcoin"]["usd"],
        "btc_change": round(data["bitcoin"]["usd_24h_change"], 2),
        "eth_usd": data["ethereum"]["usd"],
        "eth_change": round(data["ethereum"]["usd_24h_change"], 2),
        "ton_usd": data["the-open-network"]["usd"],
        "ton_change": round(data["the-open-network"]["usd_24h_change"], 2),
    }
