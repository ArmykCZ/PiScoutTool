import time
from test import test
from src.apple_ble.apple_ble_main import apple_main, apple_end
from src.shutdown.shutdown import shutdown_main

from smbus2 import SMBus
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import signal
import epd2in13_V4
import threading

SLOZKA = Path(__file__).parent / "pictures"

TOOLS = [
    {
        "name": "Wifi Scan",
        "icon": "wifi.png",
        "description": "Scan okoli",
        "action": test,
        "stop_action": None,
    },
    {
        "name": "Apple_BLE_Spoof",
        "icon": "ble.png",
        "description": "Apple BT spoof",
        "action": apple_main,
        "stop_action": apple_end,
    },
    {
        "name": "Shutdown",
        "icon": "zigbee.png",
        "description": "Vypnout RPi",
        "action": shutdown_main,
        "stop_action": None,
    },
]
FONT_SMALL = ImageFont.load_default()
FONT_LARGE = ImageFont.load_default(20)

current_index = 0
STATE_MENU = "MENU"
epd = None
loop = 0
current_thread = None
percentage = 0
battery_address = 0x57
bus = None
i = 0
last_percentage = None

def refresh_battery():
    global percentage, battery_address, bus, i, last_percentage
    try:
        percentage = bus.read_byte_data(battery_address, 0x2A)

        if i == 0:
            last_percentage = percentage
            i += 1
        elif i != 4:
            i += 1
        else:
            i = 1
            last_percentage = percentage

        if percentage < 0 or percentage > 100:
            return last_percentage
        return percentage
    except Exception as e:
        print(f"[!] I2C baterie: {e}")

def render_card(index, battery):
    tool = TOOLS[index]

    canvas = Image.new("1", (250, 122), 255)
    draw = ImageDraw.Draw(canvas)

    # Horní lišta
    draw.line((0, 20, 249, 20), fill=0, width=1)
    draw.text((10, 4), "PiScoutTool V0.0.2", fill=0, font=FONT_SMALL)
    draw.text((175, 4), f"BAT: {battery}%", fill=0, font=FONT_SMALL)
    draw.text((220, 4), str(loop) + "/7", fill=0, font=FONT_SMALL)

    icon_path = SLOZKA / tool["icon"]
    if icon_path.exists():
        icon = Image.open(icon_path).convert("1")
        canvas.paste(icon, (10, 45))

    # Název a popis
    draw.text((70, 45), tool["name"], fill=0, font=FONT_LARGE)
    draw.text((70, 70), tool["description"], fill=0, font=FONT_SMALL)

    return canvas

def print_card(obrazek):
    global loop

    if epd is not None:
        loop += 1
        if loop % 8 == 0:
            epd.displayPartBaseImage(epd.getbuffer(obrazek))
            loop = 0
        else:
            epd.displayPartial(epd.getbuffer(obrazek))
    else:
        obrazek.save("test.png")
        print(f"Ulozen nahled pro: {TOOLS[current_index]['name']}")


def jedno_kliknuti(signum, frame):
    global current_index
    if STATE_MENU == "MENU":
        current_index = (current_index + 1) % len(TOOLS)
        print(f"Prepinam na: {TOOLS[current_index]['name']}")
        obrazek = render_card(current_index, refresh_battery())
        print_card(obrazek)


def dvojklik(signum, frame):
    global STATE_MENU, current_index, current_thread
    if STATE_MENU == "MENU":
        nastroj = TOOLS[current_index]
        STATE_MENU = "BEZI"
        print(f"Spoustim nastroj: {TOOLS[current_index]['name']}")

        func = nastroj["action"]
        if func is not None:
            current_thread = threading.Thread(target=func, args=(print_card,), daemon=True)
            current_thread.start()
        else:
            print(f"Nastroj {TOOLS[current_index]['name']} nema definovanou akci.")
            STATE_MENU = "MENU"
    elif STATE_MENU == "BEZI":
        stop_func = TOOLS[current_index]["stop_action"]
        STATE_MENU = "MENU"
        print("Vraceni do menu")
        if stop_func is not None:
            stop_func()
        if current_thread is not None:
            current_thread.join(timeout=1.0)
            current_thread = None
        current_index = 0
        obrazek = render_card(current_index, refresh_battery())
        print_card(obrazek)

def main():
    global epd, percentage, bus
    epd = epd2in13_V4.EPD()
    epd.init()
    epd.Clear(0xFF)

    bus = None
    percentage = "--"
    try:
        bus = SMBus(1)
        refresh_battery()
    except Exception as e:
        print(f"[!] I2C baterie: {e}")

    signal.signal(signal.SIGUSR1, jedno_kliknuti)
    signal.signal(signal.SIGUSR2, dvojklik)

    first_image = render_card(current_index, percentage)
    epd.displayPartBaseImage(epd.getbuffer(first_image))
    print_card(first_image)
    print("Bezi. Cekam na signaly (Ctrl+C pro ukonceni)...")

    try:
        while True:
            signal.pause()
    except KeyboardInterrupt:
        print("\nUkoncuji...")
    finally:
        if epd is not None:
            epd.sleep()
        if bus is not None:
            bus.close()


if __name__ == "__main__":
    main()
