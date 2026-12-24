import time
from test import test
from src.apple_ble.apple_ble_main import apple_main, apple_end

from smbus2 import SMBus
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import signal
import epd2in13_V4
import threading

# OBRAZOVKA
# x = 250 sloupců, čím větší x, tim více jdeme doprava
# y = 122 řádků, čím větší y, tim více jdeme dolů
# střed cca (125, 61)

# KRESLENÍ
# bit 1 = bílé pozadí/barva
# bit 0 = černé pozadí/barva
# image = Image.new('1', (250, 122), 255)
# funkce Image = data v paměti
# ImageDraw = malování tvarů, textu...
# Font = písmo, které se použije pro text
#      canvas = Image.new('1', (250, 122), 255) # plátno
#      draw = ImageDraw.Draw(canvas)            # štětec napojený na plátno

# TVARY
# bod = draw.point((x, y), fill=0) | x, y = souřadnice bodu
# čára = draw.line((x1, y1, x2, y2), fill=0) | x1, y1 = počáteční souřadnice, x2, y2 = koncové souřadnice
# kruh = draw.ellipse((x1, y1, x2, y2), fill=0) | x1, y1 = levý horní roh, x2, y2 = pravý dolní roh
# obdelník = draw.rectangle((x1, y1, x2, y2), fill=0) | x1, y1 = levý horní roh, x2, y2 = pravý dolní roh

# TEXT
# Imagefont.load_default() = defaultní písmo
# draw.text((x, y), "text", fill=0, font=font)

# Obrázek
# canvas.paste(icon_image, (x, y))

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
        "name": "Apple_BLE_Spoofing",
        "icon": "ble.png",
        "description": "Apple & BT spoofing",
        "action": apple_main,
        "stop_action": apple_end,
    },
    {
        "name": "Shutdown",
        "icon": "zigbee.png",
        "description": "Vypnout RPi",
        "action": test,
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

def render_card(index):
    tool = TOOLS[index]

    canvas = Image.new("1", (250, 122), 255)
    draw = ImageDraw.Draw(canvas)

    # Horní lišta
    draw.line((0, 20, 249, 20), fill=0, width=1)
    draw.text((10, 4), "PiScoutTool V0.0.2", fill=0, font=FONT_SMALL)
    draw.text((175, 4), "BAT: --%", fill=0, font=FONT_SMALL)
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
        epd.displayPartial(epd.getbuffer(obrazek))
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
        obrazek = render_card(current_index)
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
        obrazek = render_card(current_index)
        print_card(obrazek)

def main():
    global epd
    epd = epd2in13_V4.EPD()
    epd.init()
    epd.Clear(0xFF)
    signal.signal(signal.SIGUSR1, jedno_kliknuti)
    signal.signal(signal.SIGUSR2, dvojklik)

    first_image = render_card(current_index)
    epd.displayPartBaseImage(epd.getbuffer(first_image))
    print_card(first_image)
    print("Bezi. Cekam na signaly (Ctrl+C pro ukonceni)...")

    try:
        while True:
            signal.pause()
    except KeyboardInterrupt:
        print("\nUkoncuji...")
        if epd is not None:
            epd.sleep()


if __name__ == "__main__":
    main()