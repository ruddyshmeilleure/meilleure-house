import time
import board
import busio
import digitalio
import displayio
import terminalio
import adafruit_displayio_ssd1306
from adafruit_display_text import label

# 기존 디스플레이 초기화
displayio.release_displays()

# 1. 초소형 OLED 디스플레이 설정 (I2C: SDA=GP4, SCL=GP5)
i2c = busio.I2C(scl=board.GP5, sda=board.GP4)
display_bus = displayio.I2CDisplay(i2c, device_address=0x3C)
display = adafruit_displayio_ssd1306.SSD1306(display_bus, width=128, height=64)

# 2. 3개 조작 버튼 설정 (A: 먹이주기, B: 놀아주기, C: 재우기/깨우기)
BTN_PINS = [board.GP10, board.GP11, board.GP12]
buttons = []
for pin in BTN_PINS:
    btn = digitalio.DigitalInOut(pin)
    btn.direction = digitalio.Direction.INPUT
    btn.pull = digitalio.Pull.UP
    buttons.append(btn)

last_btn_states = [True, True, True]

# 3. 펫 상태 변수 (0 ~ 100)
hunger = 80      # 포만감 (높을수록 배부름)
happiness = 80   # 행복도
energy = 90      # 체력
is_sleeping = False
action_msg = ""
msg_timer = 0.0

# 펫 아스키 아트 표정
PET_NORMAL = ["  /\\_/\\  ", " ( ^.^ ) ", "  > ^ <  "]
PET_HUNGRY = ["  /\\_/\\  ", " ( ;_; ) ", "  > ~ <  "]
PET_HAPPY  = ["  /\\_/\\  ", " *(^o^)* ", "  > v <  "]
PET_SLEEP  = ["  /\\_/\\  ", " ( -.- )zZ", "  > _ <  "]

# 4. 화면 UI 구성
splash = displayio.Group()
display.root_group = splash

stat_label = label.Label(terminalio.FONT, text="F:80 H:80 E:90", x=10, y=6)
pet_line1 = label.Label(terminalio.FONT, text=PET_NORMAL[0], x=34, y=20)
pet_line2 = label.Label(terminalio.FONT, text=PET_NORMAL[1], x=34, y=31)
pet_line3 = label.Label(terminalio.FONT, text=PET_NORMAL[2], x=34, y=42)
menu_label = label.Label(terminalio.FONT, text="[A]Feed [B]Play [C]Zzz", x=2, y=56)

splash.append(stat_label)
splash.append(pet_line1)
splash.append(pet_line2)
splash.append(pet_line3)
splash.append(menu_label)

def set_pet_art(art_lines):
    pet_line1.text = art_lines[0]
    pet_line2.text = art_lines[1]
    pet_line3.text = art_lines[2]

last_decay = time.monotonic()
anim_toggle = False
last_anim = time.monotonic()

print("Mini Tamagotchi Pet Keyring Ready!")

while True:
    now = time.monotonic()

    # 버튼 입력 감지 (A=0: 먹이, B=1: 놀이, C=2: 수면)
    for i, btn in enumerate(buttons):
        curr = btn.value
        if not curr and last_btn_states[i]:
            if i == 0 and not is_sleeping:
                hunger = min(100, hunger + 15)
                action_msg = "Yummy! (+Food)"
                msg_timer = now + 1.5
            elif i == 1 and not is_sleeping:
                if energy >= 10:
                    happiness = min(100, happiness + 15)
                    energy = max(0, energy - 10)
                    action_msg = "So Fun! (+Happy)"
                else:
                    action_msg = "Too Tired..."
                msg_timer = now + 1.5
            elif i == 2:
                is_sleeping = not is_sleeping
                action_msg = "Good Night!" if is_sleeping else "Woke Up!"
                msg_timer = now + 1.5
        last_btn_states[i] = curr

    # 10초마다 시간 경과에 따른 상태 변화
    if now - last_decay >= 10.0:
        last_decay = now
        if is_sleeping:
            energy = min(100, energy + 10)
            hunger = max(0, hunger - 2)
        else:
            hunger = max(0, hunger - 4)
            happiness = max(0, happiness - 3)
            energy = max(0, energy - 2)

    # 0.6초마다 펫 애니메이션 및 상태바 갱신
    if now - last_anim >= 0.6:
        last_anim = now
        anim_toggle = not anim_toggle

        stat_label.text = f"F:{hunger:02d} H:{happiness:02d} E:{energy:02d}"

        if now < msg_timer:
            menu_label.text = action_msg
        else:
            menu_label.text = "[A]Feed [B]Play [C]Zzz"

        if is_sleeping:
            set_pet_art(PET_SLEEP)
        elif now < msg_timer:
            set_pet_art(PET_HAPPY)
        elif hunger < 30 or happiness < 30:
            set_pet_art(PET_HUNGRY)
        else:
            set_pet_art(PET_NORMAL)

    time.sleep(0.03)
