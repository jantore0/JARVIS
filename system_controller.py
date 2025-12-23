# system_controller.py
import os
import platform
import subprocess
import json
import math

class SystemController:
    def __init__(self):
        self.system = platform.system()
        print(f"🎛️  System controller initialized for {self.system}")
    
    def set_volume(self, level: int) -> str:
        """Set system volume (0-100)"""
        try:
            level = max(0, min(100, level))  # Clamp between 0-100
            
            if self.system == "Windows":
                # Using nircmd for Windows volume control
                try:
                    subprocess.run(f'nircmd setsysvolume {int(level * 655.35)}', shell=True)
                    return f"Volume set to {level}%"
                except:
                    # Alternative method using PowerShell
                    ps_command = f'''
                    $obj = New-Object -ComObject WMPlayer.OCX.7
                    $obj.settings.volume = {level}
                    '''
                    subprocess.run(['powershell', '-Command', ps_command], shell=True)
                    return f"Volume set to {level}%"
            
            elif self.system == "Darwin":  # macOS
                subprocess.run(f"osascript -e 'set volume output volume {level}'", shell=True)
                return f"Volume set to {level}%"
            
            elif self.system == "Linux":
                subprocess.run(f"amixer set Master {level}%", shell=True)
                return f"Volume set to {level}%"
                
        except Exception as e:
            return f"Error setting volume: {str(e)}"
    
    def volume_up(self, amount: int = 10) -> str:
        """Increase volume by specified amount"""
        try:
            if self.system == "Windows":
                subprocess.run(f'nircmd changesysvolume {int(amount * 655.35)}', shell=True)
            elif self.system == "Darwin":
                current_vol = self._get_current_volume()
                new_vol = min(100, current_vol + amount)
                subprocess.run(f"osascript -e 'set volume output volume {new_vol}'", shell=True)
            elif self.system == "Linux":
                subprocess.run(f"amixer set Master {amount}%+", shell=True)
            return f"Volume increased by {amount}%"
        except Exception as e:
            return f"Error increasing volume: {str(e)}"
    
    def volume_down(self, amount: int = 10) -> str:
        """Decrease volume by specified amount"""
        try:
            if self.system == "Windows":
                subprocess.run(f'nircmd changesysvolume -{int(amount * 655.35)}', shell=True)
            elif self.system == "Darwin":
                current_vol = self._get_current_volume()
                new_vol = max(0, current_vol - amount)
                subprocess.run(f"osascript -e 'set volume output volume {new_vol}'", shell=True)
            elif self.system == "Linux":
                subprocess.run(f"amixer set Master {amount}%-", shell=True)
            return f"Volume decreased by {amount}%"
        except Exception as e:
            return f"Error decreasing volume: {str(e)}"
    
    def mute_volume(self) -> str:
        """Mute system volume"""
        try:
            if self.system == "Windows":
                subprocess.run('nircmd mutesysvolume 1', shell=True)
            elif self.system == "Darwin":
                subprocess.run("osascript -e 'set volume output muted true'", shell=True)
            elif self.system == "Linux":
                subprocess.run("amixer set Master mute", shell=True)
            return "Volume muted"
        except Exception as e:
            return f"Error muting volume: {str(e)}"
    
    def unmute_volume(self) -> str:
        """Unmute system volume"""
        try:
            if self.system == "Windows":
                subprocess.run('nircmd mutesysvolume 0', shell=True)
            elif self.system == "Darwin":
                subprocess.run("osascript -e 'set volume output muted false'", shell=True)
            elif self.system == "Linux":
                subprocess.run("amixer set Master unmute", shell=True)
            return "Volume unmuted"
        except Exception as e:
            return f"Error unmuting volume: {str(e)}"
    
    def _get_current_volume(self) -> int:
        """Get current system volume (macOS only for now)"""
        try:
            if self.system == "Darwin":
                result = subprocess.run(
                    "osascript -e 'output volume of (get volume settings)'", 
                    shell=True, capture_output=True, text=True
                )
                return int(result.stdout.strip())
            return 50  # Default fallback
        except:
            return 50
    
    def set_brightness(self, level: int) -> str:
        """Set screen brightness (0-100) - Windows only for now"""
        try:
            if self.system == "Windows":
                # Using nircmd for brightness control
                subprocess.run(f'nircmd setbrightness {level}', shell=True)
                return f"Brightness set to {level}%"
            else:
                return "Brightness control not supported on this system"
        except Exception as e:
            return f"Error setting brightness: {str(e)}"
    
    def brightness_up(self, amount: int = 10) -> str:
        """Increase brightness"""
        try:
            if self.system == "Windows":
                subprocess.run(f'nircmd changebrightness {amount}', shell=True)
                return f"Brightness increased by {amount}%"
            else:
                return "Brightness control not supported on this system"
        except Exception as e:
            return f"Error increasing brightness: {str(e)}"
    
    def brightness_down(self, amount: int = 10) -> str:
        """Decrease brightness"""
        try:
            if self.system == "Windows":
                subprocess.run(f'nircmd changebrightness -{amount}', shell=True)
                return f"Brightness decreased by {amount}%"
            else:
                return "Brightness control not supported on this system"
        except Exception as e:
            return f"Error decreasing brightness: {str(e)}"
    
    def lock_system(self) -> str:
        """Lock the computer"""
        try:
            if self.system == "Windows":
                subprocess.run('rundll32.exe user32.dll,LockWorkStation', shell=True)
            elif self.system == "Darwin":
                subprocess.run('pmset displaysleepnow', shell=True)
            elif self.system == "Linux":
                subprocess.run('gnome-screensaver-command -l', shell=True)
            return "System locked"
        except Exception as e:
            return f"Error locking system: {str(e)}"
    
    def shutdown_system(self, delay: int = 30) -> str:
        """Shutdown computer with delay"""
        try:
            if self.system == "Windows":
                subprocess.run(f'shutdown /s /t {delay}', shell=True)
                return f"System will shutdown in {delay} seconds"
            elif self.system == "Darwin":
                subprocess.run(f'sudo shutdown -h +{delay//60}', shell=True)
                return f"System will shutdown in {delay} seconds"
            elif self.system == "Linux":
                subprocess.run(f'shutdown -h +{delay//60}', shell=True)
                return f"System will shutdown in {delay} seconds"
        except Exception as e:
            return f"Error initiating shutdown: {str(e)}"
    
    def cancel_shutdown(self) -> str:
        """Cancel pending shutdown"""
        try:
            if self.system == "Windows":
                subprocess.run('shutdown /a', shell=True)
            elif self.system in ["Darwin", "Linux"]:
                subprocess.run('sudo shutdown -c', shell=True)
            return "Shutdown cancelled"
        except Exception as e:
            return f"Error cancelling shutdown: {str(e)}"
    
    def sleep_system(self) -> str:
        """Put system to sleep"""
        try:
            if self.system == "Windows":
                subprocess.run('rundll32.exe powrprof.dll,SetSuspendState 0,1,0', shell=True)
            elif self.system == "Darwin":
                subprocess.run('pmset sleepnow', shell=True)
            elif self.system == "Linux":
                subprocess.run('systemctl suspend', shell=True)
            return "System going to sleep"
        except Exception as e:
            return f"Error putting system to sleep: {str(e)}"