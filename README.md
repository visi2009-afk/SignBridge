# SignBridge

**Smart gloves that turn sign language into text, so deaf people who use different sign languages can understand each other.**

![SignBridge glove](images/left_front.png)

## What is SignBridge?

There is no single sign language in the world. A deaf person from the USA uses American Sign Language, while a deaf person from China uses Chinese Sign Language, and the two languages are completely different. SignBridge tries to close that gap.

The project consists of two gloves and one hub. Each glove has 5 flex sensors (one for every finger), a 6-axis IMU and a custom ESP32-S3 board that connects everything. The hub has an e-paper screen that shows the word the wearer is signing.

For example, a deaf person from the USA puts on the gloves and starts signing. The word appears on the hub's screen, so the other person can read it. The final goal is to show the word both in the signer's language and in the other person's language (for example English, and Chinese below it), so that both people see the same thing and avoid misunderstandings.

## Why I made it

I am interested in technology that helps people with disabilities. Before SignBridge, I built a guide robot for visually impaired people, and I wanted my next project to help another group: deaf people. When I found out that there is no single sign language, and that deaf people from different countries often cannot understand each other, I wanted to build something that could translate between sign languages. Fallen was the perfect chance to design my own PCBs and turn this idea into a real device.


## Features

- Two gloves (left and right), each with 5 flex sensors and a 6-axis IMU (LSM6DS3TR-C)
- Custom PCBs designed in KiCad: a glove board, a small IMU board for the palm, and a hub board
- ESP32-S3 on every board
- Wireless link between the gloves and the hub with ESP-NOW (no router needed)
- 4.2" e-paper screen on the hub
- Support for two sign languages (one recognition model for each)
- Every board charges from its own USB-C port and runs on a LiPo battery

## How it works

```
Glove (flex + IMU) --ESP-NOW--> Hub --USB--> Laptop (Python model)
                                 ^                  |
                                 +------ word ------+
                          Hub shows the word on the e-paper
```

1. **The gloves read the hand.** 50 times per second, each glove reads its 5 flex sensors (how much every finger is bent) and the IMU (how the hand moves and rotates).
2. **The gloves send the data to the hub.** Every reading is packed into a small 39-byte message, together with the hand ID (left or right), and sent wirelessly to the hub with ESP-NOW.
3. **The hub sends the data to the laptop.** The hub forwards each reading to the laptop over USB, as one line of numbers.
4. **The laptop recognizes the sign.** A Python program collects the readings for one sign and a trained model decides which word it is. There is a separate model for each sign language.
5. **The word goes back to the hub.** The laptop sends the word to the hub (for example `WORD:hello`), and the hub shows it on the e-paper screen, together with the active sign language (`LANG:ASL` or `LANG:CSL`).

To train the model, `software/glove_recorder.py` records 5–10 samples of every sign from the gloves and saves them in a separate file for each sign language.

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

## Build story

- **Choosing the IMU.** I chose the LSM6DS3TR-C instead of a BNO085 because:
  - it is much cheaper (under $1 on LCSC, while a BNO085 costs much more);
  - it is available on LCSC, so JLCPCB can solder it for me;
  - it is very small (3 × 2.5 mm), so the IMU board can be tiny and fit in the palm;
  - I don't need the BNO085's built-in sensor fusion, because the model works directly with the raw accelerometer and gyroscope values.
- **IMU in the palm.** I decided to put the IMU on a separate small board in the palm, cabled to the main board on the back of the hand.
- **No breadboard on the glove.** I wanted the gloves to be worn, so I used pin headers for the flex sensors and the IMU cable instead of a breadboard or soldered wires.
- **JLCPCB problems.** Some parts were out of stock, so I replaced the ESP32-S3-N16R8 with the N8 version and changed the buttons. J4 was matched to a 1×20 header by mistake, and J3/J4 were rotated in the placement preview, so I had to fix them.
- **Assembly cost.** Full assembly was about $90 for 2 boards and took 4–5 days. To save money and time, JLCPCB assembles only the small parts and I solder the ESP32 modules and the headers myself.
- **The model.** My teammate's first model worked with a camera (MediaPipe, 21 points per hand). We are adapting it to the glove data: 5 flex values and 6 IMU values per hand.
- **Testing without the boards.** While waiting for the PCBs, I tested the firmware in the Wokwi simulator, with potentiometers instead of flex sensors and an MPU6050 instead of the LSM6DS3TR-C. There I found a wiring mistake: two potentiometers were on the wrong GPIO pins.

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

## Tech stack

- **Hardware:** KiCad, JLCPCB (PCB + assembly), ESP32-S3-WROOM-1, LSM6DS3TR-C, flex sensors, 4.2" e-paper
- **Firmware:** C++ (Arduino), ESP-NOW, Adafruit sensor libraries, GxEPD2
- **Software:** Python, pyserial, a PCA + SVM model for sign recognition
- **Testing and design:** Wokwi simulator, Blender (glove model)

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
