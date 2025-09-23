#!/usr/bin/env python3
"""
RoArm-M2 Quick LED & Torque Toggle Utility

Turns a specified serial bus servo LED ON with torque ON (load) after first Enter,
then LED OFF with torque OFF (unload) after second Enter.

Usage:
    python servo_led_toggle.py                 # defaults
    python servo_led_toggle.py <port> <id>

Defaults:
    Port: /dev/tty.usbserial-110   (edit if different)
    ID:   1

Protocol packet: [0x55, 0x55, ID, LEN, CMD, PARAMS..., CHECKSUM]
Commands used:
    LED        CMD=0x04  params: [1|0]
    LOAD/TORQUE CMD=0x31 params: [1|0] (1=torque ON, 0=torque OFF)
Checksum: (~sum(bytes from ID through last param)) & 0xFF
"""

import sys
import time
import serial

HEADER = 0x55
CMD_LED = 0x04
CMD_LOAD = 0x31  # Torque enable/disable (load/unload)


def checksum(payload):
    return (~sum(payload)) & 0xFF


def build_packet(servo_id: int, command: int, params=None):
    if params is None:
        params = []
    length = 3 + len(params)  # ID, LEN, CMD, PARAMS, CHK (LEN counts from ID to last param incl CMD?)
    # For Waveshare protocol: Length = CMD + PARAM bytes + 3 (ID,LEN,CMD?) -> given existing code uses len(params)+3
    packet = [HEADER, HEADER, servo_id, len(params) + 3, command] + params
    packet.append(checksum(packet[2:]))
    return bytearray(packet)


def send_led(ser, servo_id: int, state: bool):
    pkt = build_packet(servo_id, CMD_LED, [1 if state else 0])
    ser.write(pkt)
    ser.flush()
    print(f"LED {'ON' if state else 'OFF'} packet: {[hex(b) for b in pkt]}")


def send_torque(ser, servo_id: int, enabled: bool):
    pkt = build_packet(servo_id, CMD_LOAD, [1 if enabled else 0])
    ser.write(pkt)
    ser.flush()
    print(f"Torque {'ON' if enabled else 'OFF'} packet: {[hex(b) for b in pkt]}")


def main():
    port = '/dev/tty.usbserial-110'
    servo_id = 1

    if len(sys.argv) > 1:
        port = sys.argv[1]
    if len(sys.argv) > 2:
        servo_id = int(sys.argv[2])

    print("RoArm-M2 LED & Torque Toggle")
    print(f"Port: {port}")
    print(f"Servo ID: {servo_id}")
    print("Press Enter: LED ON + Torque ON (load)")
    print("Press Enter again: LED OFF + Torque OFF (unload)")
    print("Ctrl+C to exit.")

    try:
        ser = serial.Serial(port, 115200, timeout=0.3)
        time.sleep(0.3)
    except Exception as e:
        print(f"Failed to open serial port: {e}")
        return

    try:
        input("\nReady? Press Enter to enable torque & LED ON...")
        send_torque(ser, servo_id, True)
        time.sleep(0.05)
        send_led(ser, servo_id, True)

        input("LED should be ON. Press Enter to disable torque & LED OFF...")
        send_led(ser, servo_id, False)
        time.sleep(0.05)
        send_torque(ser, servo_id, False)

        print("Done. You can re-run to test again.")
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        ser.close()


if __name__ == '__main__':
    main()
