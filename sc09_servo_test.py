#!/usr/bin/env python3
"""
Waveshare SC09 Serial Servo Test Application
Specifically designed for SC09 servo model with correct specifications
"""

import serial
import time
import threading
import sys

class SC09ServoController:
    def __init__(self, port='/dev/tty.usbmodem5A460857121', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        
        # SC09 Servo Specifications
        self.servo_count = 2
        self.servo_ids = [1, 2]  # Default IDs
        
        # SC09 Specifications
        self.voltage_range = (6.0, 12.6)  # 6V-12.6V operating voltage
        self.position_range = (0, 1000)   # 0-1000 position range
        self.speed_range = (1, 1500)      # Speed range
        self.temp_range = (-20, 85)       # Operating temperature °C
        
        # SC09 Command set (Waveshare protocol)
        self.CMD_SERVO_MOVE = 0x03          # Move servo to position
        self.CMD_SERVO_READ_POS = 0x36      # Read current position
        self.CMD_SERVO_READ_TEMP = 0x3A     # Read temperature
        self.CMD_SERVO_LED = 0x04           # Control LED
        self.CMD_SERVO_MODE = 0x29          # Set servo mode
        self.CMD_SERVO_MOTOR_MODE = 0x2A    # Motor mode
        self.CMD_SERVO_LOAD = 0x31          # Load/unload
        self.CMD_SERVO_READ_VOLTAGE = 0x3E  # Read voltage
        
    def connect(self):
        """Connect to SC09 servo controller"""
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(0.5)
            print(f"✅ Connected to SC09 servos at {self.port}")
            print(f"🔧 SC09 Specs: {self.voltage_range[0]}-{self.voltage_range[1]}V, Position: {self.position_range[0]}-{self.position_range[1]}")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from servo controller"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Disconnected from SC09 controller")
    
    def calculate_checksum(self, data):
        """Calculate checksum for SC09 command packet"""
        return (~sum(data)) & 0xFF
    
    def send_command(self, servo_id, command, params=None, quiet=False):
        """Send command to SC09 servo"""
        if not self.ser or not self.ser.is_open:
            print("❌ Serial connection not available")
            return False
        
        if params is None:
            params = []
        
        # SC09 packet format: [0x55, 0x55, ID, Length, Command, Params..., Checksum]
        packet = [0x55, 0x55, servo_id, len(params) + 3, command] + params
        checksum = self.calculate_checksum(packet[2:])  # Skip headers
        packet.append(checksum)
        
        try:
            self.ser.write(bytearray(packet))
            if not quiet:
                print(f"📤 SC09-{servo_id}: {[hex(x) for x in packet]}")
            time.sleep(0.01)  # Small delay between commands
            return True
        except Exception as e:
            print(f"❌ Send error: {e}")
            return False
    
    def read_response(self, timeout=0.5):
        """Read response from SC09 servo"""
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
    
    def move_servo_sc09(self, servo_id, position, speed=500):
        """Move SC09 servo to position with speed"""
        # Validate SC09 ranges
        position = max(self.position_range[0], min(self.position_range[1], position))
        speed = max(self.speed_range[0], min(self.speed_range[1], speed))
        
        print(f"🎯 SC09-{servo_id}: Moving to {position} at speed {speed}")
        
        # Position and speed are 16-bit little endian
        pos_low = position & 0xFF
        pos_high = (position >> 8) & 0xFF
        speed_low = speed & 0xFF
        speed_high = (speed >> 8) & 0xFF
        
        params = [pos_low, pos_high, speed_low, speed_high]
        return self.send_command(servo_id, self.CMD_SERVO_MOVE, params)
    
    def read_position_sc09(self, servo_id):
        """Read current position of SC09 servo"""
        print(f"📖 SC09-{servo_id}: Reading position")
        if self.send_command(servo_id, self.CMD_SERVO_READ_POS):
            response = self.read_response()
            if response and len(response) >= 7:
                # Position is in bytes 5-6 (little endian)
                position = response[5] | (response[6] << 8)
                print(f"📍 SC09-{servo_id} position: {position}")
                return position
        return None
    
    def read_temperature_sc09(self, servo_id):
        """Read SC09 servo temperature"""
        print(f"🌡️ SC09-{servo_id}: Reading temperature")
        if self.send_command(servo_id, self.CMD_SERVO_READ_TEMP):
            response = self.read_response()
            if response and len(response) >= 6:
                temp = response[5]
                print(f"🌡️ SC09-{servo_id} temp: {temp}°C (range: {self.temp_range[0]}°C to {self.temp_range[1]}°C)")
                return temp
        return None
    
    def read_voltage_sc09(self, servo_id):
        """Read SC09 servo input voltage"""
        print(f"⚡ SC09-{servo_id}: Reading voltage")
        if self.send_command(servo_id, self.CMD_SERVO_READ_VOLTAGE):
            response = self.read_response()
            if response and len(response) >= 7:
                # Voltage is typically in mV, convert to V
                voltage_mv = response[5] | (response[6] << 8)
                voltage_v = voltage_mv / 1000.0
                print(f"⚡ SC09-{servo_id} voltage: {voltage_v:.2f}V (range: {self.voltage_range[0]}-{self.voltage_range[1]}V)")
                return voltage_v
        return None
    
    def set_led_sc09(self, servo_id, enabled=True):
        """Control SC09 servo LED"""
        led_state = 1 if enabled else 0
        print(f"💡 SC09-{servo_id}: LED {'ON' if enabled else 'OFF'}")
        return self.send_command(servo_id, self.CMD_SERVO_LED, [led_state])
    
    def load_unload_sc09(self, servo_id, load=True):
        """Load/unload SC09 servo (enable/disable torque)"""
        load_state = 1 if load else 0
        action = "LOAD (torque ON)" if load else "UNLOAD (torque OFF)"
        print(f"🔧 SC09-{servo_id}: {action}")
        return self.send_command(servo_id, self.CMD_SERVO_LOAD, [load_state])
    
    def test_sc09_functions(self):
        """Test all SC09 functions"""
        print("\n🧪 SC09 SERVO COMPREHENSIVE TEST")
        print("=" * 50)
        
        for servo_id in self.servo_ids:
            print(f"\n🔧 Testing SC09 Servo ID {servo_id}")
            print("-" * 35)
            
            # Test LED control
            print("💡 Testing LED control...")
            self.set_led_sc09(servo_id, True)
            time.sleep(0.5)
            self.set_led_sc09(servo_id, False)
            time.sleep(0.5)
            
            # Test load/unload
            print("🔧 Testing load/unload...")
            self.load_unload_sc09(servo_id, True)   # Load (enable torque)
            time.sleep(0.5)
            
            # Read diagnostics
            print("📊 Reading servo diagnostics...")
            current_pos = self.read_position_sc09(servo_id)
            temp = self.read_temperature_sc09(servo_id)
            voltage = self.read_voltage_sc09(servo_id)
            
            # Test movement sequence
            print("🎯 Testing movement sequence...")
            test_positions = [100, 300, 500, 700, 900, 500]  # SC09 range: 0-1000
            
            for i, pos in enumerate(test_positions):
                print(f"   Step {i+1}/{len(test_positions)}: Position {pos}")
                self.move_servo_sc09(servo_id, pos, 300)
                time.sleep(1.5)  # Wait for movement
                
                # Read actual position
                actual_pos = self.read_position_sc09(servo_id)
                if actual_pos is not None:
                    error = abs(actual_pos - pos)
                    status = "✅" if error < 20 else "⚠️"
                    print(f"   {status} Target: {pos}, Actual: {actual_pos}, Error: {error}")
                time.sleep(0.5)
            
            # Test unload
            print("🔧 Unloading servo (torque off)...")
            self.load_unload_sc09(servo_id, False)
            time.sleep(1)
    
    def sc09_stress_test(self):
        """Stress test for SC09 servos"""
        print("\n💪 SC09 STRESS TEST")
        print("=" * 30)
        
        print("⚠️  This will run continuous movement for 30 seconds")
        print("   Watch for overheating, current draw, and performance")
        
        input("Press Enter to start stress test (Ctrl+C to skip)...")
        
        start_time = time.time()
        cycle_count = 0
        
        try:
            while time.time() - start_time < 30:  # 30 second test
                cycle_count += 1
                print(f"🔄 Stress cycle {cycle_count}")
                
                # Move both servos in opposite directions
                self.move_servo_sc09(1, 200, 800)  # Fast movement
                self.move_servo_sc09(2, 800, 800)
                time.sleep(0.8)
                
                self.move_servo_sc09(1, 800, 800)
                self.move_servo_sc09(2, 200, 800)
                time.sleep(0.8)
                
                # Check temperature every 10 cycles
                if cycle_count % 5 == 0:
                    temp1 = self.read_temperature_sc09(1)
                    temp2 = self.read_temperature_sc09(2)
                    if temp1 and temp1 > 60:
                        print("⚠️  Servo 1 getting hot!")
                    if temp2 and temp2 > 60:
                        print("⚠️  Servo 2 getting hot!")
                        
        except KeyboardInterrupt:
            print("\n⏹️ Stress test stopped by user")
        
        print(f"✅ Stress test complete: {cycle_count} cycles")
        
        # Final temperature check
        print("🌡️ Final temperature check:")
        self.read_temperature_sc09(1)
        self.read_temperature_sc09(2)
    
    def interactive_sc09_control(self):
        """Interactive SC09 control"""
        print("\n🎮 SC09 INTERACTIVE CONTROL")
        print("=" * 40)
        print("SC09 Commands:")
        print("  m <id> <pos> [speed]  - Move (pos: 0-1000, speed: 1-1500)")
        print("  r <id>                - Read position")
        print("  t <id>                - Read temperature")
        print("  v <id>                - Read voltage")
        print("  led <id> <on/off>     - Control LED")
        print("  load <id> <on/off>    - Load/unload (torque)")
        print("  scan                  - Scan for servos")
        print("  test                  - Run full test")
        print("  stress                - Run stress test")
        print("  q                     - Quit")
        
        while True:
            try:
                cmd = input("\nSC09> ").strip().lower().split()
                if not cmd:
                    continue
                
                if cmd[0] == 'q':
                    break
                elif cmd[0] == 'm' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    position = int(cmd[2])
                    speed = int(cmd[3]) if len(cmd) > 3 else 500
                    self.move_servo_sc09(servo_id, position, speed)
                elif cmd[0] == 'r' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.read_position_sc09(servo_id)
                elif cmd[0] == 't' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.read_temperature_sc09(servo_id)
                elif cmd[0] == 'v' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.read_voltage_sc09(servo_id)
                elif cmd[0] == 'led' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    led_on = cmd[2].lower() in ['on', '1', 'true']
                    self.set_led_sc09(servo_id, led_on)
                elif cmd[0] == 'load' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    load_on = cmd[2].lower() in ['on', '1', 'true']
                    self.load_unload_sc09(servo_id, load_on)
                elif cmd[0] == 'scan':
                    self.scan_sc09_servos()
                elif cmd[0] == 'test':
                    self.test_sc09_functions()
                elif cmd[0] == 'stress':
                    self.sc09_stress_test()
                else:
                    print("❌ Invalid command")
                    
            except (ValueError, IndexError):
                print("❌ Invalid command format")
            except KeyboardInterrupt:
                break
    
    def scan_sc09_servos(self):
        """Scan for SC09 servos"""
        print("\n🔍 Scanning for SC09 servos (IDs 1-16)...")
        found_servos = []
        
        for servo_id in range(1, 17):  # SC09 supports IDs 1-254, but test 1-16
            print(f"   Checking SC09 ID {servo_id}...", end=" ")
            if self.send_command(servo_id, self.CMD_SERVO_READ_POS, quiet=True):
                response = self.read_response(timeout=0.3)
                if response:
                    found_servos.append(servo_id)
                    print("✅ Found")
                    # Also read voltage to confirm power
                    if self.send_command(servo_id, self.CMD_SERVO_READ_VOLTAGE, quiet=True):
                        v_response = self.read_response(timeout=0.2)
                        if v_response and len(v_response) >= 7:
                            voltage_mv = v_response[5] | (v_response[6] << 8)
                            voltage_v = voltage_mv / 1000.0
                            print(f"      Power: {voltage_v:.2f}V")
                else:
                    print("❌ No response")
            else:
                print("❌ Send failed")
            time.sleep(0.1)
        
        print(f"\n📋 Found SC09 servos: {found_servos}")
        if found_servos:
            self.servo_ids = found_servos[:2]  # Use first two found servos
            print(f"🎯 Using SC09 servos: {self.servo_ids}")
    
    def run_sc09_tests(self):
        """Run all SC09 tests"""
        if not self.connect():
            return
        
        try:
            print("🚀 Waveshare SC09 Serial Servo Test Suite")
            print("=" * 50)
            
            # Scan for servos first
            self.scan_sc09_servos()
            
            if not self.servo_ids:
                print("❌ No SC09 servos found!")
                print("\n💡 Troubleshooting:")
                print("  • Check power supply (6V-12.6V)")
                print("  • Verify servo IDs (default: 1, 2)")
                print("  • Check wiring and connections")
                return
            
            # Run comprehensive tests
            self.test_sc09_functions()
            
            # Interactive control
            print("\n🎮 Entering interactive mode...")
            self.interactive_sc09_control()
            
        except KeyboardInterrupt:
            print("\n⏹️ SC09 test interrupted by user")
        finally:
            self.disconnect()

def main():
    print("🤖 Waveshare SC09 Serial Servo Test Application")
    print("Default port: /dev/tty.usbmodem5A460857121")
    print("SC09 Power: 6V-12.6V, Position: 0-1000, Speed: 1-1500")
    
    # Allow port override
    port = '/dev/tty.usbmodem5A460857121'
    if len(sys.argv) > 1:
        port = sys.argv[1]
    
    controller = SC09ServoController(port=port)
    controller.run_sc09_tests()

if __name__ == "__main__":
    main()