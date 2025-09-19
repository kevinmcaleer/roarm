#!/usr/bin/env python3
"""
Quick Demo: Gentle vs Harsh Movement
Shows the difference between direct commands and smooth interpolation
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from gentle_movement import GentleRoArmController
import time

def main():
    print("=== Quick Gentle Movement Demo ===")
    
    controller = GentleRoArmController()
    
    if not controller.start():
        print("Failed to connect to robot")
        return
    
    try:
        print("\nThis demo shows gentle movements that won't jerk the robot arm.")
        input("Press Enter to start the gentle demo sequence...")
        
        print("\n1. Moving to home position gently...")
        controller.home_position()
        
        print("\n2. Gentle movements in different directions...")
        
        # Small, gentle movements
        movements = [
            ({'x': 220, 'y': 50}, "Gentle move right"),
            ({'x': 220, 'y': -50}, "Gentle move left"), 
            ({'x': 180, 'y': 0, 'z': 200}, "Gentle move back and up"),
            ({'z': 120}, "Gentle move down"),
            ({'g': 70}, "Gentle gripper close"),
            ({'g': 20}, "Gentle gripper open"),
        ]
        
        for pos, description in movements:
            print(f"\n{description}...")
            controller.smooth_move_to_position(pos, duration=2.0)
            time.sleep(1)
        
        print("\n3. Returning to safe home position...")
        controller.home_position()
        
        print("\n=== Demo Complete ===")
        print("Notice how all movements were smooth and controlled!")
        print("This prevents the extreme jerky movements you experienced in the web interface.")
        
    except KeyboardInterrupt:
        print("\nDemo stopped by user")
    finally:
        controller.stop()

if __name__ == "__main__":
    main()