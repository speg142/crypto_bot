# config.py — настройки бота

BOT_TOKEN = "8625786043:AAH2dDJwzXssUBUkIcGCiBTOrVodneLmYgA"  # @BotFather

# --- Bitcoin ---
# Бесплатный API, ключ не нужен
BTC_API_BASE = "https://blockstream.info/api"

# --- Ethereum ---
# Получить бесплатно: https://www.infura.io или https://www.alchemy.com
ETH_RPC_URL = "https://mainnet.infura.io/v3/1320028e83904a8fbca08b73755ae0e4"
ETHERSCAN_API_KEY = "1320028e83904a8fbca08b73755ae0e4"  # https://etherscan.io/apis

# --- TON ---
# Получить ключ: https://toncenter.com → API Keys
# Бесплатный план: 1 запрос/сек, платный: 10 запросов/сек
TON_API_KEY = "a6255d7f4036e96f58dc7f74faf3100f38841ef1476013c22605fd2bdb47923a"
TON_API_BASE = "https://toncenter.com/api/v2"

# --- Мониторинг китов ---
WHALE_BTC_THRESHOLD = 100    # > 100 BTC
WHALE_ETH_THRESHOLD = 1000   # > 1000 ETH
WHALE_TON_THRESHOLD = 100000 # > 100,000 TON

# Интервал проверки алертов (секунды)
ALERT_INTERVAL = 60

# --- Цены ---
COINGECKO_API = "https://api.coingecko.com/api/v3"
