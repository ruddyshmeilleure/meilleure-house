import time
import board
import digitalio
import analogio
import usb_midi
import adafruit_midi
from adafruit_midi.note_on import NoteOn
from adafruit_midi.note_off import NoteOff
from adafruit_midi.control_change import ControlChange

# 1. USB MIDI 채널 설정 (채널 1)
midi = adafruit_midi.MIDI(midi_out=usb_midi.ports[1], out_channel=0)

# 2. 장난감 건반 스위치 GPIO 핀 설정 (8건반)
KEY_PINS = [
    board.GP2,  # 도 (C4)
    board.GP3,  # 레 (D4)
    board.GP4,  # 미 (E4)
    board.GP5,  # 파 (F4)
    board.GP6,  # 솔 (G4)
    board.GP7,  # 라 (A4)
    board.GP8,  # 시 (B4)
    board.GP9,  # 높은 도 (C5)
]
MIDI_NOTES = [60, 62, 64, 65, 67, 69, 71, 72]
VELOCITY = 100

# 3. 가변저항(노브) 아날로그 핀 및 MIDI CC 번호 설정 (GP26, GP27, GP28 사용 가능)
KNOB_PINS = [
    board.GP26,  # 노브 1 (ADC0)
    board.GP27,  # 노브 2 (ADC1)
]
CC_NUMBERS = [
    1,   # CC 1: Modulation (모듈레이션)
    74,  # CC 74: Filter Cutoff (필터 컷오프)
]

# 건반 핀 초기화 (내부 풀업 저항 사용)
keys = []
for pin in KEY_PINS:
    key = digitalio.DigitalInOut(pin)
    key.direction = digitalio.Direction.INPUT
    key.pull = digitalio.Pull.UP
    keys.append(key)

last_key_states = [True] * len(keys)

# 가변저항 핀 초기화
knobs = [analogio.AnalogIn(pin) for pin in KNOB_PINS]
last_cc_values = [-1] * len(knobs)

# 노이즈 방지 임계값 (16비트 아날로그 값 0~65535 기준, 약 1단계 차이 무시)
ADC_THRESHOLD = 600
last_raw_values = [0] * len(knobs)

def read_cc_value(analog_in):
    # 0~65535 범위를 MIDI 표준 범위인 0~127로 변환
    val = int((analog_in.value / 65535) * 127)
    return max(0, min(127, val))

print("Toy Keyboard + Knob MIDI Controller Ready!")

while True:
    # --- A. 건반 입력 처리 ---
    for i, key in enumerate(keys):
        current_state = key.value

        if not current_state and last_key_states[i]:
            midi.send(NoteOn(MIDI_NOTES[i], VELOCITY))
        elif current_state and not last_key_states[i]:
            midi.send(NoteOff(MIDI_NOTES[i], 0))

        last_key_states[i] = current_state

    # --- B. 가변저항(노브) MIDI CC 입력 처리 ---
    for i, knob in enumerate(knobs):
        raw_val = knob.value

        # 미세한 전기 노이즈로 값이 튀는 것을 막기 위해 변화량이 임계값 이상일 때만 처리
        if abs(raw_val - last_raw_values[i]) > ADC_THRESHOLD:
            cc_val = read_cc_value(knob)

            if cc_val != last_cc_values[i]:
                midi.send(ControlChange(CC_NUMBERS[i], cc_val))
                last_cc_values[i] = cc_val
                last_raw_values[i] = raw_val

    time.sleep(0.005)
