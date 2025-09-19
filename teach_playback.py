#!/usr/bin/env python3
"""
Teach and Playback System for RoArm-M3
1. Turn off torque to manually position arm
2. Press key to record current position
3. Automatically return to home position
4. Gently move to recorded position
"""

import serial
import json
import time
import threading
import queue
import sys
import select
import tty
import termios

class TeachPlaybackController:
    def __init__(self, port='/dev/tty.usbserial-110', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        self.current_position = {}
        self.recorded_positions = []
        
        # Home/init position from web interface
        self.home_position = {
            "x": 235,
            "y": 0, 
            "z": 234,
            "t": 0,
            "r": 0,
            "g": 3.14
        }
        
        # Movement parameters
        self.move_speed = 0.25  # From web interface
        self.interpolation_steps = 20
        self.step_delay = 0.1
        
    def connect(self):
        """Connect to the robot"""
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            print(f"✅ Connected to RoArm at {self.port}")
            
            # Start telemetry reading thread
            self.running = True
            self.telemetry_thread = threading.Thread(target=self._read_telemetry, daemon=True)
            self.telemetry_thread.start()
            
            time.sleep(2)  # Let connection stabilize
            return True
            
        except Exception as e:
            print(f"❌ Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the robot"""
        self.running = False
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Disconnected")
    
    def _read_telemetry(self):
        """Background thread to read telemetry data"""
        buffer = ""
        while self.running and self.ser and self.ser.is_open:
            try:
                if self.ser.in_waiting > 0:
                    chunk = self.ser.read(self.ser.in_waiting).decode('utf-8', errors='ignore')
                    buffer += chunk
                    
                    while '\n' in buffer:
                        line, buffer = buffer.split('\n', 1)
                        line = line.strip()
                        if line.startswith('{') and line.endswith('}'):
                            try:
                                data = json.loads(line)
                                # Update current position with latest telemetry
                                self.current_position = {
                                    "x": data.get('x', 0),
                                    "y": data.get('y', 0), 
                                    "z": data.get('z', 0),
                                    "tit": data.get('tit', 0),  # tilt angle
                                    "r": data.get('r', 0),
                                    "g": data.get('g', 3.14),
                                    # Also store servo positions
                                    "tB": data.get('tB', 0),
                                    "tS": data.get('tS', 90),
                                    "tE": data.get('tE', 90),
                                    "tT": data.get('tT', 0),
                                    "tR": data.get('tR', 0),
                                    "tG": data.get('tG', 0)
                                }
                            except json.JSONDecodeError:
                                pass
            except Exception as e:
                if self.running:
                    print(f"Telemetry error: {e}")
            time.sleep(0.02)
    
    def send_command(self, command, quiet=False):
        """Send JSON command to robot"""
        if self.ser and self.ser.is_open:
            try:
                command_str = json.dumps(command) + '\n'
                self.ser.write(command_str.encode())
                if not quiet:
                    print(f"📤 Sent: {command}")
                time.sleep(0.1)
                return True
            except Exception as e:
                print(f"❌ Send error: {e}")
                return False
        return False
    
    def initialize_robot(self):
        """Initialize robot like web interface does"""
        print("🚀 Initializing robot...")
        
        # Send move_init command like web interface
        init_cmd = {"T": 100}
        self.send_command(init_cmd, quiet=True)
        time.sleep(1)
        
        # Move to home position
        self.move_to_home()
    
    def turn_off_torque(self):
        """Turn off servo torque for manual positioning"""
        print("🔋 Torque OFF - arm can be moved manually")
        torque_off_cmd = {"T": 210, "cmd": 0}
        return self.send_command(torque_off_cmd, quiet=True)
    
    def turn_on_torque(self):
        """Turn on servo torque for controlled movement"""
        print("🔋 Torque ON - arm is now controlled")
        torque_on_cmd = {"T": 210, "cmd": 1}
        return self.send_command(torque_on_cmd, quiet=True)
    
    def record_current_position(self):
        """Record the current arm position"""
        if not self.current_position:
            print("❌ No position data available yet")
            return False
        
        # Create a clean position record
        position = {
            "x": round(self.current_position.get('x', 0), 2),
            "y": round(self.current_position.get('y', 0), 2),
            "z": round(self.current_position.get('z', 0), 2),
            "t": round(self.current_position.get('tit', 0), 3),  # tilt
            "r": round(self.current_position.get('r', 0), 3),
            "g": round(self.current_position.get('g', 3.14), 3)
        }
        
        self.recorded_positions.append(position)
        print(f"📍 Position {len(self.recorded_positions)} recorded:")
        print(f"   x={position['x']}, y={position['y']}, z={position['z']}")
        print(f"   t={position['t']}, r={position['r']}, g={position['g']}")
        
        return True
    
    def move_to_home(self):
        """Move arm to home/init position"""
        print("🏠 Moving to home position...")
        
        # Turn on torque first
        self.turn_on_torque()
        time.sleep(0.1)
        
        # Use XYZT goal control like web interface
        home_cmd = {
            "T": 104,
            "x": self.home_position["x"],
            "y": self.home_position["y"],
            "z": self.home_position["z"],
            "t": self.home_position["t"],
            "r": self.home_position["r"],
            "g": self.home_position["g"],
            "spd": self.move_speed
        }
        
        return self.send_command(home_cmd, quiet=True)
    
    def move_to_position(self, position, smooth=True):
        """Move arm to specified position"""
        print(f"🎯 Moving to: x={position['x']:.1f}, y={position['y']:.1f}, z={position['z']:.1f}")
        
        # Turn on torque
        self.turn_on_torque()
        time.sleep(0.1)
        
        if smooth:
            return self._smooth_move_to_position(position)
        else:
            # Direct move like web interface
            move_cmd = {
                "T": 104,
                "x": position["x"],
                "y": position["y"],
                "z": position["z"],
                "t": position["t"],
                "r": position["r"],
                "g": position["g"],
                "spd": self.move_speed
            }
            return self.send_command(move_cmd)
    
    def _smooth_move_to_position(self, target_pos):
        """Smoothly interpolate movement to target position"""
        if not self.current_position:
            print("❌ No current position data for smooth movement")
            return self.move_to_position(target_pos, smooth=False)
        
        start_pos = {
            "x": self.current_position.get('x', self.home_position['x']),
            "y": self.current_position.get('y', self.home_position['y']),
            "z": self.current_position.get('z', self.home_position['z']),
            "t": self.current_position.get('tit', self.home_position['t']),
            "r": self.current_position.get('r', self.home_position['r']),
            "g": self.current_position.get('g', self.home_position['g'])
        }
        
        print(f"🌊 Smooth movement from current position to target")
        
        for i in range(self.interpolation_steps + 1):
            t = i / self.interpolation_steps
            
            # Linear interpolation
            interp_pos = {
                "x": start_pos["x"] + (target_pos["x"] - start_pos["x"]) * t,
                "y": start_pos["y"] + (target_pos["y"] - start_pos["y"]) * t,
                "z": start_pos["z"] + (target_pos["z"] - start_pos["z"]) * t,
                "t": start_pos["t"] + (target_pos["t"] - start_pos["t"]) * t,
                "r": start_pos["r"] + (target_pos["r"] - start_pos["r"]) * t,
                "g": start_pos["g"] + (target_pos["g"] - start_pos["g"]) * t
            }
            
            move_cmd = {
                "T": 104,
                "x": round(interp_pos["x"], 2),
                "y": round(interp_pos["y"], 2), 
                "z": round(interp_pos["z"], 2),
                "t": round(interp_pos["t"], 3),
                "r": round(interp_pos["r"], 3),
                "g": round(interp_pos["g"], 3),
                "spd": self.move_speed
            }
            
            self.send_command(move_cmd, quiet=True)
            # Only show progress every few steps to reduce console spam
            if i % 5 == 0 or i == self.interpolation_steps:
                print(f"   Step {i+1}/{self.interpolation_steps+1}")
            time.sleep(self.step_delay)
        
        print("✅ Smooth movement complete")
        return True
    
    def display_recorded_positions(self):
        """Display all recorded positions"""
        if not self.recorded_positions:
            print("📝 No positions recorded yet")
            return
        
        print("\n📋 Recorded Positions:")
        for i, pos in enumerate(self.recorded_positions, 1):
            print(f"  {i}. x={pos['x']}, y={pos['y']}, z={pos['z']}, t={pos['t']}, r={pos['r']}, g={pos['g']}")
    
    def get_key_input(self):
        """Get single key input without requiring Enter"""
        try:
            # Save terminal settings
            old_settings = termios.tcgetattr(sys.stdin)
            tty.setraw(sys.stdin.fileno())
            
            # Read single character
            key = sys.stdin.read(1)
            
            # Restore terminal settings
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
            
            return key
        except:
            # Fallback to input() if tty manipulation fails
            return input()
    
    def run_teach_playback(self):
        """Main teach and playback interface"""
        print("\n🎓 TEACH & PLAYBACK MODE")
        print("=" * 50)
        print("Controls:")
        print("  SPACE  - Record current position")
        print("  r      - Return to home position")
        print("  p      - Playback recorded positions")
        print("  l      - List recorded positions")
        print("  c      - Clear recorded positions")
        print("  t      - Toggle torque on/off (T:210)")
        print("  q      - Quit")
        print("=" * 50)
        
        # Initialize robot
        self.initialize_robot()
        
        # Turn off torque to start teaching
        self.turn_off_torque()
        torque_on = False
        
        print(f"\n📍 Current position: Waiting for telemetry...")
        
        try:
            while True:
                # Display current position periodically
                if self.current_position:
                    pos = self.current_position
                    print(f"\r📍 Current: x={pos.get('x',0):.1f}, y={pos.get('y',0):.1f}, z={pos.get('z',0):.1f} | Torque: {'ON' if torque_on else 'OFF'} | Positions: {len(self.recorded_positions)}", end='', flush=True)
                
                # Check for key input (non-blocking)
                if sys.stdin in select.select([sys.stdin], [], [], 0.1)[0]:
                    key = self.get_key_input().lower()
                    print()  # New line after key press
                    
                    if key == 'q':
                        break
                    elif key == ' ':  # Spacebar
                        if self.record_current_position():
                            print("✅ Position recorded successfully!")
                    elif key == 'r':
                        print("🏠 Returning to home position...")
                        self.move_to_home()
                        time.sleep(2)  # Wait for movement
                        # Keep torque ON after returning home
                        torque_on = True
                    elif key == 'p':
                        if self.recorded_positions:
                            print(f"▶️ Playing back {len(self.recorded_positions)} positions...")
                            self.playback_positions()
                            self.turn_off_torque()
                            torque_on = False
                        else:
                            print("❌ No positions recorded to playback")
                    elif key == 'l':
                        self.display_recorded_positions()
                    elif key == 'c':
                        self.recorded_positions.clear()
                        print("🗑️ All recorded positions cleared")
                    elif key == 't':
                        if torque_on:
                            self.turn_off_torque()
                            torque_on = False
                        else:
                            self.turn_on_torque()
                            torque_on = True
                    else:
                        print(f"Unknown command: '{key}'")
                
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\n⏹️ Interrupted by user")
        
        print("\nExiting teach & playback mode...")
    
    def playback_positions(self):
        """Playback all recorded positions"""
        if not self.recorded_positions:
            print("❌ No positions to playback")
            return
        
        print(f"▶️ Starting playback of {len(self.recorded_positions)} positions...")
        
        # Always start from home
        self.move_to_home()
        time.sleep(2)
        
        # Move through each recorded position
        for i, position in enumerate(self.recorded_positions, 1):
            print(f"\n📍 Moving to position {i}/{len(self.recorded_positions)}")
            self.move_to_position(position, smooth=True)
            time.sleep(1)  # Pause at each position
        
        # Return home at the end
        print(f"\n🏠 Returning to home position...")
        self.move_to_home()
        
        print("✅ Playback complete!")

def main():
    controller = TeachPlaybackController()
    
    try:
        if controller.connect():
            controller.run_teach_playback()
        else:
            print("❌ Failed to connect to robot")
    
    except KeyboardInterrupt:
        print("\n⏹️ Interrupted by user")
    
    finally:
        controller.disconnect()

if __name__ == "__main__":
    main()