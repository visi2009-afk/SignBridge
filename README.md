# SignBridge

SignBridge is a hardware project that helps deaf people from other countries to understand each other. This project consists of 2 gloves and one hub. Each glove has 5 flex sensors, a 6-axis IMU, and a programmable board that connects all these components. The hub is equipped with an e-paper screen that will display the words gestured by the wearer—both in their own language and in the language of the other person.

For example, take a person from America and a person from China, both of whom are hearing-impaired. The person from America puts on the gloves and begins to use gestures. What is gestured appears on the screen—in English, and below that in Chinese—so that the person wearing the prototype can also see what is being gestured. This helps to avoid misunderstandings.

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
4. **The laptop recognizes the sign.** A Python program collects the readings for one sign and a trained model decides which word it is. There is a separate model for each sign language (ASL and CSL).
5. **The word goes back to the hub.** The laptop sends the word to the hub (for example `WORD:hello`), and the hub shows it on the e-paper screen, together with the active sign language.

To train the model, `software/glove_recorder.py` records 5–10 samples of every sign from the gloves and saves them in a file for each sign language.

**Status:** the glove and hub firmware is tested in the Wokwi simulator. The recognition model is being adapted from camera data to glove data. Showing the word in the other person's language (for example English and Chinese) is planned next.

## Hardware

### Glove board
![Glove 3D](images/SignBridge_Glove.png)
![Glove PCB](images/glove_pcb.png)
![Glove schematic](images/glove_sch.png)

This is the glove board. Each glove is equipped with a board that connects to five flex sensors and an IMU. That is also why we have the pin headers—for connectivity.

### IMU board
![IMU 3D](images/SignBridge_IMU.png)
![IMU PCB](images/imu_pcb.png)
![IMU schematic](images/imu_sch.png)

This is the IMU I mentioned above. It is one of the six key components of the glove—the other five being the flex sensors, which help us translate gestures into words displayed on a screen.

### Hub board
![Hub 3D](images/SignBridge_Hub.png)
![Hub PCB](images/hub_pcb.png)
![Hub schematic](images/hub_sch.png)

The e-paper screen will display what the two people are saying. At its base—much like in the gloves—there is an ESP32-S3. So, it's a project that's predominantly Espressif ;)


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

First of all, we can see that the battery has 2 wires: red and black. The red one has to be connected to power, and the black one to GND. If we swap them, it will cause a short circuit.

![stanga_fata](images/left_front.png)
![stanga_spate](images/left_back.png)
![dreapta_fata](images/right_front.png)
![dreapta_spate](images/right_back.png)
![hub_fata](images/hub_front.png)
![hub_spate](images/hub_back.png)