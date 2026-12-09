# SignBridge

**SignBridge helps deaf people from different countries understand each other.**

![SignBridge glove](images/left_front.png)

## What is SignBridge?

This project is not really about innovation. I just want to help people communicate, even when they don't speak the same language. One form of communication is sign language, which is not the same in every country. For now, SignBridge works between two countries. I picked ASL (American Sign Language) and CSL (Chinese Sign Language).

The project consists of two gloves and a hub. Each glove has five flex sensors, a 6-axis IMU (Inertial Measurement Unit), and a custom ESP32-S3 board. The hub has an e-paper screen and a custom ESP32-S3 board.

For example, imagine a Chinese person and an American person. With SignBridge, they can have a real conversation instead of guessing each other's gestures.

## Why I made it

I have been into STEM for a while. Before this, I built a robot that helps blind people. Now I wanted to try something new. My mother teaches students with visual impairments, and that gave me the idea. I want to show that everyone has something to say, with words, writing or signs.

## How it works

Daniel is Chinese and John is American. Daniel puts on the gloves and starts signing. The hub shows what he says in Chinese, so he can check it is correct, and in English, so John can read it. The goal is the same in the other direction too.

```
Glove (flex + IMU) --ESP-NOW--> Hub --USB--> Laptop (Python model)
                                 ^                  |
                                 +------ word ------+
                          Hub shows the word on the screen
```

## Hardware

### Glove board
![Glove 3D](images/SignBridge_Glove.png)
![Glove PCB](images/glove_pcb.png)
![Glove schematic](images/glove_sch.png)

The glove board sits on the back of the hand. It has the ESP32-S3, the battery charger, the 3.3 V regulator and two pin headers: one for the five flex sensors (J3) and one for the cable to the IMU board (J4). I used pin headers instead of soldering the wires directly, so the sensors can be plugged in and replaced easily.

### IMU board
![IMU 3D](images/SignBridge_IMU.png)
![IMU PCB](images/imu_pcb.png)
![IMU schematic](images/imu_sch.png)

The IMU board is a small separate board that sits in the palm. It only has the LSM6DS3TR-C (accelerometer + gyroscope) and two capacitors, and it connects to the glove board with a 5-wire cable (3V3, GND, SDA, SCL, INT). I put the IMU on its own board so that it measures the movement of the palm, while the main board stays on the back of the hand.

### Hub board
![Hub 3D](images/SignBridge_Hub.png)
![Hub PCB](images/hub_pcb.png)
![Hub schematic](images/hub_sch.png)

The hub receives the data from both gloves, sends it to the laptop and shows the recognized word on the 4.2" e-paper screen. Like the gloves, it is built around an ESP32-S3, so the whole project is Espressif-based.

![SignBridge hub](images/hub_front.png)

## Wiring

### Glove ↔ IMU cable (5 wires, 1 to 1)
| Glove J4 | IMU J1 | Signal |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |
| 3 | 3 | SDA |
| 4 | 4 | SCL |
| 5 | 5 | INT |

### Flex sensors → Glove J3
| J3 pin | Connects to | ESP32-S3 pin |
|---|---|---|
| 1 | one leg of all 5 flex sensors | 3V3 |
| 2 | other leg of flex sensor 1 | GPIO1 |
| 3 | other leg of flex sensor 2 | GPIO2 |
| 4 | other leg of flex sensor 3 | GPIO3 |
| 5 | other leg of flex sensor 4 | GPIO4 |
| 6 | other leg of flex sensor 5 | GPIO5 |

### E-paper display → Hub J3 (2x4)
| J3 pin | Display pin | ESP32-S3 pin |
|---|---|---|
| 1 | VCC | 3V3 |
| 2 | GND | GND |
| 3 | DIN | GPIO1 |
| 4 | CLK | GPIO2 |
| 5 | CS | GPIO42 |
| 6 | DC | GPIO41 |
| 7 | RST | GPIO40 |
| 8 | BUSY | GPIO39 |

### Battery → J1 (JST PH 2.0)
| J1 pin | Battery |
|---|---|
| 1 | + (red) |
| 2 | − (black) |

The battery has two wires: the red one goes to + and the black one to GND. Check the polarity before plugging it in, because a reversed battery can damage the board.

## CAD files

| What | File |
|---|---|
| Glove board (3D) | [`hardware/glove/SignBridge_Glove.step`](hardware/glove/SignBridge_Glove.step) |
| IMU board (3D) | [`hardware/imu/SignBridge_IMU.step`](hardware/imu/SignBridge_IMU.step) |
| Hub board (3D) | [`hardware/hub/SignBridge_Hub.step`](hardware/hub/SignBridge_Hub.step) |
| Glove model | [`design/gloves.stl`](design/gloves.stl) (GitHub shows it in 3D) |
| KiCad projects | `hardware/glove/`, `hardware/imu/`, `hardware/hub/` |
| JLCPCB production files | `hardware/glove/production/`, `hardware/imu/production/` |

## Bill of materials

The full list of parts, with LCSC/Adafruit links and prices, is in [`bom.csv`](bom.csv). The total is about **$254**, including PCBs, shipping and import tax.

## How to build it

### Firmware (gloves and hub)
1. Install the Arduino IDE and the **esp32** board package by Espressif.
2. Install the libraries: **Adafruit LSM6DS**, **Adafruit MPU6050**, **Adafruit Unified Sensor**, **GxEPD2**.
3. Select the board **ESP32S3 Dev Module** and set **Tools → USB CDC On Boot → Enabled**.
4. Gloves: open `firmware/glove/glove.ino` and set `HAND` (0 = left, 1 = right), `IMU_MPU6050 0` and `USE_ESPNOW 1`. Upload once for each glove.
5. Hub: open `firmware/hub/hub.ino`, set `SIM_WOKWI 0` and upload.

### Recording signs
1. `pip install pyserial`
2. Connect the hub to the laptop over USB and find its COM port.
3. `python software/glove_recorder.py --port COM5 --lang asl`
4. Type the word, press SPACE, make the sign, press SPACE again. Repeat 5–10 times for each word.

## Status and what's next

- [x] PCBs designed (glove, IMU, hub) and production files generated
- [x] Glove and hub firmware tested in the Wokwi simulator
- [x] Recorder script for sign samples
- [ ] Order and assemble the boards
- [ ] Record samples for 5–10 words and train the model on glove data
- [ ] Live recognition (`glove_recognizer.py`)
- [ ] Show the word in both languages on the e-paper (for example English and Chinese)

## License

MIT, see [LICENSE](LICENSE).
