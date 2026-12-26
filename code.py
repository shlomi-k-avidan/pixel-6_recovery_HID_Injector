import time
import board
import digitalio
import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode
from adafruit_hid.mouse import Mouse

# ============================================================
# CONFIG
# ============================================================
PIN = "1234"   # <-- PHONE PIN
SAFETY_DELAY = 5

TAP_X, TAP_Y = 550, 2260   # bottom-of-screen tap location (calibrated in AVD)

# ============================================================
# HARDWARE
# ============================================================
led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

# ============================================================
# HELPERS
# ============================================================
def slam_topleft(mouse):
    for _ in range(60):
        mouse.move(x=-127, y=-127)
        time.sleep(0.01)

def slam_bottomright(mouse):
    for _ in range(60):
        mouse.move(x=127, y=127)
        time.sleep(0.01)

def move_rel(mouse, dx, dy, step=15, delay=0.025):
    sx = 1 if dx >= 0 else -1
    sy = 1 if dy >= 0 else -1
    rx, ry = abs(dx), abs(dy)
    while rx > 0 or ry > 0:
        m = min(step, rx) * sx
        n = min(step, ry) * sy
        mouse.move(x=m, y=n)
        rx = max(0, rx - step)
        ry = max(0, ry - step)
        time.sleep(delay)

def move_to(mouse, x, y):
    slam_topleft(mouse)
    time.sleep(0.3)
    move_rel(mouse, x, y)
    time.sleep(0.2)

def swipe_up(mouse, distance=1600, steps=40):
    """Swipe up from current cursor position."""
    mouse.press(Mouse.LEFT_BUTTON)
    time.sleep(0.15)
    per = distance // steps
    for _ in range(steps):
        mouse.move(y=-per)
        time.sleep(0.025)
    time.sleep(0.05)
    mouse.release(Mouse.LEFT_BUTTON)

def type_slow(layout, text, delay=0.12):
    for ch in text:
        layout.write(ch)
        time.sleep(delay)

def tab(kbd, n=1, delay=0.4):
    for _ in range(n):
        kbd.send(Keycode.TAB)
        time.sleep(delay)

def enter(kbd, n=1, delay=0.4):
    for _ in range(n):
        kbd.send(Keycode.ENTER)
        time.sleep(delay)

def escape(kbd, n=1, delay=0.5):
    for _ in range(n):
        kbd.send(Keycode.ESCAPE)
        time.sleep(delay)

# ============================================================
# MAIN
# ============================================================
try:
    # Safety delay - slow blink
    for _ in range(SAFETY_DELAY):
        led.value = True; time.sleep(0.1)
        led.value = False; time.sleep(0.9)
    led.value = True  # solid = working

    kbd = Keyboard(usb_hid.devices)
    layout = KeyboardLayoutUS(kbd)
    mouse = Mouse(usb_hid.devices)

    # ----------------------------------------
    # PHASE 1: Wake + PIN unlock
    # ----------------------------------------
    kbd.send(Keycode.SPACE)
    time.sleep(0.3)
    mouse.move(x=1)
    time.sleep(1)

    # Swipe up for PIN keypad
    slam_bottomright(mouse)
    time.sleep(0.3)
    move_rel(mouse, -540, -300)
    time.sleep(0.3)
    swipe_up(mouse, distance=1600, steps=40)
    time.sleep(2)
    
    type_slow(layout, PIN, delay=0.25)
    time.sleep(0.5)
    enter(kbd, 1)
    time.sleep(3)

    # ----------------------------------------
    # PHASE 2: Swipe up to open app drawer
    # ----------------------------------------
    escape(kbd,10)
    slam_bottomright(mouse)
    time.sleep(0.3)
    #move_rel(mouse, -540, -300)
    #time.sleep(0.3)
    swipe_up(mouse, distance=1600, steps=5)
    #kbd.send(Keycode.SEARCH)
    time.sleep(2)

    # ----------------------------------------
    # PHASE 3: TAB once, type "settings", TAB x2, ENTER x2
    # First ENTER: launches Settings.
    # Second ENTER: activates search bar inside Settings.
    # ----------------------------------------
    #tab(kbd, 1)
    move_to(mouse,550,200)
    mouse.click(Mouse.LEFT_BUTTON)
    time.sleep(0.5)
    type_slow(layout, "settings", delay=0.12)
    time.sleep(1.5)
    tab(kbd, 2)
    enter(kbd, 1)  # 1st enter: open Settings, 2nd enter: activate search
    #tab(kbd, 2)
    #enter(kbd, 1)
    time.sleep(3)

    # ----------------------------------------
    # PHASE 4: Search "build number" -> Tab x2 -> Enter
    # ----------------------------------------
    for _ in range(10):
        kbd.send(Keycode.UP_ARROW)
        time.sleep(0.2)
    #tab(kbd,1)
    enter(kbd, 1)
    type_slow(layout, "build number", delay=0.12)
    time.sleep(1.5)
    tab(kbd, 4)
    enter(kbd, 1)
    time.sleep(0.5)

    # ----------------------------------------
    # PHASE 5: Tap Build Number 8 times
    # ----------------------------------------
    tab(kbd, 8)
    enter(kbd, 12)
    time.sleep(1)

    # ----------------------------------------
    # PHASE 6: PIN re-entry dialog -> Enter
    # ----------------------------------------
    type_slow(layout, PIN, delay=0.25)
    time.sleep(0.5)
    enter(kbd, 1)
    time.sleep(2)

    # ----------------------------------------
    # PHASE 7: ESC x2 -> ENTER (reopens search)
    # ----------------------------------------
    escape(kbd, 2)
    time.sleep(1)
    enter(kbd, 1)
    time.sleep(1)

    # ----------------------------------------
    # PHASE 8: Search "USB debugging" -> Tab x2 -> tap
    # ----------------------------------------
    type_slow(layout, "USB debugging", delay=0.12)
    time.sleep(1.5)
    tab(kbd, 2)
    time.sleep(3)
    enter(kbd, 1)
    time.sleep(1)

    # ----------------------------------------
    # PHASE 9: Confirmation dialog -> Tab x2 -> Enter
    # ----------------------------------------
    tab(kbd, 2)
    enter(kbd, 1)
    time.sleep(1)

    # ----------------------------------------
    # DONE - rapid blink
    # ----------------------------------------
    led.value = False
    for _ in range(10):
        led.value = True; time.sleep(0.1)
        led.value = False; time.sleep(0.1)

except Exception as e:
    led.value = False
    time.sleep(0.5)
    for _ in range(20):
        led.value = True; time.sleep(0.05)
        led.value = False; time.sleep(0.05)
    raise