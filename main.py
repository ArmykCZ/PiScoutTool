#import time
from test import test

from smbus2 import SMBus
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import signal
import epd2in13_V4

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
    },
    {
        "name": "BLE Recon",
        "icon": "ble.png",
        "description": "Apple & BT scan",
        "action": test,
    },
    {
        "name": "Shutdown",
        "icon": "zigbee.png",
        "description": "Vypnout RPi",
        "action": test,
    },
]
FONT_SMALL = ImageFont.load_default()
FONT_LARGE = ImageFont.load_default(20)

current_index = 0
STATE_MENU = "MENU"
epd = None
loop = 0

def vykresli_kartu(index):
    nastroj = TOOLS[index]

    canvas = Image.new("1", (250, 122), 255)
    draw = ImageDraw.Draw(canvas)

    # Horní lišta
    draw.line((0, 20, 249, 20), fill=0, width=1)
    draw.text((10, 4), "PiScoutTool V0.0.1", fill=0, font=FONT_SMALL)
    draw.text((175, 4), "BAT: --%", fill=0, font=FONT_SMALL)
    draw.text((220, 4), str(loop) + "/7", fill=0, font=FONT_SMALL)

    cesta_ikony = SLOZKA / nastroj["icon"]
    if cesta_ikony.exists():
        ikona = Image.open(cesta_ikony).convert("1")
        canvas.paste(ikona, (10, 45))

    # Název a popis
    draw.text((70, 45), nastroj["name"], fill=0, font=FONT_LARGE)
    draw.text((70, 70), nastroj["description"], fill=0, font=FONT_SMALL)

    return canvas

def ukaz_na_obrazovce(obrazek):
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
        obrazek = vykresli_kartu(current_index)
        ukaz_na_obrazovce(obrazek)


def dvojklik(signum, frame):
    global STATE_MENU, current_index
    if STATE_MENU == "MENU":
        nastroj = TOOLS[current_index]
        STATE_MENU = "BEZI"
        print(f"Spoustim nastroj: {TOOLS[current_index]['name']}")

        funkce = nastroj["action"]
        if funkce is not None:
            funkce()
        else:
            print(f"Nastroj {TOOLS[current_index]['name']} nema definovanou akci.")
    elif STATE_MENU == "BEZI":
        STATE_MENU = "MENU"
        print("Vraceni do menu")
        current_index = 0
        obrazek = vykresli_kartu(current_index)
        ukaz_na_obrazovce(obrazek)




def main():
    global epd
    epd = epd2in13_V4.EPD()
    epd.init()
    epd.Clear(0xFF)
    signal.signal(signal.SIGUSR1, jedno_kliknuti)
    signal.signal(signal.SIGUSR2, dvojklik)

    prvni_obrazek = vykresli_kartu(current_index)
    epd.displayPartBaseImage(epd.getbuffer(prvni_obrazek))
    ukaz_na_obrazovce(prvni_obrazek)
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