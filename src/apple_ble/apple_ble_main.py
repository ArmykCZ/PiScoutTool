import time
from src.apple_ble.list import random_akce
import random
from scapy.all import RandMAC
from scapy.layers.bluetooth import (
    HCI_Command_Hdr,
    HCI_Hdr, HCI_Cmd_LE_Set_Advertising_Data, HCI_Cmd_LE_Set_Advertising_Parameters, HCI_Cmd_LE_Set_Random_Address,
    HCI_Cmd_Reset, HCI_Cmd_LE_Set_Advertise_Enable, BluetoothHCISocket
)
from PIL import Image, ImageDraw, ImageFont

FONT_SMALL = ImageFont.load_default()
FONT_LARGE = ImageFont.load_default(20)
bt = BluetoothHCISocket(0)

def mac():
    first = random.choice("cdef")
    second = random.choice("0123456789abcdef")
    r_m = RandMAC(f"{first}{second}:*:*:*:*:*")
    return str(r_m.upper())

r = mac()
running = False
history = []
history.append(r)

def send_cmd(bt, cmd):
    ptk = HCI_Hdr() / HCI_Command_Hdr() / cmd
    bt.send(ptk)

def render_card():
    global history
    canvas = Image.new("1", (250, 122), 255)
    draw = ImageDraw.Draw(canvas)
    for idx, x in enumerate(history):
        draw.text((10, 28 + idx * 18), f"MAC: {x}", fill=0, font=FONT_SMALL)
    # Horní lišta
    draw.line((0, 20, 249, 20), fill=0, width=1)
    draw.text((10, 4), "PiScoutTool V0.0.2", fill=0, font=FONT_SMALL)
    draw.text((175, 4), "BAT: --%", fill=0, font=FONT_SMALL)


    return canvas

def apple_main(print_card):
    global bt, r, running
    running = True
    history.clear()

    send_cmd(bt, HCI_Cmd_Reset())
    time.sleep(0.2)
    adv_params = HCI_Cmd_LE_Set_Advertising_Parameters(
        interval_min=0x00A0,
        interval_max=0x00A0,
        adv_type=0x03,
        own_addr_type=0x01
    )
    send_cmd(bt, adv_params)

    try:
        while running:
            r = mac()
            z = random_akce()
            history.append(r)

            send_cmd(bt, HCI_Cmd_LE_Set_Advertise_Enable(enable=0))
            send_cmd(bt, HCI_Cmd_LE_Set_Random_Address(address=r))
            send_cmd(bt, HCI_Cmd_LE_Set_Advertising_Data(len=len(z), data=z.ljust(31, b'\x00')))
            send_cmd(bt, HCI_Cmd_LE_Set_Advertise_Enable(enable=1))
            print(f"Advertising with MAC: {r}")
            if len(history) >= 5:
                print_card(render_card())
                history.clear()
            for _ in range(30):
                if not running:
                    break
                time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        send_cmd(bt, HCI_Cmd_LE_Set_Advertise_Enable(enable=0))
        print("Advertising stopped")

def apple_end():
    global bt, running
    running = False
    send_cmd(bt, HCI_Cmd_LE_Set_Advertise_Enable(enable=0))
    print("Advertising stopped")



