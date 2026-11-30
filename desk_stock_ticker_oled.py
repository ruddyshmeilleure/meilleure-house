import time
import ssl
import wifi
import socketpool
import adafruit_requests
import board
import busio
import displayio
import terminalio
import adafruit_displayio_ssd1306
from adafruit_display_text import label

# ==========================================
# 1. 사용자 설정 영역 (와이파이 & 보고 싶은 종목)
# ==========================================
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# 한국 주식은 종목코드 뒤에 .KS (코스피) 또는 .KQ (코스닥) 붙이기
WATCHLIST = [
    {"symbol": "005930.KS", "name": "SAMSUNG"},   # 삼성전자
    {"symbol": "000660.KS", "name": "SK HYNIX"},  # SK하이닉스
    {"symbol": "NVDA",      "name": "NVIDIA"},    # 엔비디아
    {"symbol": "AAPL",      "name": "APPLE"},     # 애플
    {"symbol": "TSLA",      "name": "TESLA"},     # 테슬라
]

REFRESH_INTERVAL = 15  # 시세 새로고침 주기 (초)
DISPLAY_DURATION = 4   # 화면당 종목 표시 시간 (초)

# ==========================================
# 2. OLED 디스플레이 초기화 (I2C: SDA=GP4, SCL=GP5)
# ==========================================
displayio.release_displays()
i2c = busio.I2C(scl=board.GP5, sda=board.GP4)
display_bus = displayio.I2CDisplay(i2c, device_address=0x3C)
display = adafruit_displayio_ssd1306.SSD1306(display_bus, width=128, height=64)

splash = displayio.Group()
display.root_group = splash

market_label = label.Label(terminalio.FONT, text="CONNECTING...", x=4, y=6)
name_label   = label.Label(terminalio.FONT, text="STOCK TICKER", x=4, y=22)
price_label  = label.Label(terminalio.FONT, text="---", x=4, y=40, scale=2)
change_label = label.Label(terminalio.FONT, text="Please wait", x=4, y=58)

splash.append(market_label)
splash.append(name_label)
splash.append(price_label)
splash.append(change_label)

# ==========================================
# 3. Wi-Fi 연결 및 HTTP 세션 생성
# ==========================================
print(f"Connecting to {WIFI_SSID}...")
wifi.radio.connect(WIFI_SSID, WIFI_PASSWORD)
print("Connected! IP:", wifi.radio.ipv4_address)

pool = socketpool.SocketPool(wifi.radio)
requests = adafruit_requests.Session(pool, ssl.create_default_context())

HEADERS = {
    "User-Agent": "Mozilla/5.0 (RaspberryPi PicoW StockTicker)"
}

def fetch_stock_price(symbol):
    """Yahoo Finance 차트 엔드포인트에서 현재가 및 전일 대비 등락률 조회"""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1m&range=1d"
    try:
        response = requests.get(url, headers=HEADERS, timeout=5)
        data = response.json()
        meta = data["chart"]["result"][0]["meta"]

        curr_price = meta["regularMarketPrice"]
        prev_close = meta["chartPreviousClose"]
        currency = meta.get("currency", "USD")

        diff = curr_price - prev_close
        pct = (diff / prev_close) * 100 if prev_close else 0.0

        return {
            "price": curr_price,
            "diff": diff,
            "pct": pct,
            "currency": currency,
            "ok": True
        }
    except Exception as e:
        print("Fetch error:", symbol, e)
        return {"ok": False}

# ==========================================
# 4. 메인 루프: 시세 갱신 및 화면 순환 출력
# ==========================================
stock_cache = {}
last_fetch_time = 0
current_idx = 0

while True:
    now = time.monotonic()

    # 일정 주기마다 전체 관심종목 시세 업데이트
    if now - last_fetch_time >= REFRESH_INTERVAL or not stock_cache:
        last_fetch_time = now
        for item in WATCHLIST:
            sym = item["symbol"]
            res = fetch_stock_price(sym)
            if res["ok"]:
                stock_cache[sym] = res

    # 현재 순서의 종목 화면에 표시
    target = WATCHLIST[current_idx]
    sym = target["symbol"]
    market_tag = "KRX" if sym.endswith((".KS", ".KQ")) else "US"

    market_label.text = f"[{market_tag}] {sym}"
    name_label.text = target["name"]

    if sym in stock_cache:
        info = stock_cache[sym]
        arrow = "+" if info["diff"] >= 0 else ""

        if info["currency"] == "KRW":
            price_label.text = f"{int(info['price']):,}W"
            change_label.text = f"{arrow}{int(info['diff']):,} ({arrow}{info['pct']:.2f}%)"
        else:
            price_label.text = f"${info['price']:,.2f}"
            change_label.text = f"{arrow}{info['diff']:.2f} ({arrow}{info['pct']:.2f}%)"
    else:
        price_label.text = "LOADING"
        change_label.text = "Fetching data..."

    current_idx = (current_idx + 1) % len(WATCHLIST)
    time.sleep(DISPLAY_DURATION)
