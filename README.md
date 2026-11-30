# Toy Keyboard USB MIDI Controller (Raspberry Pi Pico)

장난감 건반 회로를 개조해 PC/Mac에서 바로 인식되는 USB MIDI 컨트롤러로 만드는 원데이클래스용 오픈소스 프로젝트입니다.

## 준비물
- Raspberry Pi Pico (또는 RP2040 호환 보드)
- 개조할 장난감 건반 (접점 기판 활용)
- 점퍼 와이어 및 브레드보드
- 데이터 전송이 가능한 Micro-USB 케이블

## 회로 연결 (Wiring)
장난감 건반의 공통선(Common)을 피코의 **GND** 핀에 연결하고, 각 음계 접점을 아래 GPIO 핀에 연결합니다.

| 건반 음계 | MIDI Note | Pico 핀 |
| :--- | :--- | :--- |
| 도 (C4) | 60 | GP2 |
| 레 (D4) | 62 | GP3 |
| 미 (E4) | 64 | GP4 |
| 파 (F4) | 65 | GP5 |
| 솔 (G4) | 67 | GP6 |
| 라 (A4) | 69 | GP7 |
| 시 (B4) | 71 | GP8 |
| 도 (C5) | 72 | GP9 |

## 설치 방법
1. Raspberry Pi Pico에 **CircuitPython** 펌웨어를 설치합니다.
2. `CIRCUITPY` 드라이브의 `lib` 폴더에 `adafruit_midi` 라이브러리를 넣습니다.
3. `pico_toy_midi.py` 파일 이름을 `code.py`로 변경해 드라이브 최상단에 저장합니다.
4. DAW(Logic Pro X, Ableton Live 등)를 실행해 MIDI 입력 신호를 확인합니다.
