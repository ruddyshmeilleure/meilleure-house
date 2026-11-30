import time
import ssl
import wifi
import socketpool
import adafruit_requests
import board
import busio
import digitalio
import pwmio
import displayio
import terminalio
import adafruit_displayio_ssd1306
from adafruit_display_text import label

# ==========================================
# 1. 사용자 설정 영역 (와이파이 & 관심종목 & 목표가)
# ==========================================
WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# target: 목표가 설정 (도달 시 부저 알림, 알림이 필요 없으면 None 입력)
WATCHLIST = [
    {"symbol": "005930.KS", "name": "SAMSUNG",  "target": 80000},   # 삼성전자
    {"symbol": "000660.KS", "name": "SK HYNIX", "target": 220000},  # SK하이닉스
    {"symbol": "NVDA",      "name": "NVIDIA",   "target": 150.0},   # 엔비디아
    {"symbol": "AAPL",      "name": "APPLE",    "target": 240.0},   # 애플
    {"symbol": "TSLA",      "name": "TESLA",    "target": None},    # 테슬라 (알림 없음)
]

REFRESH_INTERVAL = 20  # 시세 새로고침 주기 (초)
AUTO_SLIDE_SEC = 5     # 자동 화면 전환 주기 (초)

# ==========================================
# 2. OLED, 버튼 2개, 피에조 부저 초기화
# ==========================================
displayio.release_displays()
i2c = busio.I2C(scl=board.GP5, sda=board.GP4)
display_bus = displayio.I2CDisplay(i2c, device_address=0x3C)
display = adafruit_displayio_ssd1306.SSD1306(display_bus, width=128, height=64)

# 이전/다음 버튼 설정 (GP14, GP15)
btn_prev = digitalio.DigitalInOut(board.GP14)
btn_prev.direction = digitalio.Direction.INPUT
btn_prev.pull = digitalio.Pull.UP

btn_next = digitalio.DigitalInOut(board.GP15)
btn_next.direction = digitalio.Direction.INPUT
btn_next.pull = digitalio.Pull.UP

last_prev_state = True
last_next_state = True

# 수동 피에조 부저 설정 (GP16)
buzzer = pwmio.PWMOut(board.GP16, duty_cycle=0, frequency=1000, variable_frequency=True)

def play_alert_beep():
    """목표가 도달 시 경쾌한 2단 알림음 재생"""
    for freq in (1047, 1319):  # 도(C6) -> 미(E6)
        buzzer.frequency = freq
        buzzer.duty_cycle = 32768  # 50% 볼륨
        time.sleep(0.12)
        buzzer.duty_cycle = 0
        time.sleep(0.05)

# 화면 UI 구성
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
# 3. Wi-Fi 연결 및 시세 조회 함수
# ==========================================
wifi.radio.connect(WIFI_SSID, WIFI_PASSWORD)
pool = socketpool.SocketPool(wifi.radio)
requests = adafruit_requests.Session(pool, ssl.create_default_context())

HEADERS = {"User-Agent": "Mozilla/5.0 (RaspberryPi PicoW StockTicker)"}

def fetch_stock_price(symbol):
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

        return {"price": curr_price, "diff": diff, "pct": pct, "currency": currency, "ok": True}
    except Exception as e:
        print("Fetch error:", symbol, e)
        return {"ok": False}

def render_screen(idx, cache, alerted_set):
    target_item = WATCHLIST[idx]
    sym = target_item["symbol"]
    market_tag = "KRX" if sym.endswith((".KS", ".KQ")) else "US"
    alert_badge = " [ALERT!]" if sym in alerted_set else ""

    market_label.text = f"[{market_tag}] {sym}{alert_badge}"
    name_label.text = f"{target_item['name']} ({idx + 1}/{len(WATCHLIST)})"

    if sym in cache:
        info = cache[sym]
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

# ==========================================
# 4. 메인 루프: 버튼 수동 전환 + 자동 순환 + 목표가 알람
# ==========================================
stock_cache = {}
alerted_symbols = set()  # 이미 알람이 울린 종목 중복 알림 방지
last_fetch_time = 0
last_slide_time = 0
current_idx = 0

while True:
    now = time.monotonic()
    need_redraw = False

    # 1) 시세 주기적 업데이트 및 목표가 체크
    if now - last_fetch_time >= REFRESH_INTERVAL or not stock_cache:
        last_fetch_time = now
        for item in WATCHLIST:
            sym = item["symbol"]
            res = fetch_stock_price(sym)
            if res["ok"]:
                stock_cache[sym] = res
                target_price = item.get("target")

                # 목표가 이상 도달 시 부저 울림 (최초 1회)
                if target_price is not None and res["price"] >= target_price:
                    if sym not in alerted_symbols:
                        alerted_symbols.add(sym)
                        play_alert_beep()
        need_redraw = True

    # 2) 이전 버튼(GP14) 클릭 감지
    curr_prev = btn_prev.value
    if not curr_prev and last_prev_state:
        current_idx = (current_idx - 1) % len(WATCHLIST)
        last_slide_time = now
        need_redraw = True
    last_prev_state = curr_prev

    # 3) 다음 버튼(GP15) 클릭 감지
    curr_next = btn_next.value
    if not curr_next and last_next_state:
        current_idx = (current_idx + 1) % len(WATCHLIST)
        last_slide_time = now
        need_redraw = True
    last_next_state = curr_next

    # 4) 자동 슬라이드 전환
    if now - last_slide_time >= AUTO_SLIDE_SEC:
        last_slide_time = now
        current_idx = (current_idx + 1) % len(WATCHLIST)
        need_redraw = True

    if need_redraw:
        render_screen(current_idx, stock_cache, alerted_symbols)

    time.sleep(0.03)
