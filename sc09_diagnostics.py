#!/usr/bin/env python3
"""
SC09 Servo Complete Diagnostic Tool
Tests power, communication, baud rates, and connection issues
"""

import serial
import time
import sys

class SC09Diagnostics:
    def __init__(self, port='/dev/tty.usbmodem5A460857121'):
        self.port = port
        self.ser = None
        
    def test_serial_port(self):
        """Test if serial port is accessible"""
        print("🔌 SERIAL PORT TEST")
        print("=" * 25)
        
        try:
            # Test different baud rates
            baud_rates = [9600, 38400, 57600, 115200, 250000, 500000, 1000000]
            
            for baud in baud_rates:
                print(f"📡 Testing baud rate: {baud}...", end=" ")
                try:
                    ser = serial.Serial(self.port, baud, timeout=0.5)
                    time.sleep(0.1)
                    
                    # Send test data
                    test_data = bytes([0x55, 0x55, 0x01, 0x03, 0x36, 0xC5])
                    ser.write(test_data)
                    time.sleep(0.1)
                    
                    # Check for any response
                    if ser.in_waiting > 0:
                        response = ser.read(ser.in_waiting)
                        print(f"✅ Response: {response.hex()}")
                        ser.close()
                        return baud
                    else:
                        print("❌ No response")
                    
                    ser.close()
                    
                except Exception as e:
                    print(f"❌ Error: {e}")
                
                time.sleep(0.2)
            
            print("\n📋 No servo responses at any baud rate")
            return None
            
        except Exception as e:
            print(f"❌ Serial port test failed: {e}")
            return None
    
    def test_power_detection(self):
        """Test for signs of servo power"""
        print("\n⚡ POWER DETECTION TEST")
        print("=" * 25)
        
        try:
            ser = serial.Serial(self.port, 115200, timeout=1)
            time.sleep(0.5)
            
            print("📊 Checking for any electrical activity...")
            
            # Test 1: Send commands and check for ANY response
            print("📤 Sending wake-up commands...")
            
            # Try different command formats that might work without proper ID
            test_commands = [
                ([0x55, 0x55, 0xFF, 0x03, 0x36, 0x27], "Broadcast position read"),
                ([0x55, 0x55, 0x00, 0x03, 0x36, 0xC6], "ID 0 position read"),
                ([0x55, 0x55, 0x01, 0x04, 0x04, 0x01, 0xF5], "ID 1 LED on"),
                ([0x55, 0x55, 0xFE, 0x03, 0x36, 0x28], "ID 254 position read"),
            ]
            
            any_response = False
            for cmd_bytes, description in test_commands:
                print(f"   📡 {description}...", end=" ")
                ser.write(bytes(cmd_bytes))
                time.sleep(0.2)
                
                if ser.in_waiting > 0:
                    response = ser.read(ser.in_waiting)
                    print(f"✅ Response: {response.hex()}")
                    any_response = True
                else:
                    print("❌ No response")
            
            # Test 2: Check for spontaneous data (some servos send telemetry)
            print("\n📊 Listening for spontaneous data (5 seconds)...")
            start_time = time.time()
            data_received = False
            
            while time.time() - start_time < 5:
                if ser.in_waiting > 0:
                    data = ser.read(ser.in_waiting)
                    print(f"📥 Spontaneous data: {data.hex()}")
                    data_received = True
                time.sleep(0.1)
            
            if not data_received:
                print("❌ No spontaneous data")
            
            ser.close()
            
            # Analysis
            print(f"\n📊 POWER ANALYSIS:")
            if any_response or data_received:
                print("✅ Servos are powered and responding!")
                print("   Issue might be ID configuration or command format")
            else:
                print("❌ No electrical activity detected")
                print("   Most likely cause: Missing external power (6V-12.6V)")
            
            return any_response or data_received
            
        except Exception as e:
            print(f"❌ Power test failed: {e}")
            return False
    
    def check_physical_connections(self):
        """Guide for checking physical connections"""
        print(f"\n🔧 PHYSICAL CONNECTION CHECK")
        print("=" * 35)
        
        print("📋 SC09 Servo Connection Checklist:")
        print()
        print("1. 🔌 POWER CONNECTIONS:")
        print("   • Servo controller has external power input (6V-12.6V)")
        print("   • Power LED on controller should be ON")
        print("   • Check voltage with multimeter if available")
        print("   • Try RoArm power supply (likely 7.4V-12V)")
        print()
        print("2. 📡 COMMUNICATION CONNECTIONS:")
        print("   • USB cable connected to computer")
        print("   • USB cable connected to servo controller")
        print("   • Check cable for damage")
        print()
        print("3. 🤖 SERVO CONNECTIONS:")
        print("   • SC09 servos connected to controller outputs")
        print("   • Check servo cables for proper seating")
        print("   • Verify pin alignment (signal/power/ground)")
        print()
        print("4. ⚡ POWER SUPPLY SPECS:")
        print("   • Voltage: 6V - 12.6V DC")
        print("   • Current: 2-6A for 2 servos")
        print("   • Center positive (usually)")
        print("   • Check polarity!")
        print()
    
    def suggest_next_steps(self, power_detected):
        """Suggest next troubleshooting steps"""
        print(f"\n🎯 RECOMMENDED NEXT STEPS")
        print("=" * 30)
        
        if power_detected:
            print("✅ Servos are powered - Communication issue")
            print()
            print("Try these steps:")
            print("1. 🔧 Check servo IDs (might need programming)")
            print("2. 📡 Try different baud rates")
            print("3. 🔍 Check command format/protocol version")
            print("4. 🔌 Try servos one at a time")
            print()
            print("Commands to run:")
            print("  python sc09_id_programmer.py  # Program IDs")
            
        else:
            print("❌ No power detected - Power supply issue")
            print()
            print("IMMEDIATE ACTIONS:")
            print("1. ⚡ Connect external power supply (6V-12.6V)")
            print("2. ✅ Check power LED on servo controller")
            print("3. 🔧 Use RoArm power supply if voltage compatible")
            print("4. 📊 Verify voltage with multimeter")
            print()
            print("POWER OPTIONS:")
            print("• RoArm power adapter (if 7.4V-12V)")
            print("• Bench power supply (6-12V, 5A)")
            print("• Wall adapter (check voltage/current)")
            print()
            print("After connecting power, run:")
            print("  python sc09_servo_test.py")
    
    def run_full_diagnostic(self):
        """Run complete diagnostic sequence"""
        print("🩺 SC09 SERVO COMPLETE DIAGNOSTICS")
        print("=" * 40)
        print("This will help identify power, connection, or communication issues")
        print()
        
        # Test serial port
        working_baud = self.test_serial_port()
        
        # Test for power
        power_detected = self.test_power_detection()
        
        # Physical connection guide
        self.check_physical_connections()
        
        # Recommendations
        self.suggest_next_steps(power_detected)
        
        print(f"\n📊 DIAGNOSTIC SUMMARY")
        print("=" * 25)
        print(f"Serial Port: {'✅ Working' if working_baud or power_detected else '❌ Issues'}")
        print(f"Servo Power: {'✅ Detected' if power_detected else '❌ No power detected'}")
        print(f"Communication: {'✅ Some response' if power_detected else '❌ No response'}")
        
        return power_detected

def main():
    print("🩺 SC09 Servo Diagnostic Tool")
    print("Comprehensive troubleshooting for SC09 servos")
    
    port = '/dev/tty.usbmodem5A460857121'
    if len(sys.argv) > 1:
        port = sys.argv[1]
    
    print(f"Using port: {port}")
    
    diagnostics = SC09Diagnostics(port)
    diagnostics.run_full_diagnostic()

if __name__ == "__main__":
    main()