# main.py
from ai_handler import AIHandler
from command_handler import CommandHandler
from voice_processor import VoiceProcessor

class JARVIS:
    def __init__(self):
        print("🚀 Initializing JARVIS...")
        
        # Initialize components
        self.voice_processor = VoiceProcessor()
        self.ai_handler = AIHandler()
        self.command_handler = CommandHandler(self.ai_handler, self.voice_processor)
        
        # Greet user only if AI is working
        if self.ai_handler.api_key != "YOUR_ACTUAL_GROQ_API_KEY_HERE":
            self.voice_processor.speak("JARVIS is ready")
        else:
            print("⚠️  Please configure your Groq API key to enable AI features")
        
    def process_command(self, text: str):
        """Process text command and respond"""
        try:
            response = self.command_handler.process_command(text)
            self.voice_processor.speak(response)
        except Exception as e:
            error_msg = f"Error processing command: {str(e)}"
            print(f"Error: {e}")
            # Don't use TTS for errors to avoid threading issues
            print(f"JARVIS: {error_msg}")
    
    def run_interactive_mode(self):
        """Run in interactive text mode"""
        print("\n" + "="*60)
        print("🎯 JARVIS TEXT MODE ACTIVATED")
        print("💡 Type your commands and questions")
        print("📢 JARVIS will respond with voice!")
        print("\n🎮 Available commands:")
        print("   - time, date")
        print("   - google [search term]")
        print("   - youtube [search term]") 
        print("   - open notepad/calculator/paint/browser")
        print("   - clear (clear conversation history)")
        print("   - exit, stop (shutdown JARVIS)")
        print("\n🤖 Anything else: AI-powered conversation")
        print("="*60 + "\n")
        
        try:
            while True:
                user_input = input("👤 YOU: ").strip()
                
                if not user_input:
                    continue
                    
                if user_input.lower() in ['exit', 'quit', 'stop']:
                    print("JARVIS: Shutting down. Goodbye!")
                    break
                
                self.process_command(user_input)
                print()  # Empty line for readability
                    
        except KeyboardInterrupt:
            print("\n\nJARVIS: Shutting down. Goodbye!")
        except Exception as e:
            print(f"Unexpected error: {e}")
        finally:
            self.voice_processor.stop()

def main():
    jarvis = JARVIS()
    jarvis.run_interactive_mode()

if __name__ == "__main__":
    main()