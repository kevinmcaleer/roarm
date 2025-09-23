#!/usr/bin/env python3
"""
RoArm-M1 LED Control Utility

Allows interactive toggling of each SC/ST serial bus servo LED used in RoArm-M1.

Features:
  - Auto (naive) scan of a small ID range (1-12)
  - Named joint mapping (can be edited to match your actual IDs)
  - Commands: on/off per joint, all_on, all_off, blink sequence, status
  - Minimal dependency (pyserial only)

Adjust JOINT_ID_MAP below to reflect your actual servo IDs.
"""
import sys
import time
import serial
from typing import Dict, List

HEADER = 0x55
CMD_LED = 0x04
CMD_READ_POS = 0x36  # Optional: used to test presence

# Default serial settings (edit if different for M1 controller)
DEFAULT_PORT = '/dev/tty.usbserial-110'
DEFAULT_BAUD = 115200

# Map logical joint names to servo IDs (EDIT to match your RoArm-M1)
# Example placeholders; replace IDs with what you discover.
JOINT_ID_MAP: Dict[str, int] = {
    'base': 1,
    'shoulder': 2,
    'elbow': 3,
    'wrist_pitch': 4,
    'wrist_roll': 5,
    'gripper': 6,
}

# Reverse lookup built at runtime
ID_TO_NAME: Dict[int, str] = {v: k for k, v in JOINT_ID_MAP.items()}


def checksum(payload: List[int]) -> int:
    return (~sum(payload)) & 0xFF


def build_packet(servo_id: int, command: int, params=None) -> bytearray:
    if params is None:
        params = []
    packet = [HEADER, HEADER, servo_id, len(params) + 3, command] + params
    packet.append(checksum(packet[2:]))
    return bytearray(packet)


def send_led(ser: serial.Serial, servo_id: int, state: bool):
    pkt = build_packet(servo_id, CMD_LED, [1 if state else 0])
    ser.write(pkt)
    ser.flush()
    print(f" → {ID_TO_NAME.get(servo_id, 'id'+str(servo_id))}: LED {'ON' if state else 'OFF'} ({[hex(b) for b in pkt]})")


def probe_servo(ser: serial.Serial, servo_id: int, timeout=0.15) -> bool:
    # Try a read-position command to elicit a reply (if supported)
    pkt = build_packet(servo_id, CMD_READ_POS)
    ser.reset_input_buffer()
    ser.write(pkt)
    ser.flush()
    start = time.time()
    buf = bytearray()
    while time.time() - start < timeout:
        if ser.in_waiting:
            buf.extend(ser.read(ser.in_waiting))
            # Minimal check for header and length plausibility
            if len(buf) >= 6 and 0x55 in buf[:-1]:
                # Not strictly parsing—any response implies presence
                return True
        time.sleep(0.01)
    return False


def scan_ids(ser: serial.Serial, id_range=range(1, 13)) -> List[int]:
    print("Scanning IDs 1-12 for responsive servos...")
    found = []
    for sid in id_range:
        present = probe_servo(ser, sid)
        status = 'FOUND' if present else '----'
        name = ID_TO_NAME.get(sid, '')
        print(f"  ID {sid:2d} {name:12s} : {status}")
        if present:
            found.append(sid)
        time.sleep(0.03)
    print(f"Scan complete. {len(found)} responsive servo(s).")
    return found


def show_status(ser: serial.Serial, ids: List[int]):
    print("\nCurrent joint mapping:")
    for name, sid in JOINT_ID_MAP.items():
        mark = '✓' if sid in ids else '!'  # '!' means not detected in last scan
        print(f"  {name:12s} -> ID {sid:2d} {mark}")


def interactive_loop(port: str):
    try:
        ser = serial.Serial(port, DEFAULT_BAUD, timeout=0.2)
        time.sleep(0.3)
    except Exception as e:
        print(f"Failed to open serial port {port}: {e}")
        return

    print("Connected on", port)
    detected = scan_ids(ser)
    show_status(ser, detected)

    print("\nCommands:")
    print("  on <joint|id>       Turn LED on for joint/ID")
    print("  off <joint|id>      Turn LED off")
    print("  all_on              Turn all mapped LEDs on")
    print("  all_off             Turn all mapped LEDs off")
    print("  blink <n> <ms>      Blink all LEDs n times (default n=3 ms=300)")
    print("  scan                Re-scan IDs 1-12")
    print("  map                 Show joint mapping status")
    print("  help                Show commands")
    print("  quit                Exit")

    def resolve_target(token: str) -> int:
        if token.isdigit():
            return int(token)
        return JOINT_ID_MAP.get(token, -1)

    try:
        while True:
            line = input("M1-LED> ").strip().lower()
            if not line:
                continue
            parts = line.split()
            cmd = parts[0]

            if cmd in ('quit', 'exit', 'q'):
                break
            elif cmd == 'help':
                print("(See command list above)")
            elif cmd == 'scan':
                detected = scan_ids(ser)
            elif cmd == 'map':
                show_status(ser, detected)
            elif cmd == 'on' and len(parts) >= 2:
                sid = resolve_target(parts[1])
                if sid > 0:
                    send_led(ser, sid, True)
                else:
                    print("Unknown joint/ID")
            elif cmd == 'off' and len(parts) >= 2:
                sid = resolve_target(parts[1])
                if sid > 0:
                    send_led(ser, sid, False)
                else:
                    print("Unknown joint/ID")
            elif cmd == 'all_on':
                for sid in JOINT_ID_MAP.values():
                    send_led(ser, sid, True)
            elif cmd == 'all_off':
                for sid in JOINT_ID_MAP.values():
                    send_led(ser, sid, False)
            elif cmd == 'blink':
                n = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 3
                ms = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 300
                interval = ms / 1000.0
                print(f"Blinking all LEDs {n} times @ {ms} ms interval")
                for _ in range(n):
                    for sid in JOINT_ID_MAP.values():
                        send_led(ser, sid, True)
                    time.sleep(interval)
                    for sid in JOINT_ID_MAP.values():
                        send_led(ser, sid, False)
                    time.sleep(interval)
            else:
                print("Unknown command. Type 'help' for list.")
    except KeyboardInterrupt:
        print("\nInterrupted.")
    finally:
        ser.close()
        print("Disconnected.")


def main():
    port = DEFAULT_PORT
    if len(sys.argv) > 1:
        port = sys.argv[1]

    print("RoArm-M1 LED Control")
    print(f"Port: {port}")
    print("Edit JOINT_ID_MAP in this script to match your servo IDs.")
    interactive_loop(port)

if __name__ == '__main__':
    main()
