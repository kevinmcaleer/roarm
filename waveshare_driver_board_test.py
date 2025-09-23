#!/usr/bin/env python3
"""
Waveshare Serial Bus Servo Driver Board Test Application
Specifically designed for the Waveshare Serial Bus Servo Driver Board
with integrated power supply and control circuit for ST/SC series servos
"""

import serial
import time
import threading
import sys

class WaveshareDriverBoardController:
    def __init__(self, port='/dev/tty.usbmodem5A460857121', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        
        # Driver board specifications
        self.servo_count = 2
        self.servo_ids = [1, 2]  # Default IDs
        
        # Common Waveshare driver board commands
        # These may differ from direct servo commands
        self.CMD_SERVO_MOVE = 0x03          # Move servo to position
        self.CMD_SERVO_READ_POS = 0x36      # Read current position
        self.CMD_SERVO_READ_TEMP = 0x3A     # Read temperature
        self.CMD_SERVO_LED = 0x04           # Control LED
        self.CMD_SERVO_MODE = 0x29          # Set servo mode
        self.CMD_SERVO_LOAD = 0x31          # Load/unload (torque control)
        self.CMD_SERVO_READ_VOLTAGE = 0x3E  # Read voltage
        self.CMD_PING = 0x01                # Ping command
        self.CMD_RESET = 0x06               # Reset servo
        
        # Driver board may need initialization
        self.board_initialized = False
        
    def connect(self):
        """Connect to Waveshare driver board"""
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(1)  # Longer delay for driver board initialization
            
            # Clear any existing data
            if self.ser.in_waiting > 0:
                self.ser.read_all()
                
            print(f"✅ Connected to Waveshare Driver Board at {self.port}")
            print(f"🔌 Board: Serial Bus Servo Driver with integrated power supply")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from driver board"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Disconnected from Waveshare Driver Board")
    
    def calculate_checksum(self, data):
        """Calculate checksum for driver board command packet"""
        return (~sum(data)) & 0xFF
    
    def send_command(self, servo_id, command, params=None, quiet=False, retries=3):
        """Send command to servo via driver board with retry logic"""
        if not self.ser or not self.ser.is_open:
            print("❌ Serial connection not available")
            return False
        
        if params is None:
            params = []
        
        # Waveshare driver board packet format: [0x55, 0x55, ID, Length, Command, Params..., Checksum]
        packet = [0x55, 0x55, servo_id, len(params) + 3, command] + params
        checksum = self.calculate_checksum(packet[2:])  # Skip headers
        packet.append(checksum)
        
        for attempt in range(retries):
            try:
                # Clear input buffer before sending
                if self.ser.in_waiting > 0:
                    self.ser.read_all()
                
                self.ser.write(bytearray(packet))
                self.ser.flush()  # Ensure data is sent
                
                if not quiet:
                    print(f"📤 Board→Servo{servo_id}: {[hex(x) for x in packet]} (attempt {attempt+1})")
                
                time.sleep(0.02)  # Slightly longer delay for driver board
                return True
                
            except Exception as e:
                if not quiet:
                    print(f"❌ Send error (attempt {attempt+1}): {e}")
                time.sleep(0.1)
        
        return False
    
    def read_response(self, timeout=1.0):
        """Read response from driver board with longer timeout"""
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
                                        print(f"📥 Board Response: {[hex(x) for x in packet]}")
                                        return packet
                
                time.sleep(0.01)
        except Exception as e:
            print(f"❌ Read error: {e}")
        
        return None
    
    def ping_servo(self, servo_id):
        """Ping servo to check if it's responding"""
        print(f"🏓 Pinging servo {servo_id}...")
        if self.send_command(servo_id, self.CMD_PING):
            response = self.read_response(timeout=0.5)
            if response:
                print(f"✅ Servo {servo_id} responded to ping")
                return True
            else:
                print(f"❌ Servo {servo_id} did not respond to ping")
                return False
        return False
    
    def initialize_driver_board(self):
        """Initialize the driver board (if needed)"""
        print("🔄 Initializing Waveshare Driver Board...")
        
        # Some driver boards need a reset or initialization sequence
        time.sleep(0.5)
        
        # Try to ping both servos to check basic communication
        success_count = 0
        for servo_id in self.servo_ids:
            if self.ping_servo(servo_id):
                success_count += 1
        
        if success_count > 0:
            print(f"✅ Driver board initialized - {success_count}/{len(self.servo_ids)} servos responding")
            self.board_initialized = True
            return True
        else:
            print("⚠️  Driver board connected but no servos responding")
            return False
    
    def move_servo(self, servo_id, position, speed=500):
        """Move servo to position via driver board"""
        # Validate ranges (assuming SC09 specs)
        position = max(0, min(1000, position))
        speed = max(1, min(1500, speed))
        
        print(f"🎯 Moving servo {servo_id} to position {position} at speed {speed}")
        
        # Position and speed are 16-bit little endian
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
            else:
                print(f"❌ No position response from servo {servo_id}")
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
            else:
                print(f"❌ No temperature response from servo {servo_id}")
        return None
    
    def read_voltage(self, servo_id):
        """Read servo input voltage"""
        print(f"⚡ Reading voltage of servo {servo_id}")
        if self.send_command(servo_id, self.CMD_SERVO_READ_VOLTAGE):
            response = self.read_response()
            if response and len(response) >= 7:
                # Voltage is typically in mV, convert to V
                voltage_mv = response[5] | (response[6] << 8)
                voltage_v = voltage_mv / 1000.0
                print(f"⚡ Servo {servo_id} voltage: {voltage_v:.2f}V")
                return voltage_v
            else:
                print(f"❌ No voltage response from servo {servo_id}")
        return None
    
    def set_led(self, servo_id, enabled=True):
        """Control servo LED"""
        led_state = 1 if enabled else 0
        print(f"💡 Setting servo {servo_id} LED: {'ON' if enabled else 'OFF'}")
        return self.send_command(servo_id, self.CMD_SERVO_LED, [led_state])
    
    def load_unload(self, servo_id, load=True):
        """Load/unload servo (enable/disable torque)"""
        load_state = 1 if load else 0
        action = "LOAD (torque ON)" if load else "UNLOAD (torque OFF)"
        print(f"🔧 Servo {servo_id}: {action}")
        return self.send_command(servo_id, self.CMD_SERVO_LOAD, [load_state])
    
    def scan_servos(self):
        """Scan for available servos on driver board"""
        print("\n🔍 Scanning for servos via driver board (IDs 1-16)...")
        found_servos = []
        
        for servo_id in range(1, 17):
            print(f"   Checking ID {servo_id}...", end=" ")
            
            # Try ping first
            if self.send_command(servo_id, self.CMD_PING, quiet=True):
                response = self.read_response(timeout=0.3)
                if response:
                    found_servos.append(servo_id)
                    print("✅ Ping OK")
                    continue
            
            # If ping fails, try position read
            if self.send_command(servo_id, self.CMD_SERVO_READ_POS, quiet=True):
                response = self.read_response(timeout=0.3)
                if response:
                    found_servos.append(servo_id)
                    print("✅ Position read OK")
                else:
                    print("❌ No response")
            else:
                print("❌ Send failed")
            
            time.sleep(0.1)
        
        print(f"\n📋 Found servos via driver board: {found_servos}")
        if found_servos:
            self.servo_ids = found_servos
            print(f"🎯 Using servos: {self.servo_ids}")
        
        return found_servos
    
    def test_driver_board_functions(self):
        """Test driver board and servo functions"""
        print("\n🧪 WAVESHARE DRIVER BOARD TEST SUITE")
        print("=" * 50)
        
        # Initialize driver board
        if not self.initialize_driver_board():
            print("⚠️  Driver board initialization had issues, but continuing...")
        
        # Scan for servos
        found_servos = self.scan_servos()
        if not found_servos:
            print("❌ No servos found via driver board!")
            print("\n💡 Troubleshooting:")
            print("  • Check driver board power (integrated power supply)")
            print("  • Verify servo connections to driver board")
            print("  • Check servo IDs (may need programming)")
            print("  • Try different baud rates")
            return
        
        # Test each found servo
        for servo_id in found_servos:
            print(f"\n🔧 Testing Servo {servo_id} via Driver Board")
            print("-" * 40)
            
            # Test ping
            self.ping_servo(servo_id)
            
            # Test LED control
            print("💡 Testing LED control...")
            self.set_led(servo_id, True)
            time.sleep(0.5)
            self.set_led(servo_id, False)
            time.sleep(0.5)
            
            # Load servo (enable torque)
            print("🔧 Loading servo (enabling torque)...")
            self.load_unload(servo_id, True)
            time.sleep(0.5)
            
            # Read diagnostics
            print("📊 Reading servo diagnostics...")
            current_pos = self.read_position(servo_id)
            temp = self.read_temperature(servo_id)
            voltage = self.read_voltage(servo_id)
            
            # Test movement
            print("🎯 Testing movement sequence...")
            test_positions = [200, 500, 800, 500]
            
            for i, pos in enumerate(test_positions):
                print(f"   Step {i+1}/{len(test_positions)}: Moving to {pos}")
                self.move_servo(servo_id, pos, 300)
                time.sleep(2)  # Wait for movement
                
                # Read actual position
                actual_pos = self.read_position(servo_id)
                if actual_pos is not None:
                    error = abs(actual_pos - pos)
                    status = "✅" if error < 30 else "⚠️"
                    print(f"   {status} Target: {pos}, Actual: {actual_pos}, Error: {error}")
                time.sleep(0.5)
            
            # Unload servo
            print("🔧 Unloading servo (disabling torque)...")
            self.load_unload(servo_id, False)
            time.sleep(1)
            
            if servo_id != found_servos[-1]:
                print("\n" + "="*20 + " NEXT SERVO " + "="*20)
    
    def interactive_control(self):
        """Interactive driver board control"""
        print("\n🎮 WAVESHARE DRIVER BOARD INTERACTIVE CONTROL")
        print("=" * 55)
        print("Commands:")
        print("  m <id> <pos> [speed]  - Move servo (pos: 0-1000, speed: 1-1500)")
        print("  r <id>                - Read position")
        print("  t <id>                - Read temperature")
        print("  v <id>                - Read voltage")
        print("  led <id> <on/off>     - Control LED")
        print("  load <id> <on/off>    - Load/unload (torque)")
        print("  ping <id>             - Ping servo")
        print("  scan                  - Scan for servos")
        print("  test                  - Run full test")
        print("  init                  - Re-initialize driver board")
        print("  q                     - Quit")
        
        while True:
            try:
                cmd = input("\nBoard> ").strip().lower().split()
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
                elif cmd[0] == 'v' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.read_voltage(servo_id)
                elif cmd[0] == 'led' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    led_on = cmd[2].lower() in ['on', '1', 'true']
                    self.set_led(servo_id, led_on)
                elif cmd[0] == 'load' and len(cmd) >= 3:
                    servo_id = int(cmd[1])
                    load_on = cmd[2].lower() in ['on', '1', 'true']
                    self.load_unload(servo_id, load_on)
                elif cmd[0] == 'ping' and len(cmd) >= 2:
                    servo_id = int(cmd[1])
                    self.ping_servo(servo_id)
                elif cmd[0] == 'scan':
                    self.scan_servos()
                elif cmd[0] == 'test':
                    self.test_driver_board_functions()
                elif cmd[0] == 'init':
                    self.initialize_driver_board()
                else:
                    print("❌ Invalid command")
                    
            except (ValueError, IndexError):
                print("❌ Invalid command format")
            except KeyboardInterrupt:
                break
    
    def run_tests(self):
        """Run all driver board tests"""
        if not self.connect():
            return
        
        try:
            print("🚀 Waveshare Serial Bus Servo Driver Board Test Suite")
            print("=" * 60)
            
            # Run comprehensive tests
            self.test_driver_board_functions()
            
            # Enter interactive mode
            print("\n🎮 Entering interactive mode...")
            self.interactive_control()
            
        except KeyboardInterrupt:
            print("\n⏹️ Test interrupted by user")
        finally:
            self.disconnect()

def main():
    print("🤖 Waveshare Serial Bus Servo Driver Board Test")
    print("🔌 Board: Integrated power supply & control circuit")
    print("🎯 Compatible: ST/SC Series Serial Bus Servos")
    print(f"📡 Default port: /dev/tty.usbmodem5A460857121")
    
    # Allow port override
    port = '/dev/tty.usbmodem5A460857121'
    if len(sys.argv) > 1:
        port = sys.argv[1]
    
    controller = WaveshareDriverBoardController(port=port)
    controller.run_tests()

if __name__ == "__main__":
    main()