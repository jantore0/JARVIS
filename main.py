# main.py
from ai_handler import AIHandler
from command_handler import CommandHandler
from voice_processor import VoiceProcessor
import time
import threading

# Start video processing when main starts
try:
    from video_processor import run_webcam, choose_camera
except Exception:
    run_webcam = None
    choose_camera = None

class JARVIS:
    def __init__(self):
        print("🚀 Initializing JARVIS with System Control...")
        
        self.voice_processor = VoiceProcessor()
        self.ai_handler = AIHandler()
        self.command_handler = CommandHandler(self.ai_handler, self.voice_processor)
        
        self.voice_processor.speak("JARVIS initialized. System control ready.")
        
    def process_command(self, text: str):
        """Process command and respond"""
        try:
            response = self.command_handler.process_command(text)
            self.voice_processor.speak(response)
        except Exception as e:
            print(f"❌ Error: {e}")
            self.voice_processor.speak("I encountered an error")
    
    def run_voice_mode(self):
        """Run in voice-activated mode with system control"""
        print("\n" + "="*70)
        print("🎛️  JARVIS SYSTEM CONTROL ACTIVATED")
        print("🔊 VOLUME COMMANDS:")
        print("   - 'volume up' or 'volume up 20'")
        print("   - 'volume down' or 'volume down 15'") 
        print("   - 'set volume to 50'")
        print("   - 'mute' / 'unmute'")
        print("\n💡 BRIGHTNESS COMMANDS:")
        print("   - 'brightness up' / 'brightness down'")
        print("   - 'set brightness to 80'")
        print("\n🔒 SYSTEM COMMANDS:")
        print("   - 'lock system'")
        print("   - 'shutdown' (30 second delay)")
        print("   - 'sleep'")
        print("   - 'cancel shutdown'")
        print("\n🎵 MUSIC COMMANDS:")
        print("   - 'play AC DC'")
        print("   - 'play music'")
        print("   - 'stop music'")
        print("\n🔍 SEARCH: 'search [anything]'")
        print("="*70 + "\n")
        
        self.voice_processor.speak("System control active")
        
        # Start continuous listening in push-to-talk mode: will only listen when you press 'O'
        self.voice_processor.start_continuous_listening(self.process_command, activation_mode='push_to_talk', push_key='o')
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down...")
        finally:
            self.voice_processor.stop_listening()
    
    def run_interactive_mode(self):
        """Run in text input mode"""
        print("\n" + "="*60)
        print("⌨️  JARVIS WITH SYSTEM CONTROL")
        print("🎛️  Try these system commands:")
        print("   - volume up")
        print("   - volume down") 
        print("   - set volume to 75")
        print("   - mute / unmute")
        print("   - brightness up / down")
        print("   - lock system")
        print("   - shutdown")
        print("="*60 + "\n")
        
        try:
            while True:
                user_input = input("👤 YOU: ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ['exit', 'quit', 'stop']:
                    self.voice_processor.speak("Shutting down system control.")
                    break
                elif user_input.lower() == 'voice':
                    print("🔄 Switching to voice mode...")
                    self.run_voice_mode()
                    break
                3
                    
                self.process_command(user_input)
                print()
                    
        except KeyboardInterrupt:
            self.voice_processor.speak("System control ending.")
        finally:
            self.voice_processor.stop()

def main():
    print("🎛️  JARVIS System Controller")
    print("1. 🎤 Voice Mode (Speak commands)")
    print("2. ⌨️  Text Mode (Type commands)")
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    # Start video in background if available (prefer USB/external camera first)
    if run_webcam and choose_camera:
        try:
            cam_source = choose_camera()
        except Exception:
            cam_source = 0

        try:
            t = threading.Thread(target=run_webcam, args=(cam_source,), daemon=True)
            t.start()
            print(f"🎥 Video started on camera {cam_source}")
        except Exception as e:
            print(f"⚠️ Could not start video: {e}")

    jarvis = JARVIS()
    
    if choice == "1":
        jarvis.run_voice_mode()
    else:
        jarvis.run_interactive_mode()

if __name__ == "__main__":
    main()