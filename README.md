# Blind HID Injector - ADB Enablement on a Dead-Display Android

A Raspberry Pi Pico running CircuitPython, presenting as a composite USB HID device (keyboard + mouse), that blindly navigates the Android UI to enable USB Debugging with no working screen on the target.

**Status:** works end-to-end in the Android Emulator (AVD). On real hardware it unlocks the device but does not reliably reach USB Debugging enabled. See [What works / what doesn't](#what-works--what-doesnt).

---

## Why

The target is a Pixel 6 with a dead display (panel internal short, isolated to the panel — board is fine). The goal was data recovery over ADB, which requires USB Debugging, which normally requires the screen you don't have.

Escape hatches that didn't apply:

- **DisplayPort Alt Mode** — Pixel 6 doesn't support it, so no external monitor.
- **Recovery / fastboot ADB** — sideload/fastboot don't give you file access to userdata.

That leaves driving the UI blind. If you can't see the phone, make something that types and clicks a fixed, pre-computed sequence and hope the sequence holds. That's this.

## Approach

The Pico enumerates as a keyboard + mouse and runs a hardcoded sequence:

1. Wake, swipe up, enter PIN.
2. Open the app drawer / search, launch **Settings**.
3. Search **Build Number**, activate it repeatedly to unlock **Developer Options**.
4. Re-enter PIN when prompted.
5. Search **USB Debugging**, toggle it, confirm the dialog.

All of it happens against a phone you cannot observe, so two problems dominate: absolute positioning from a relative pointer, and staying in sync with UI state you can't read back.

### Absolute positioning from a relative mouse

USB HID mice only report *relative* deltas — there's no "move to (x, y)." To get a known origin, the cursor is slammed into a screen corner (`slam_topleft` / `slam_bottomright`: ~60 moves of ±127 saturate against the edge), then every target is reached by a relative move from that corner (`move_to` → `move_rel`). Corner-slam is the poor man's calibration.

### Keyboard-driven navigation

Where possible the sequence uses the keyboard instead of the mouse, because focus traversal is more deterministic than blind taps: `TAB` to walk focus, `ENTER` to activate, `ESC` to back out, arrows to reposition. `type_slow()` throttles keystrokes so nothing gets dropped by a busy UI.

### LED status

The onboard LED is the only feedback channel:

| Pattern | Meaning |
|---|---|
| Slow blink (5×) | Arming — safety delay, unplug now to abort |
| Solid on | Running the sequence |
| Rapid blink (10×) | Completed |
| Fast panic blink (20×) | Unhandled exception |

## Hardware

| Item | Notes |
|---|---|
| Raspberry Pi Pico | Any RP2040 board with CircuitPython works; uses `board.LED` |
| USB cable | Pico → phone (OTG side on the phone) |
| Target | Android device with a known PIN |

## Setup

1. Flash CircuitPython to the Pico.
2. Copy the Adafruit HID library (`adafruit_hid/`) into `lib/` on the `CIRCUITPY` drive.
3. Copy `code.py` to the drive root.
4. Edit the config block:
   - `PIN` — the device PIN.
   - `TAP_X`, `TAP_Y` — tap coordinates, calibrated per device/resolution.
   - `SAFETY_DELAY` — arming window before it starts typing.

CircuitPython runs `code.py` automatically on power-up, so plugging the Pico into the phone starts the run after the safety delay.

## Calibration

This is the whole game. The coordinates and slam counts in the committed version are tuned for the **AVD**, not for a physical Pixel 6. The corner-slam origin plus `TAP_X/TAP_Y` and the per-phase relative moves all assume a specific resolution, pointer behavior, and launcher layout. Move to a different target and every offset needs re-deriving — which is exactly the problem when you can't see the screen to derive them.

## What works / what doesn't

**Works on the real device:**

- Composite HID (keyboard + mouse) enumerates and delivers input to the phone.
- Wake and **blind PIN unlock** — the phone actually unlocks, sight unseen.

**Fails on the real device:**

- Everything post-unlock. The Settings-search → Build Number → USB Debugging navigation that runs clean in AVD does not translate to hardware.

**Suspected causes** (unverified, because there's no feedback channel to confirm):

- Pointer acceleration / motion handling differs between AVD and the real HAL, so relative moves land differently.
- Account-state UI differences — a signed-in device presents different Settings/launcher layouts than a fresh AVD.
- Input timing — the real UI is slower/busier, so fixed delays desync from actual screen transitions.

The AVD was a reasonable proxy and turned out to be an imperfect one. The blocker is **observability, not the technique**: you can't iterate a blind sequence against a target you can't read back. The correct fix here is a screen (or a real-device feedback channel), not more tuning against an emulator.

## Repo contents

- `code.py` — the CircuitPython injector.

## Notes

Built for recovering data from **my own** phone, with a PIN I own. The PIN is scrubbed from the committed source. Don't point this at hardware that isn't yours.
