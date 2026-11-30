import time
import board
import digitalio
import usb_midi
import adafruit_midi
from adafruit_midi.note_on import NoteOn
from adafruit_midi.note_off import NoteOff

# 1. USB MIDI 채널 설정 (채널 1)
midi = adafruit_midi.MIDI(midi_out=usb_midi.ports[1], out_channel=0)

# 2. 장난감 건반 스위치와 연결할 피코(Pico) GPIO 핀 번호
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

# 3. 각 핀에 매핑할 MIDI 노트 번호 (60 = C4)
MIDI_NOTES = [60, 62, 64, 65, 67, 69, 71, 72]

# 기본 벨로시티(건반 누르는 세기)
VELOCITY = 100

# 핀 초기화 (내부 풀업 저항 사용: 스위치를 누르면 GND와 연결되어 False가 됨)
keys = []
for pin in KEY_PINS:
    key = digitalio.DigitalInOut(pin)
    key.direction = digitalio.Direction.INPUT
    key.pull = digitalio.Pull.UP
    keys.append(key)

# 이전 프레임의 건반 상태 저장 (중복 신호 방지용)
last_states = [True] * len(keys)

print("Toy Keyboard USB MIDI Controller Ready!")

while True:
    for i, key in enumerate(keys):
        current_state = key.value

        # 건반을 막 눌렀을 때 (True -> False)
        if not current_state and last_states[i]:
            midi.send(NoteOn(MIDI_NOTES[i], VELOCITY))

        # 건반에서 손을 뗐을 때 (False -> True)
        elif current_state and not last_states[i]:
            midi.send(NoteOff(MIDI_NOTES[i], 0))

        last_states[i] = current_state

    # 채터링(스위치 노이즈) 방지용 짧은 대기
    time.sleep(0.005)
