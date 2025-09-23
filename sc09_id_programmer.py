#!/usr/bin/env python3
"""
SC09 Servo ID Programming and Detection Tool
For brand new SC09 servos that need ID configuration
"""

import serial
import time
import sys

class SC09IDProgrammer:
    def __init__(self, port='/dev/tty.usbmodem5A460857121', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        
        # SC09 Commands
        self.CMD_SERVO_READ_POS = 0x36
        self.CMD_SERVO_ID_WRITE = 0x0D  # Write ID command
        self.CMD_SERVO_ID_READ = 0x0E   # Read ID command
        self.CMD_SERVO_LED = 0x04
        self.CMD_SERVO_MOVE = 0x03
        
    def connect(self):
        """Connect to servo controller"""
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(0.5)
            print(f"✅ Connected to SC09 controller at {self.port}")
            return True
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from controller"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Disconnected")
    
    def calculate_checksum(self, data):
        """Calculate checksum for SC09 packet"""
        return (~sum(data)) & 0xFF
    
    def send_command(self, servo_id, command, params=None, description=""):
        """Send command to SC09 servo"""
        if not self.ser or not self.ser.is_open:
            print("❌ Serial not connected")
            return False
        
        if params is None:
            params = []
        
        # Build packet
        packet = [0x55, 0x55, servo_id, len(params) + 3, command] + params
        checksum = self.calculate_checksum(packet[2:])
        packet.append(checksum)
        
        try:
            self.ser.write(bytearray(packet))
            if description:
                print(f"📤 {description}: ID{servo_id} -> {[hex(x) for x in packet]}")
            time.sleep(0.02)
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
                    
                    # Look for complete packet
                    if len(buffer) >= 6:
                        for i in range(len(buffer) - 1):
                            if buffer[i] == 0x55 and buffer[i + 1] == 0x55:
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
    
    def scan_for_servos_wide(self):
        """Comprehensive scan for servos including common default IDs"""
        print("\n🔍 COMPREHENSIVE SC09 SERVO SCAN")
        print("=" * 45)
        print("Checking common default IDs and broadcast addresses...")
        
        found_servos = []
        
        # Check common default IDs and special addresses
        test_ids = [0, 1, 254, 2, 3, 4, 5]  # 0=broadcast, 1=common default, 254=broadcast, others
        
        for servo_id in test_ids:
            print(f"\n🔍 Testing ID {servo_id}{'(broadcast)' if servo_id in [0, 254] else ''}...")
            
            # Try multiple commands
            commands_to_try = [
                (self.CMD_SERVO_READ_POS, [], "Position Read"),
                (self.CMD_SERVO_ID_READ, [], "ID Read"),
                (self.CMD_SERVO_LED, [1], "LED ON"),
            ]
            
            for cmd, params, desc in commands_to_try:
                print(f"   📤 {desc}...", end=" ")
                if self.send_command(servo_id, cmd, params):
                    response = self.read_response(timeout=0.5)
                    if response:
                        print("✅ RESPONSE!")
                        found_servos.append(servo_id)
                        break
                    else:
                        print("❌ No response")
                else:
                    print("❌ Send failed")
                time.sleep(0.2)
        
        print(f"\n📋 Found servos at IDs: {list(set(found_servos))}")
        return list(set(found_servos))
    
    def program_servo_id(self, current_id, new_id):
        """Program a new ID for a servo"""
        print(f"\n🔧 PROGRAMMING SERVO ID")
        print(f"   Current ID: {current_id}")
        print(f"   New ID: {new_id}")
        print("=" * 30)
        
        # First, verify servo responds at current ID
        print("📋 Step 1: Verify servo responds...")
        if self.send_command(current_id, self.CMD_SERVO_READ_POS, [], "Position check"):
            response = self.read_response()
            if not response:
                print("❌ Servo doesn't respond at current ID!")
                return False
            print("✅ Servo verified")
        
        # Flash LED to confirm this is the right servo
        print("📋 Step 2: Flashing LED for identification...")
        for i in range(3):
            self.send_command(current_id, self.CMD_SERVO_LED, [1], f"LED ON {i+1}")
            time.sleep(0.3)
            self.send_command(current_id, self.CMD_SERVO_LED, [0], f"LED OFF {i+1}")
            time.sleep(0.3)
        
        # Program new ID
        print(f"📋 Step 3: Programming new ID {new_id}...")
        if self.send_command(current_id, self.CMD_SERVO_ID_WRITE, [new_id], f"Write ID {new_id}"):
            time.sleep(0.5)  # Give servo time to save
            
            # Verify new ID works
            print("📋 Step 4: Verifying new ID...")
            if self.send_command(new_id, self.CMD_SERVO_READ_POS, [], "Verify new ID"):
                response = self.read_response()
                if response:
                    print(f"✅ SUCCESS! Servo now responds to ID {new_id}")
                    return True
                else:
                    print(f"❌ Servo doesn't respond at new ID {new_id}")
            
            # Flash LED at new ID to confirm
            print("📋 Step 5: Flashing LED at new ID...")
            self.send_command(new_id, self.CMD_SERVO_LED, [1], "LED confirmation")
            time.sleep(0.5)
            self.send_command(new_id, self.CMD_SERVO_LED, [0], "LED off")
        
        return False
    
    def setup_two_servos(self):
        """Interactive setup for two servos"""
        print("\n🎯 TWO SERVO SETUP WIZARD")
        print("=" * 35)
        print("This will help you set up two servos with IDs 1 and 2")
        print()
        
        # Step 1: Find current servos
        found_servos = self.scan_for_servos_wide()
        
        if not found_servos:
            print("\n❌ NO SERVOS FOUND!")
            print("💡 Troubleshooting:")
            print("   • Check power supply (6V-12.6V)")
            print("   • Verify wiring connections")
            print("   • Try different baud rates")
            return False
        
        print(f"\n✅ Found {len(found_servos)} servo(s)")
        
        # If we found servos at broadcast addresses, we need to handle carefully
        if 0 in found_servos or 254 in found_servos:
            print("\n⚠️  Found servo(s) responding to broadcast ID!")
            print("   This means servo(s) might have default/unknown IDs")
            
            print("\n🔧 BROADCAST ID PROGRAMMING")
            print("⚠️  WARNING: This will affect ALL servos on the bus!")
            print("   Make sure only ONE servo is connected for ID programming")
            
            confirm = input("\nConnect only ONE servo and press Enter (or 'skip' to continue): ").strip()
            if confirm.lower() != 'skip':
                # Program first servo to ID 1
                print("\n📋 Programming first servo to ID 1...")
                if self.program_servo_id(0, 1):  # Try broadcast ID 0 first
                    print("✅ First servo programmed to ID 1")
                elif 254 in found_servos and self.program_servo_id(254, 1):  # Try broadcast 254
                    print("✅ First servo programmed to ID 1")
                else:
                    print("❌ Failed to program first servo")
                    return False
                
                input("\nNow connect the SECOND servo and press Enter...")
                
                # Program second servo to ID 2
                print("\n📋 Programming second servo to ID 2...")
                if self.program_servo_id(0, 2) or self.program_servo_id(254, 2):
                    print("✅ Second servo programmed to ID 2")
                else:
                    print("❌ Failed to program second servo")
                    return False
        
        # Handle case where we have specific IDs
        else:
            if len(found_servos) >= 2:
                print(f"\n✅ Found servos at IDs: {found_servos}")
                if 1 in found_servos and 2 in found_servos:
                    print("🎉 Perfect! Servos already have IDs 1 and 2")
                    return True
                else:
                    # Need to reprogram
                    print("🔧 Need to reprogram IDs to 1 and 2...")
                    current_ids = found_servos[:2]  # Take first two
                    target_ids = [1, 2]
                    
                    for i, current_id in enumerate(current_ids):
                        if current_id != target_ids[i]:
                            print(f"\n🔧 Programming servo {current_id} -> {target_ids[i]}")
                            if not self.program_servo_id(current_id, target_ids[i]):
                                print(f"❌ Failed to program servo {current_id}")
                                return False
            
            elif len(found_servos) == 1:
                print(f"\n⚠️  Only found one servo at ID {found_servos[0]}")
                print("   Please connect both servos or check second servo power")
                
                # Program the one we found to ID 1 if it's not already
                if found_servos[0] != 1:
                    if self.program_servo_id(found_servos[0], 1):
                        print("✅ Programmed servo to ID 1")
                
                return False
        
        # Final verification
        print("\n📋 FINAL VERIFICATION")
        print("=" * 25)
        final_scan = self.scan_for_servos_wide()
        
        if 1 in final_scan and 2 in final_scan:
            print("🎉 SUCCESS! Both servos ready with IDs 1 and 2")
            
            # Test movement
            print("\n🎯 Testing movement...")
            self.send_command(1, self.CMD_SERVO_MOVE, [244, 1, 44, 1], "Move servo 1 to 500")  # pos=500, speed=300
            time.sleep(1)
            self.send_command(2, self.CMD_SERVO_MOVE, [244, 1, 44, 1], "Move servo 2 to 500")
            
            return True
        else:
            print(f"❌ Setup incomplete. Found servos: {final_scan}")
            return False
    
    def run(self):
        """Main program"""
        if not self.connect():
            return
        
        try:
            print("🔧 SC09 SERVO ID PROGRAMMER")
            print("=" * 35)
            print("For brand new SC09 servos that need ID configuration")
            
            # Run setup wizard
            success = self.setup_two_servos()
            
            if success:
                print("\n🎉 SETUP COMPLETE!")
                print("=" * 20)
                print("✅ Both servos are ready with IDs 1 and 2")
                print("✅ You can now run the main SC09 test application")
                print("\n💡 Next step: Run 'python sc09_servo_test.py'")
            else:
                print("\n❌ SETUP INCOMPLETE")
                print("Please check connections and try again")
        
        except KeyboardInterrupt:
            print("\n⏹️ Programming interrupted")
        finally:
            self.disconnect()

def main():
    print("🆔 SC09 Servo ID Programming Tool")
    print("For brand new servos that need unique IDs")
    
    port = '/dev/tty.usbmodem5A460857121'
    if len(sys.argv) > 1:
        port = sys.argv[1]
    
    programmer = SC09IDProgrammer(port)
    programmer.run()

if __name__ == "__main__":
    main()