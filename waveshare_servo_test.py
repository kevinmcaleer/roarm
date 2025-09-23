#!/usr/bin/env python3
"""
Waveshare Serial Servo Driver Test Application
Tests basic servo control functions with two connected servos
"""

import serial
import time
import threading
import sys

class WaveshareServoController:
    def __init__(self, port='/dev/tty.usbmodem5A460857121', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        
        # Servo parameters
        self.servo_count = 2
        self.servo_ids = [1, 2]  # Default IDs for two servos
        
        # Command constants (based on Waveshare protocol)
        self.CMD_SERVO_MOVE = 0x03
        self.CMD_SERVO_READ_POS = 0x36
        self.CMD_SERVO_READ_TEMP = 0x3A
        self.CMD_SERVO_LED = 0x04
        self.CMD_SERVO_MODE = 0x29
        
    def connect(self):
        """Connect to servo controller"""
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(0.5)
            print(f"✅ Connected to Waveshare servo controller at {self.port}")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from servo controller"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Disconnected from servo controller")
    
    def calculate_checksum(self, data):
        """Calculate checksum for command packet"""
        return (~sum(data)) & 0xFF
    
    def send_command(self, servo_id, command, params=None):
        """Send command to servo"""
        if not self.ser or not self.ser.is_open:
            print("❌ Serial connection not available")
            return False
        
        if params is None:
            params = []
        
        # Build packet: [Header, Header, ID, Length, Command, Params..., Checksum]
        packet = [0x55, 0x55, servo_id, len(params) + 3, command] + params
        checksum = self.calculate_checksum(packet[2:])  # Skip headers
        packet.append(checksum)
        
        try:
            self.ser.write(bytearray(packet))
            print(f"📤 Sent to servo {servo_id}: {[hex(x) for x in packet]}")
            time.sleep(0.01)  # Small delay between commands
            return True
        except Exception as e:
            print(f"❌ Send error: {e}")
            return False
    
    def read_response(self, timeout=1.0):
        """Read response from servo"""
        if not self.ser or not self.ser.is_open:
            return None
        
        start_time = time.time()
        buffer = []
        
        try:
            while time.time() - start_time < timeout:
                if self.ser.in_waiting > 0:
                    data = self.ser.read(self.ser.in_waiting)
                    buffer.extend(data)
                    
                    # Look for complete packet (starts with 0x55 0x55)
                    if len(buffer) >= 6:
                        for i in range(len(buffer) - 1):
                            if buffer[i] == 0x55 and buffer[i + 1] == 0x55:
                                # Found header, check if we have complete packet
                                if i + 3 < len(buffer):
                                    length = buffer[i + 3]
                                    if i + length + 2 <= len(buffer):
                                        packet = buffer[i:i + length + 2]
                                        print(f"📥 Response: {[hex(x) for x in packet]}")
                                        return packet
                
                time.sleep(0.01)
        except Exception as e:
            print(f"❌ Read error: {e}")
        
        return None
    
    def move_servo(self, servo_id, position, speed=500):
        """Move servo to position (0-1000) with given speed"""
        print(f"🎯 Moving servo {servo_id} to position {position} at speed {speed}")
        
        # Position and speed are 16-bit values (little endian)
        pos_low = position & 0xFF
        pos_high = (position >> 8) & 0xFF
        speed_low = speed & 0xFF
        speed_high = (speed >> 8) & 0xFF
        
        params = [pos_low, pos_high, speed_low, speed_high]
        return self.send_command(servo_id, self.CMD_SERVO_MOVE, params)
    
    def read_position(self, servo_id):
        """Read current position of servo"""
        print(f"📖 Reading position of servo {servo_id}")
        if self.send_command(servo_id, self.CMD_SERVO_READ_POS):
            response = self.read_response()
            if response and len(response) >= 7:
                # Position is in bytes 5-6 (little endian)
                position = response[5] | (response[6] << 8)
                print(f"📍 Servo {servo_id} position: {position}")
                return position
        return None
    
    def read_temperature(self, servo_id):
        """Read servo temperature"""
        print(f"🌡️ Reading temperature of servo {servo_id}")
        if self.send_command(servo_id, self.CMD_SERVO_READ_TEMP):
            response = self.read_response()
            if response and len(response) >= 6:
                temp = response[5]
                print(f"🌡️ Servo {servo_id} temperature: {temp}°C")
                return temp
        return None
    
    def set_led(self, servo_id, enabled=True):
        """Turn servo LED on/off"""
        led_state = 1 if enabled else 0
        print(f"💡 Setting servo {servo_id} LED: {'ON' if enabled else 'OFF'}")
        return self.send_command(servo_id, self.CMD_SERVO_LED, [led_state])
    
    def test_basic_functions(self):
        """Test basic servo functions"""
        print("\n🧪 Testing Basic Servo Functions")
        print("=" * 50)
        
        for servo_id in self.servo_ids:
            print(f"\n🔧 Testing Servo ID {servo_id}")
            print("-" * 30)
            
            # Test LED
            self.set_led(servo_id, True)
            time.sleep(0.5)
            self.set_led(servo_id, False)
            time.sleep(0.5)
            
            # Test position reading
            current_pos = self.read_position(servo_id)
            
            # Test temperature reading
            temp = self.read_temperature(servo_id)
            
            # Test movement
            print(f"🎯 Testing movement for servo {servo_id}")
            positions = [200, 500, 800, 500]  # Test sequence
            
            for pos in positions:
                self.move_servo(servo_id, pos, 300)
                time.sleep(1)
                # Read position after movement
                actual_pos = self.read_position(servo_id)
                if actual_pos is not None:
                    error = abs(actual_pos - pos)
                    print(f"   Target: {pos}, Actual: {actual_pos}, Error: {error}")
                time.sleep(0.5)
    
    def test_synchronized_movement(self):
        """Test moving both servos simultaneously"""
        print("\n🤝 Testing Synchronized Movement")
        print("=" * 40)
        
        # Move both servos to different positions
        test_sequences = [
            [(200, 800), (500, 500), (800, 200), (500, 500)],
        ]
        
        for sequence in test_sequences:
            print(f"🎭 Running sequence: {sequence}")
            
            for positions in sequence:
                print(f"   Moving to positions: Servo 1→{positions[0]}, Servo 2→{positions[1]}")
                
                # Send commands to both servos quickly
                self.move_servo(1, positions[0], 400)
                self.move_servo(2, positions[1], 400)
                
                time.sleep(2)  # Wait for movement to complete
                
                # Read actual positions
                pos1 = self.read_position(1)
                pos2 = self.read_position(2)
                print(f"   Actual positions: Servo 1={pos1}, Servo 2={pos2}")
                
                time.sleep(0.5)
    
    def interactive_control(self):
        """Interactive servo control"""
        print("\n🎮 Interactive Servo Control")
        print("=" * 35)
        print("Commands:")
        print("  m <servo_id> <position> [speed] - Move servo")
        print("  r <servo_id>                    - Read position")
        print("  t <servo_id>                    - Read temperature")
        print("  l <servo_id> <on/off>           - Control LED")
        print("  scan                            - Scan for servos")
        print("  test                            - Run test sequence")
        print("  q                               - Quit")
        
        while True:
            try:
                cmd = input("\nServo> ").strip().lower().split()
                if not cmd:
                    continue
                
                if cmd[0] == 'q':
                    break
                elif cmd[0] == 'm' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    position = int(cmd[2])
                    speed = int(cmd[3]) if len(cmd) > 3 else 500
                    self.move_servo(servo_id, position, speed)
                elif cmd[0] == 'r' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.read_position(servo_id)
                elif cmd[0] == 't' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.read_temperature(servo_id)
                elif cmd[0] == 'l' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    led_on = cmd[2].lower() in ['on', '1', 'true']
                    self.set_led(servo_id, led_on)
                elif cmd[0] == 'scan':
                    self.scan_servos()
                elif cmd[0] == 'test':
                    self.test_basic_functions()
                else:
                    print("❌ Invalid command")
                    
            except (ValueError, IndexError):
                print("❌ Invalid command format")
            except KeyboardInterrupt:
                break
    
    def scan_servos(self):
        """Scan for available servos"""
        print("\n🔍 Scanning for servos (IDs 1-10)...")
        found_servos = []
        
        for servo_id in range(1, 11):
            print(f"   Checking ID {servo_id}...", end=" ")
            if self.send_command(servo_id, self.CMD_SERVO_READ_POS):
                response = self.read_response(timeout=0.2)
                if response:
                    found_servos.append(servo_id)
                    print("✅ Found")
                else:
                    print("❌ No response")
            else:
                print("❌ Send failed")
            time.sleep(0.1)
        
        print(f"\n📋 Found servos: {found_servos}")
        if found_servos:
            self.servo_ids = found_servos[:2]  # Use first two found servos
            print(f"🎯 Using servos: {self.servo_ids}")
    
    def run_tests(self):
        """Run all tests"""
        if not self.connect():
            return
        
        try:
            print("🚀 Waveshare Serial Servo Test Application")
            print("=" * 55)
            
            # Scan for servos first
            self.scan_servos()
            
            if not self.servo_ids:
                print("❌ No servos found! Check connections and IDs.")
                return
            
            # Run basic tests
            self.test_basic_functions()
            
            # Test synchronized movement
            if len(self.servo_ids) >= 2:
                self.test_synchronized_movement()
            
            # Interactive control
            print("\n🎮 Entering interactive mode...")
            self.interactive_control()
            
        except KeyboardInterrupt:
            print("\n⏹️ Test interrupted by user")
        finally:
            self.disconnect()

def main():
    print("🔧 Waveshare Serial Servo Driver Test")
    print("Default port: /dev/tty.usbmodem5A460857121")
    print("Default baud: 115200")
    
    # Allow port override
    port = '/dev/tty.usbmodem5A460857121'
    if len(sys.argv) > 1:
        port = sys.argv[1]
    
    controller = WaveshareServoController(port=port)
    controller.run_tests()

if __name__ == "__main__":
    main()