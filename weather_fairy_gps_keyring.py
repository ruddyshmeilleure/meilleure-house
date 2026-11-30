import time
import board
import busio
import displayio
import terminalio
import adafruit_gps
import adafruit_displayio_ssd1306
from adafruit_display_text import label

# 기존 디스플레이 버스 초기화
displayio.release_displays()

# 1. 초소형 OLED 디스플레이 설정 (I2C 통신: SDA=GP4, SCL=GP5)
i2c = busio.I2C(scl=board.GP5, sda=board.GP4)
display_bus = displayio.I2CDisplay(i2c, device_address=0x3C)
WIDTH = 128
HEIGHT = 64
display = adafruit_displayio_ssd1306.SSD1306(display_bus, width=WIDTH, height=HEIGHT)

# 2. 초소형 GPS 모듈 설정 (UART 통신: TX=GP0, RX=GP1)
uart = busio.UART(board.GP0, board.GP1, baudrate=9600, timeout=10)
gps = adafruit_gps.GPS(uart, debug=False)

# GPS 데이터 출력 주기 설정 (위치 및 시간 정보 1초마다 수신)
gps.send_command(b"PMTK314,0,1,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0")
gps.send_command(b"PMTK220,1000")

# 3. 화면 UI 그룹 생성
splash = displayio.Group()
display.root_group = splash

# 날씨요정 얼굴 애니메이션 프레임
FAIRY_FACES_SEARCHING = [
    "( o_o ) ?",
    "( -_- ) zZ",
    "( o_O ) !",
    "( ^_^ ) ~*",
]

FAIRY_FACES_ACTIVE = [
    "*( ^o^ )*",
    "*( ^-^ )*",
    "*( >_< )*",
    "*( ^o^ )*",
]

# 텍스트 라벨 배치
title_label = label.Label(terminalio.FONT, text="WEATHER FAIRY", x=24, y=6)
face_label = label.Label(terminalio.FONT, text=FAIRY_FACES_SEARCHING[0], x=32, y=24)
status_label = label.Label(terminalio.FONT, text="Finding GPS...", x=18, y=42)
coord_label = label.Label(terminalio.FONT, text="LAT:-- / LON:--", x=10, y=56)

splash.append(title_label)
splash.append(face_label)
splash.append(status_label)
splash.append(coord_label)

last_print = time.monotonic()
frame_idx = 0

print("Weather Fairy GPS Keyring Started!")

while True:
    gps.update()
    current = time.monotonic()

    # 0.5초마다 요정 표정 및 GPS 정보 갱신
    if current - last_print >= 0.5:
        last_print = current
        frame_idx = (frame_idx + 1) % 4

        if not gps.has_fix:
            # 실내이거나 아직 위성 신호를 잡는 중일 때
            face_label.text = FAIRY_FACES_SEARCHING[frame_idx]
            status_label.text = "Searching Sky..."
            coord_label.text = "Go near window!"
        else:
            # GPS 위성 연결 성공 시 한국 시간(KST = UTC+9) 계산
            face_label.text = FAIRY_FACES_ACTIVE[frame_idx]
            kst_hour = (gps.timestamp_utc.tm_hour + 9) % 24
            kst_min = gps.timestamp_utc.tm_min
            kst_sec = gps.timestamp_utc.tm_sec

            status_label.text = f"KST {kst_hour:02d}:{kst_min:02d}:{kst_sec:02d}"
            coord_label.text = f"{gps.latitude:.2f}N, {gps.longitude:.2f}E"

    time.sleep(0.05)
