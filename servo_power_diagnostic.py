#!/usr/bin/env python3
"""
Waveshare Serial Servo Power Guide and Connection Checker
Helps diagnose power and connection issues for serial servos
"""

import serial
import time
import sys

class ServoPowerDiagnostic:
    def __init__(self, port='/dev/tty.usbmodem5A460857121', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        
    def check_power_requirements(self):
        """Display power requirements and connection guide"""
        print("⚡ WAVESHARE SERIAL SERVO POWER REQUIREMENTS")
        print("=" * 60)
        print()
        print("🔌 CONNECTION REQUIREMENTS:")
        print("  1. USB Cable → Communication only (data + 5V logic)")
        print("  2. External Power → Required for servo motors!")
        print()
        print("⚡ POWER SPECIFICATIONS:")
        print("  • Voltage: 6-12V DC (typically 7.4V-8.4V optimal)")
        print("  • Current: 1-3A per servo (depending on load)")
        print("  • Power Jack: Usually 2.1mm center positive")
        print()
        print("🤖 USING ROARM POWER SUPPLY:")
        print("  • RoArm typically uses 7.4V Li-Po or 8.4V adapter")
        print("  • Check RoArm power specs: likely 7.4-12V, 3-5A")
        print("  • You can share power if:")
        print("    - Voltage matches (6-12V)")
        print("    - Current capacity sufficient (add servo requirements)")
        print("    - Use power splitter or servo driver board")
        print()
        print("🔧 CONNECTION OPTIONS:")
        print("  Option 1: Dedicated servo power supply")
        print("  Option 2: Share RoArm power (if compatible)")
        print("  Option 3: Bench power supply (adjustable 6-12V)")
        print()
        print("⚠️  WARNING:")
        print("  • Never exceed servo voltage rating!")
        print("  • Check current capacity - servos draw significant power")
        print("  • USB power (5V, 0.5A) is NOT sufficient for motors")
        print()
    
    def check_communication_without_power(self):
        """Test if we can communicate with servo controller without motor power"""
        print("🔍 TESTING COMMUNICATION WITHOUT MOTOR POWER")
        print("=" * 50)
        print()
        print("Some servo controllers respond to commands even without motor power.")
        print("Let's test if the controller board is alive...")
        print()
        
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=0.5)
            time.sleep(0.5)
            print("✅ Serial connection established")
            
            # Try basic communication
            print("📤 Sending ping/status commands...")
            
            # Try different baud rates
            baud_rates = [9600, 38400, 57600, 115200, 250000]
            
            for baud in baud_rates:
                print(f"\n🔧 Testing baud rate: {baud}")
                try:
                    if self.ser.is_open:
                        self.ser.close()
                    self.ser = serial.Serial(self.port, baud, timeout=0.3)
                    time.sleep(0.2)
                    
                    # Send simple command
                    test_cmd = bytes([0x55, 0x55, 0x01, 0x03, 0x36, 0xC5])  # Read position servo 1
                    self.ser.write(test_cmd)
                    time.sleep(0.1)
                    
                    if self.ser.in_waiting > 0:
                        response = self.ser.read(self.ser.in_waiting)
                        print(f"   📥 Response: {response.hex()}")
                        print(f"   ✅ Communication working at {baud} baud!")
                    else:
                        print(f"   ❌ No response at {baud} baud")
                        
                except Exception as e:
                    print(f"   ❌ Error at {baud}: {e}")
                    
        except Exception as e:
            print(f"❌ Serial connection failed: {e}")
            print("\nPossible issues:")
            print("  • Wrong port (check with: ls /dev/tty.usbmodem*)")
            print("  • Driver not installed")
            print("  • Device not connected")
            return False
        
        finally:
            if self.ser and self.ser.is_open:
                self.ser.close()
        
        print("\n💡 NEXT STEPS:")
        print("  1. If you got responses → Controller is working, add motor power")
        print("  2. If no responses → Check connections and controller power")
        print("  3. Add external power supply (6-12V) to servo power input")
        print("  4. Retry servo tests with power connected")
        
    def show_roarm_power_sharing_guide(self):
        """Guide for sharing power with RoArm"""
        print("\n🤖 SHARING POWER WITH ROARM - DETAILED GUIDE")
        print("=" * 55)
        print()
        print("📋 STEP 1: CHECK ROARM POWER SPECS")
        print("  • Locate RoArm power adapter specifications")
        print("  • Common specs: 7.4V-12V, 3-5A")
        print("  • Note connector type and polarity")
        print()
        print("📋 STEP 2: CHECK SERVO POWER REQUIREMENTS")
        print("  • Waveshare servos: typically 6-12V")
        print("  • Current per servo: 0.5-3A (depending on model)")
        print("  • Your 2 servos: ~1-6A total (estimate)")
        print()
        print("📋 STEP 3: POWER SHARING OPTIONS")
        print()
        print("  🔌 Option A: Power Splitter Cable")
        print("    • Use DC power splitter (1 input → 2+ outputs)")
        print("    • Connect RoArm and servo controller to same supply")
        print("    • Ensure supply can handle combined current load")
        print()
        print("  🔌 Option B: Servo Controller with Pass-through")
        print("    • Some controllers have power pass-through")
        print("    • Power in → Servos + pass-through to other devices")
        print()
        print("  🔌 Option C: Dedicated Bench Supply")
        print("    • Adjustable lab power supply")
        print("    • Set to 7.4V or 8.4V, current limit ~5-8A")
        print("    • Most flexible for testing")
        print()
        print("⚠️  SAFETY CHECKS:")
        print("  • Voltage compatibility: RoArm and servos same voltage")
        print("  • Current capacity: Supply ≥ RoArm + Servo requirements")
        print("  • Polarity: Double-check positive/negative connections")
        print("  • Fusing: Consider inline fuses for protection")
        print()
    
    def run_diagnostic(self):
        """Run complete diagnostic"""
        print("🔧 WAVESHARE SERVO POWER DIAGNOSTIC TOOL")
        print("=" * 50)
        
        self.check_power_requirements()
        self.check_communication_without_power()
        self.show_roarm_power_sharing_guide()
        
        print("\n🎯 RECOMMENDED ACTION PLAN:")
        print("=" * 30)
        print("1. ✅ You have USB communication working")
        print("2. ⚡ Add external power supply (6-12V, 3-5A minimum)")
        print("3. 🔌 Connect power to servo controller power input")
        print("4. 🧪 Re-run servo test with power connected")
        print("5. 🤖 If compatible, share RoArm power supply")
        print()
        print("💡 Quick Test: Try connecting RoArm power adapter to")
        print("   servo controller power input (if voltage matches)")

def main():
    print("🔋 Servo Power Diagnostic Tool")
    port = '/dev/tty.usbmodem5A460857121'
    if len(sys.argv) > 1:
        port = sys.argv[1]
    
    diagnostic = ServoPowerDiagnostic(port)
    diagnostic.run_diagnostic()

if __name__ == "__main__":
    main()