"""
glove_recorder.py - înregistrează mostre de la mănuși prin portul serial al hub-ului.

Utilizare (Windows):
    pip install pyserial
    python glove_recorder.py --port COM5 --lang asl
    python glove_recorder.py --port COM5 --lang csl

Fișierul se alege după limbaj: glove_dataset/asl.jsonl sau glove_dataset/csl.jsonl
(sau îl dai tu cu --out).

Taste (cu fereastra terminalului în față):
    SPACE   start / stop înregistrare
    L       schimbă eticheta (cuvântul)
    Q       ieșire

Fiecare mostră devine o linie în fișierul .jsonl:
    {"label": "salut", "lang": "asl",
     "frames": [{"hand": 0, "t": 683, "flex": [...5], "imu": [...6]}, ...]}
Cadrele de la stânga (hand 0) și dreapta (hand 1) sunt amestecate,
în ordinea în care au ajuns la hub.
"""

import argparse
import json
import os

import serial

try:
    import msvcrt  # Windows: citire de taste fără Enter
except ImportError:
    msvcrt = None

MIN_FRAMES = 10            # mostrele mai scurte sunt ignorate
DIACRITICE = set("ăâîșțşţĂÂÎȘȚŞŢ")


def read_key():
    """Returnează tasta apăsată sau None."""
    if msvcrt and msvcrt.kbhit():
        return msvcrt.getwch()
    return None


def parse_line(line):
    """Transformă un rând CSV din hub într-un cadru.
    Rândurile care nu sunt date (header, mesaje cu #) returnează None."""
    parts = line.strip().split(",")
    if len(parts) != 13:
        return None
    try:
        hand = int(parts[0])
        t = int(parts[1])
        flex = [int(x) for x in parts[2:7]]
        imu = [float(x) for x in parts[7:13]]
    except ValueError:
        return None
    if hand not in (0, 1):
        return None
    return {"hand": hand, "t": t, "flex": flex, "imu": imu}


def ask_label(prompt):
    label = input(prompt).strip()
    if any(c in DIACRITICE for c in label):
        print("Atenție: ecranul nu afișează diacritice. Scrie eticheta fără ele (ex. multumesc).")
    return label


def save_sample(out_path, label, lang, frames):
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    record = {"label": label, "lang": lang, "frames": frames}
    with open(out_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True, help="portul hub-ului, ex. COM5")
    ap.add_argument("--lang", required=True, type=str.lower,
                    help="limbajul semnelor înregistrate, ex. asl sau csl")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", default=None,
                    help="implicit: glove_dataset/<lang>.jsonl")
    args = ap.parse_args()

    out_path = args.out or os.path.join("glove_dataset", f"{args.lang}.jsonl")

    if msvcrt is None:
        print("Atenție: tastele SPACE/L/Q merg doar pe Windows.")

    label = ask_label("Eticheta (ex. salut): ")
    ser = serial.Serial(args.port, args.baud, timeout=0.1)
    print(f"Conectat la {args.port}. Limbaj: {args.lang}. Salvez în {out_path}")
    print("SPACE = start/stop, L = etichetă nouă, Q = ieșire.")
    print(f"Etichetă curentă: {label}")

    recording = False
    frames = []
    saved = 0

    try:
        while True:
            # 1. Citește rândul de la hub (dacă există)
            raw = ser.readline().decode("utf-8", errors="ignore")
            if raw and recording:
                frame = parse_line(raw)
                if frame:
                    frames.append(frame)

            # 2. Citește tastele
            key = read_key()
            if key is None:
                continue

            if key == " ":
                if not recording:
                    # Aruncă rândurile vechi adunate cât timp nu înregistram
                    ser.reset_input_buffer()
                    frames = []
                    recording = True
                    print("● înregistrez... apasă SPACE ca să oprești")
                else:
                    recording = False
                    if len(frames) >= MIN_FRAMES:
                        save_sample(out_path, label, args.lang, frames)
                        saved += 1
                        left = sum(1 for f in frames if f["hand"] == 0)
                        right = len(frames) - left
                        print(f"■ salvat: '{label}', {len(frames)} cadre "
                              f"(stânga {left}, dreapta {right}), total {saved}")
                    else:
                        print(f"■ prea scurt ({len(frames)} cadre), nu salvez. Încearcă din nou.")

            elif key.lower() == "l":
                if recording:
                    print("Oprește înregistrarea întâi (SPACE).")
                else:
                    label = ask_label("Etichetă nouă: ")
                    print(f"Etichetă curentă: {label}")

            elif key.lower() == "q":
                break

    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
        print(f"Gata. Mostre salvate în această sesiune: {saved}")


if __name__ == "__main__":
    main()
