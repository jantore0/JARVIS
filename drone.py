from codrone_edu.drone import *
import keyboard
import time

# Initialize the drone
drone = Drone()
drone.pair()

# Flight parameters
speed = 30  # Adjust speed (0-100)
turn_speed = 30

print("=== CoDrone Keyboard Controls ===")
print("W/S: Forward/Backward")
print("A/D: Left/Right")
print("Q/E: Turn Left/Right")
print("Up/Down Arrow: Increase/Decrease Altitude")
print("Space: Takeoff")
print("L: Land")
print("H: Hover (stop all movement)")
print("ESC: Emergency stop and exit")
print("+/-: Increase/Decrease speed")
print("================================\n")

try:
    while True:
        # Takeoff and landing
        if keyboard.is_pressed('space'):
            print("Taking off...")
            drone.takeoff()
            time.sleep(0.5)
        
        if keyboard.is_pressed('l'):
            print("Landing...")
            drone.land()
            time.sleep(0.5)
        
        # Emergency stop
        if keyboard.is_pressed('esc'):
            print("Emergency stop!")
            drone.emergency_stop()
            break
        
        # Hover (stop all movement)
        if keyboard.is_pressed('h'):
            drone.hover()
            print("Hovering...")
            time.sleep(0.2)
        
        # Movement controls
        roll = 0  # Left/Right
        pitch = 0  # Forward/Backward
        yaw = 0  # Rotation
        throttle = 0  # Up/Down
        
        # Forward/Backward
        if keyboard.is_pressed('w'):
            pitch = speed
        if keyboard.is_pressed('s'):
            pitch = -speed
        
        # Left/Right
        if keyboard.is_pressed('a'):
            roll = -speed
        if keyboard.is_pressed('d'):
            roll = speed
        
        # Rotation
        if keyboard.is_pressed('q'):
            yaw = -turn_speed
        if keyboard.is_pressed('e'):
            yaw = turn_speed
        
        # Altitude
        if keyboard.is_pressed('up'):
            throttle = speed
        if keyboard.is_pressed('down'):
            throttle = -speed
        
        # Speed adjustment
        if keyboard.is_pressed('+') or keyboard.is_pressed('='):
            speed = min(100, speed + 5)
            print(f"Speed: {speed}")
            time.sleep(0.2)
        if keyboard.is_pressed('-'):
            speed = max(10, speed - 5)
            print(f"Speed: {speed}")
            time.sleep(0.2)
        
        # Send movement command if any input detected
        if roll != 0 or pitch != 0 or yaw != 0 or throttle != 0:
            drone.set_roll(roll)
            drone.set_pitch(pitch)
            drone.set_yaw(yaw)
            drone.set_throttle(throttle)
            drone.move()
        
        # Small delay to prevent overwhelming the drone
        time.sleep(0.05)

except KeyboardInterrupt:
    print("\nProgram interrupted")

finally:
    print("Landing and closing connection...")
    try:
        drone.land()
        time.sleep(5)  # Wait for landing to complete
    except:
        pass
    try:
        drone.close()
    except:
        pass
    print("Done!")