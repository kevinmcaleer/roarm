#!/usr/bin/env python3
"""
RoArm-M3 Gentle Movement Controller
Provides smooth, controlled movements with safety limits
"""

import serial
import threading
import time
import json
import math

class GentleRoArmController:
    def __init__(self, port='/dev/tty.usbserial-110', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        
        # Current position tracking
        self.current_position = {
            'x': 0, 'y': 0, 'z': 0,
            'tit': 0, 'b': 0, 's': 0, 'e': 0, 't': 0, 'r': 0, 'g': 0
        }
        
        # Safety limits (adjust these based on your robot's safe range)
        self.limits = {
            'x': (-300, 300),    # X-axis limits in mm
            'y': (-300, 300),    # Y-axis limits in mm  
            'z': (-200, 300),    # Z-axis limits in mm
            'b': (-90, 90),      # Base rotation in degrees
            's': (-90, 90),      # Shoulder in degrees
            'e': (-90, 90),      # Elbow in degrees
            't': (-90, 90),      # Wrist tilt in degrees
            'r': (-90, 90),      # Wrist rotation in degrees
            'g': (0, 90)         # Gripper (0=open, 90=closed)
        }
        
    def connect(self):
        """Connect to RoArm-M3"""
        try:
            self.ser = serial.Serial(self.port, baudrate=self.baudrate)
            self.ser.rts = False
            self.ser.dtr = False
            print(f"Connected to RoArm-M3 on {self.port}")
            return True
        except serial.SerialException as e:
            print(f"Failed to connect: {e}")
            return False
    
    def read_serial_thread(self):
        """Read telemetry and update current position"""
        while self.running:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    data = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if data and data.startswith('{') and data.endswith('}'):
                        try:
                            pos_data = json.loads(data)
                            # Update current position from telemetry
                            for key in ['x', 'y', 'z', 'tit', 'b', 's', 'e', 't', 'r', 'g']:
                                if key in pos_data:
                                    self.current_position[key] = pos_data[key]
                        except json.JSONDecodeError:
                            pass
            except Exception as e:
                if self.running:
                    time.sleep(0.1)
            time.sleep(0.01)
    
    def send_command(self, command_dict):
        """Send command to robot"""
        if not self.ser:
            print("Not connected!")
            return False
            
        try:
            command_str = json.dumps(command_dict)
            self.ser.write(command_str.encode() + b'\n')
            return True
        except Exception as e:
            print(f"Error sending command: {e}")
            return False
    
    def clamp_value(self, value, key):
        """Clamp value to safe limits"""
        if key in self.limits:
            min_val, max_val = self.limits[key]
            return max(min_val, min(max_val, value))
        return value
    
    def smooth_move_to_position(self, target_pos, duration=3.0, steps=30):
        """
        Smoothly move to target position over specified duration
        
        Args:
            target_pos: dict with keys like {'x': 100, 'y': 50, 'z': 200}
            duration: time in seconds to complete the movement
            steps: number of intermediate steps
        """
        print(f"Smooth movement to {target_pos} over {duration}s...")
        
        # Wait for current position to be updated
        time.sleep(0.5)
        
        start_pos = self.current_position.copy()
        step_delay = duration / steps
        
        for step in range(steps + 1):
            # Calculate interpolation factor (0.0 to 1.0)
            t = step / steps
            # Use easing function for smoother motion
            t_smooth = 0.5 * (1 - math.cos(math.pi * t))
            
            # Interpolate each axis
            intermediate_pos = {}
            for key, target_value in target_pos.items():
                if key in start_pos:
                    start_value = start_pos[key]
                    interpolated = start_value + (target_value - start_value) * t_smooth
                    intermediate_pos[key] = self.clamp_value(interpolated, key)
            
            # Send position command
            command = {"T": 1053}  # Coordinate control command
            command.update(intermediate_pos)
            
            print(f"Step {step}/{steps}: {intermediate_pos}")
            self.send_command(command)
            
            if step < steps:  # Don't delay after the last step
                time.sleep(step_delay)
        
        print("Movement complete!")
    
    def move_joint(self, joint, angle, duration=2.0):
        """
        Move a specific joint to an angle
        
        Args:
            joint: 'b', 's', 'e', 't', 'r', or 'g'
            angle: target angle in degrees
            duration: time to complete movement
        """
        angle = self.clamp_value(angle, joint)
        target = {joint: angle}
        self.smooth_move_to_position(target, duration)
    
    def get_current_position(self):
        """Get current robot position"""
        return self.current_position.copy()
    
    def home_position(self):
        """Move to safe home position"""
        print("Moving to home position...")
        home = {
            'x': 200,    # 20cm forward
            'y': 0,      # centered
            'z': 150,    # 15cm up
            'b': 0,      # base centered
            's': 0,      # shoulder neutral
            'e': 0,      # elbow neutral
            't': 0,      # wrist level
            'r': 0,      # wrist straight
            'g': 45      # gripper half open
        }
        self.smooth_move_to_position(home, duration=4.0)
    
    def demo_sequence(self):
        """Run a gentle demo sequence"""
        print("\n=== Gentle Movement Demo ===")
        
        # Home position
        self.home_position()
        time.sleep(1)
        
        # Move to different positions gently
        positions = [
            ({'x': 150, 'y': 100, 'z': 200}, "Move right and up"),
            ({'x': 150, 'y': -100, 'z': 200}, "Move left"),
            ({'x': 250, 'y': 0, 'z': 100}, "Move forward and down"),
            ({'g': 80}, "Close gripper"),
            ({'g': 10}, "Open gripper"),
            ({'b': 30}, "Rotate base right"),
            ({'b': -30}, "Rotate base left"),
            ({'b': 0}, "Center base"),
        ]
        
        for pos, description in positions:
            print(f"\n{description}...")
            self.smooth_move_to_position(pos, duration=2.5)
            time.sleep(1)
        
        # Return home
        print("\nReturning to home position...")
        self.home_position()
    
    def start(self):
        """Start the controller"""
        if not self.connect():
            return False
            
        self.running = True
        
        # Start reader thread
        self.read_thread = threading.Thread(target=self.read_serial_thread)
        self.read_thread.daemon = True
        self.read_thread.start()
        
        # Wait for position data
        print("Reading current position...")
        time.sleep(2)
        
        # Enable torque
        print("Enabling torque...")
        self.send_command({"T": 210, "cmd": 1})
        time.sleep(0.5)
        
        return True
    
    def stop(self):
        """Stop the controller"""
        print("Stopping controller...")
        # Disable torque for safety
        self.send_command({"T": 210, "cmd": 0})
        time.sleep(0.5)
        
        self.running = False
        if self.ser:
            self.ser.close()
            print("Serial connection closed")

def main():
    print("=== RoArm-M3 Gentle Movement Controller ===")
    print("This provides smooth, controlled movements")
    
    controller = GentleRoArmController()
    
    if not controller.start():
        return
    
    try:
        while True:
            print("\n=== Movement Options ===")
            print("1. Move to home position")
            print("2. Run demo sequence") 
            print("3. Custom position movement")
            print("4. Move specific joint")
            print("5. Show current position")
            print("6. Emergency stop (disable torque)")
            print("0. Exit")
            
            choice = input("\nEnter choice (0-6): ").strip()
            
            if choice == '0':
                break
            elif choice == '1':
                controller.home_position()
            elif choice == '2':
                controller.demo_sequence()
            elif choice == '3':
                print("Enter coordinates (leave blank to keep current):")
                try:
                    x = input(f"X coordinate (current: {controller.current_position['x']:.1f}): ")
                    y = input(f"Y coordinate (current: {controller.current_position['y']:.1f}): ")
                    z = input(f"Z coordinate (current: {controller.current_position['z']:.1f}): ")
                    
                    target = {}
                    if x: target['x'] = float(x)
                    if y: target['y'] = float(y) 
                    if z: target['z'] = float(z)
                    
                    if target:
                        duration = input("Duration in seconds (default 3): ")
                        duration = float(duration) if duration else 3.0
                        controller.smooth_move_to_position(target, duration)
                    else:
                        print("No coordinates entered")
                        
                except ValueError:
                    print("Invalid input - please enter numbers")
            elif choice == '4':
                print("Joint movement:")
                print("b=base, s=shoulder, e=elbow, t=wrist_tilt, r=wrist_rotate, g=gripper")
                try:
                    joint = input("Enter joint (b/s/e/t/r/g): ").lower()
                    if joint in ['b', 's', 'e', 't', 'r', 'g']:
                        current = controller.current_position.get(joint, 0)
                        angle = float(input(f"Enter angle (current: {current:.1f}): "))
                        duration = input("Duration in seconds (default 2): ")
                        duration = float(duration) if duration else 2.0
                        controller.move_joint(joint, angle, duration)
                    else:
                        print("Invalid joint")
                except ValueError:
                    print("Invalid input - please enter numbers")
            elif choice == '5':
                pos = controller.get_current_position()
                print(f"\nCurrent position:")
                print(f"  Coordinates: X={pos['x']:.1f}, Y={pos['y']:.1f}, Z={pos['z']:.1f}")
                print(f"  Joints: Base={pos['b']:.1f}°, Shoulder={pos['s']:.1f}°, Elbow={pos['e']:.1f}°")
                print(f"  Wrist: Tilt={pos['t']:.1f}°, Rotate={pos['r']:.1f}°, Gripper={pos['g']:.1f}°")
            elif choice == '6':
                print("EMERGENCY STOP - Disabling torque...")
                controller.send_command({"T": 210, "cmd": 0})
            else:
                print("Invalid choice")
                
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        controller.stop()

if __name__ == "__main__":
    main()