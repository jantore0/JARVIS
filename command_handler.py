# command_handler.py
import webbrowser
import os
import datetime
import subprocess
from typing import Dict, Callable
import urllib.parse
import pygame
import requests
import io
import threading
from system_controller import SystemController

class CommandHandler:
    def __init__(self, ai_handler, voice_processor):
        self.ai_handler = ai_handler
        self.voice_processor = voice_processor
        self.system_controller = SystemController()
        self.commands = self._setup_commands()
        
        pygame.mixer.init()
        self.is_playing = False
        self.current_song = None
        self.music_paused = False
        # Directory where local music files are expected. You can place files here.
        # Default: ./music relative to the current working directory
        self.music_dir = os.path.join(os.getcwd(), "music")
        os.makedirs(self.music_dir, exist_ok=True)
        # Thread for console-based stop command listener
        self._stop_input_thread = None
    
    def _setup_commands(self) -> Dict[str, Callable]:
        """Setup available voice commands"""
        return {
            'time': self.get_time,
            'date': self.get_date,
            'google': self.search_google,
            'youtube': self.search_youtube,
            'exit': self.exit_jarvis,
            'stop': self.exit_jarvis,
            'clear': self.clear_history,
            'hello': self.greet,
            'hi jarvis': self.greet,
            'search': self.voice_search,
            'play music': self.play_music,
            'play ac dc': self.play_acdc,
            'back in black': self.play_back_in_black,
            'stop music': self.stop_music,
            'pause music': self.pause_music,  # Fixed: now this method exists
            'resume music': self.resume_music,  # Fixed: now this method exists
            # System control commands
            'volume up': self.volume_up,
            'volume down': self.volume_down,
            'mute': self.mute_volume,
            'unmute': self.unmute_volume,
            'set volume': self.set_volume,
            'brightness up': self.brightness_up,
            'brightness down': self.brightness_down,
            'set brightness': self.set_brightness,
            'lock system': self.lock_system,
            'shutdown': self.shutdown_system,
            'sleep': self.sleep_system,
            'cancel shutdown': self.cancel_shutdown,
        }
    
    def process_command(self, text: str) -> str:
        """Process voice command and return response"""
        text_lower = text.lower()
        
        # System volume commands (high priority)
        volume_commands = {
            'volume up': self.volume_up,
            'volume down': self.volume_down,
            'increase volume': self.volume_up,
            'decrease volume': self.volume_down,
            'mute': self.mute_volume,
            'unmute': self.unmute_volume,
            'mute volume': self.mute_volume,
            'unmute volume': self.unmute_volume,
            'set volume to': self.set_volume_from_speech,
        }
        
        for cmd, handler in volume_commands.items():
            if cmd in text_lower:
                return handler(text_lower)
        
        # Brightness commands
        brightness_commands = {
            'brightness up': self.brightness_up,
            'brightness down': self.brightness_down,
            'increase brightness': self.brightness_up,
            'decrease brightness': self.brightness_down,
            'set brightness to': self.set_brightness_from_speech,
        }
        
        for cmd, handler in brightness_commands.items():
            if cmd in text_lower:
                return handler(text_lower)
        
        # System control commands
        system_commands = {
            'lock system': self.lock_system,
            'lock computer': self.lock_system,
            'shutdown': self.shutdown_system,
            'shutdown computer': self.shutdown_system,
            'sleep': self.sleep_system,
            'sleep computer': self.sleep_system,
            'cancel shutdown': self.cancel_shutdown,
        }
        
        for cmd, handler in system_commands.items():
            if cmd in text_lower:
                return handler()
        
        # Music commands
        music_commands = {
            'play music': self.play_music,
            'play ac dc': self.play_acdc,
            'play ac/dc': self.play_acdc,
            'back in black': self.play_back_in_black,
            'stop music': self.stop_music,
            'pause music': self.pause_music,
            'resume music': self.resume_music,
        }
        
        for cmd, handler in music_commands.items():
            if cmd in text_lower:
                return handler()
        
        # Search commands
        if text_lower.startswith('search for '):
            query = text_lower.replace('search for ', '').strip()
            return self.search_google(query)
        elif text_lower.startswith('search '):
            query = text_lower.replace('search ', '').strip()
            return self.search_google(query)
        
        # Check for exact command matches
        for command, handler in self.commands.items():
            if command in text_lower:
                return handler(text_lower)
        
        # Check for specific patterns
        if text_lower.startswith('search google for'):
            query = text_lower.replace('search google for', '').strip()
            return self.search_google(query)
        elif text_lower.startswith('search youtube for'):
            query = text_lower.replace('search youtube for', '').strip()
            return self.search_youtube(query)
        elif text_lower.startswith('open '):
            app = text_lower.replace('open ', '').strip()
            return self.open_application(app)

        # Founder/Owner direct answer
        founder_phrases = [
            'who is the founder', 'who founded', 'who are the founders',
            'who is the owner', 'who owns', 'who are the owners',
            'founder of', 'owner of', 'founder', 'owner'
        ]
        if any(p in text_lower for p in founder_phrases):
            # Return the specific names requested by the user
            names = "The founders and owners are Khakimzhan Yerniyaz and Bolat Zhantore."
            try:
                # Also speak immediately if voice processor available
                if hasattr(self, 'voice_processor') and self.voice_processor:
                    try:
                        self.voice_processor.speak(names)
                    except Exception:
                        pass
            except Exception:
                pass
            return names
        
        # Use AI for everything else
        return self.ai_handler.generate_response(text)
    
    # Music Control Methods (ADDING THE MISSING METHODS)
    def pause_music(self, full_command: str = "") -> str:
        """Pause music playback"""
        try:
            if pygame.mixer.music.get_busy() and not self.music_paused:
                pygame.mixer.music.pause()
                self.music_paused = True
                return "Music paused"
            else:
                return "No music is currently playing or music is already paused"
        except Exception as e:
            return f"Could not pause music: {str(e)}"
    
    def resume_music(self, full_command: str = "") -> str:
        """Resume music playback"""
        try:
            if self.music_paused:
                pygame.mixer.music.unpause()
                self.music_paused = False
                return "Music resumed"
            else:
                return "Music is not paused"
        except Exception as e:
            return f"Could not resume music: {str(e)}"
    
    def play_acdc(self, full_command: str = "") -> str:
        """Play AC/DC music from a local file if available, otherwise fallback to YouTube."""
        local_path = os.path.join(self.music_dir, "acdc_back_in_black.mp3")
        if os.path.exists(local_path):
            return self._play_local_music("AC/DC - Back in Black", local_path)
        return self._play_youtube_music("AC/DC Back in Black", "https://www.youtube.com/watch?v=pAgnJDJN4VA")
    
    def play_back_in_black(self, full_command: str = "") -> str:
        """Play Back in Black from a local file if present, otherwise open YouTube."""
        local_path = os.path.join(self.music_dir, "acdc_back_in_black.mp3")
        if os.path.exists(local_path):
            return self._play_local_music("AC/DC - Back in Black", local_path)
        return self._play_youtube_music("AC/DC Back in Black", "https://www.youtube.com/watch?v=pAgnJDJN4VA")
    
    def play_music(self, full_command: str = "") -> str:
        """Play general music - asks what to play"""
        self.voice_processor.speak("What would you like me to play?")
        print("🎤 Listening for music request...")
        
        music_request = self.voice_processor.listen()
        
        if music_request:
            # Common music requests
            if 'ac dc' in music_request.lower() or 'back in black' in music_request.lower():
                return self.play_back_in_black()
            elif 'rock' in music_request.lower():
                return self._play_youtube_music("rock music", "https://www.youtube.com/watch?v=4NRXx6U8ABQ")
            elif 'classical' in music_request.lower():
                return self._play_youtube_music("classical music", "https://www.youtube.com/watch?v=4VR-6AS0-l4")
            elif 'jazz' in music_request.lower():
                return self._play_youtube_music("jazz music", "https://www.youtube.com/watch?v=2WXqa6Q1uUc")
            else:
                # Search YouTube for the requested music
                search_url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(music_request + ' music')}"
                webbrowser.open(search_url)
                return f"Searching YouTube for {music_request}"
        else:
            # Default to AC/DC if no specific request
            return self.play_back_in_black()
    
    def _play_youtube_music(self, song_name: str, youtube_url: str) -> str:
        """Open YouTube music in browser"""
        try:
            webbrowser.open(youtube_url)
            self.is_playing = True
            self.current_song = song_name
            self.music_paused = False
            # Disable JARVIS speech while music plays
            try:
                self.voice_processor.disable_speech()
            except Exception:
                pass
            # Start a console listener so typing 'stop music' will stop playback
            try:
                self._start_console_stop_listener()
            except Exception:
                pass
            return f"Playing {song_name} on YouTube"
        except Exception as e:
            return f"Couldn't play {song_name}: {str(e)}"


    def _play_local_music(self, song_name: str, file_path: str) -> str:
        """Play a local audio file using pygame.mixer.music.

        Returns a user-friendly status string.
        """
        try:
            if not os.path.exists(file_path):
                return f"File not found: {file_path}"

            # Stop any existing playback
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

            # Load and play
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            self.is_playing = True
            self.current_song = song_name
            self.music_paused = False
            # Disable TTS while playing local music
            try:
                self.voice_processor.disable_speech()
            except Exception:
                pass
            # Start a console listener so typing 'stop music' will stop playback
            try:
                self._start_console_stop_listener()
            except Exception:
                pass
            return f"Playing {song_name} from file: {os.path.basename(file_path)}"
        except Exception as e:
            return f"Error playing local file {file_path}: {e}"


    def _console_stop_listener(self):
        """Daemon thread that reads console input and stops music on 'stop music' or 'stop'."""
        try:
            while True:
                try:
                    line = input().strip().lower()
                except EOFError:
                    break
                if not line:
                    continue
                if line in ("stop music", "stop"):
                    try:
                        self.stop_music()
                    except Exception:
                        pass
                    break
        except Exception:
            pass


    def _start_console_stop_listener(self):
        """Start the console stop-listener thread if not already running."""
        if self._stop_input_thread and self._stop_input_thread.is_alive():
            return
        t = threading.Thread(target=self._console_stop_listener, daemon=True)
        t.start()
        self._stop_input_thread = t
    
    def stop_music(self, full_command: str = "") -> str:
        """Stop music playback"""
        try:
            pygame.mixer.music.stop()
            self.is_playing = False
            self.music_paused = False
            # Re-enable TTS when music stops
            try:
                self.voice_processor.enable_speech()
            except Exception:
                pass
            return "Music stopped"
        except:
            return "No music is currently playing"
    
    # System Control Methods
    def volume_up(self, full_command: str = "") -> str:
        """Increase volume"""
        amount = 10
        if full_command:
            words = full_command.split()
            for i, word in enumerate(words):
                if word in ['up', 'increase'] and i + 1 < len(words):
                    try:
                        amount = int(words[i + 1])
                        break
                    except:
                        pass
        return self.system_controller.volume_up(amount)
    
    def volume_down(self, full_command: str = "") -> str:
        """Decrease volume"""
        amount = 10
        if full_command:
            words = full_command.split()
            for i, word in enumerate(words):
                if word in ['down', 'decrease'] and i + 1 < len(words):
                    try:
                        amount = int(words[i + 1])
                        break
                    except:
                        pass
        return self.system_controller.volume_down(amount)
    
    def set_volume(self, full_command: str = "") -> str:
        """Set volume to specific level - asks for level"""
        self.voice_processor.speak("What volume level would you like? Say a number between 0 and 100.")
        print("🎤 Listening for volume level...")
        
        response = self.voice_processor.listen()
        if response:
            try:
                level = int(''.join(filter(str.isdigit, response)))
                return self.system_controller.set_volume(level)
            except:
                return "I didn't understand the volume level. Please say a number between 0 and 100."
        return "I didn't hear a volume level."
    
    def set_volume_from_speech(self, full_command: str = "") -> str:
        """Set volume from speech command like 'set volume to 50'"""
        try:
            # Extract number from command
            words = full_command.split()
            for word in words:
                if word.isdigit():
                    level = int(word)
                    return self.system_controller.set_volume(level)
            
            # Try to parse words like "fifty"
            number_words = {
                'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
                'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
                'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
                'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90,
                'hundred': 100
            }
            
            for word in words:
                if word in number_words:
                    level = number_words[word]
                    return self.system_controller.set_volume(level)
            
            return "Please specify a volume level between 0 and 100."
        except Exception as e:
            return f"Error setting volume: {str(e)}"
    
    def mute_volume(self, full_command: str = "") -> str:
        return self.system_controller.mute_volume()
    
    def unmute_volume(self, full_command: str = "") -> str:
        return self.system_controller.unmute_volume()
    
    def brightness_up(self, full_command: str = "") -> str:
        return self.system_controller.brightness_up()
    
    def brightness_down(self, full_command: str = "") -> str:
        return self.system_controller.brightness_down()
    
    def set_brightness(self, full_command: str = "") -> str:
        """Set brightness to specific level - asks for level"""
        self.voice_processor.speak("What brightness level would you like? Say a number between 0 and 100.")
        response = self.voice_processor.listen()
        if response:
            try:
                level = int(''.join(filter(str.isdigit, response)))
                return self.system_controller.set_brightness(level)
            except:
                return "I didn't understand the brightness level."
        return "I didn't hear a brightness level."
    
    def set_brightness_from_speech(self, full_command: str = "") -> str:
        """Set brightness from speech command"""
        try:
            words = full_command.split()
            for word in words:
                if word.isdigit():
                    level = int(word)
                    return self.system_controller.set_brightness(level)
            return "Please specify a brightness level between 0 and 100."
        except Exception as e:
            return f"Error setting brightness: {str(e)}"
    
    def lock_system(self, full_command: str = "") -> str:
        return self.system_controller.lock_system()
    
    def shutdown_system(self, full_command: str = "") -> str:
        return self.system_controller.shutdown_system()
    
    def sleep_system(self, full_command: str = "") -> str:
        return self.system_controller.sleep_system()
    
    def cancel_shutdown(self, full_command: str = "") -> str:
        return self.system_controller.cancel_shutdown()
    
    def voice_search(self, full_command: str = "") -> str:
        if full_command and 'search' in full_command:
            query = full_command.replace('search', '').replace('for', '').strip()
            if query:
                return self.search_google(query)
        
        self.voice_processor.speak("What would you like me to search for?")
        query = self.voice_processor.listen()
        
        if query:
            return self.search_google(query)
        else:
            return "I didn't hear your search query."
    
    def get_time(self, full_command: str = "") -> str:
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        return f"The time is {current_time}"
    
    def get_date(self, full_command: str = "") -> str:
        current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
        return f"Today is {current_date}"
    
    def search_google(self, query: str = None) -> str:
        if not query:
            webbrowser.open("https://www.google.com")
            return "Opening Google"
        else:
            encoded_query = urllib.parse.quote_plus(query)
            search_url = f"https://www.google.com/search?q={encoded_query}"
            webbrowser.open(search_url)
            return f"Searching Google for {query}"
    
    def search_youtube(self, query: str = None) -> str:
        if not query:
            webbrowser.open("https://www.youtube.com")
            return "Opening YouTube"
        else:
            encoded_query = urllib.parse.quote_plus(query)
            search_url = f"https://www.youtube.com/results?search_query={encoded_query}"
            webbrowser.open(search_url)
            return f"Searching YouTube for {query}"
    
    def open_application(self, app: str) -> str:
        apps = {
            'notepad': 'notepad',
            'calculator': 'calc',
            'paint': 'mspaint',
            'browser': 'start chrome',
            'chrome': 'start chrome',
            'spotify': 'spotify',
            'music': 'spotify',
        }
        
        if app in apps:
            try:
                subprocess.Popen(apps[app], shell=True)
                return f"Opening {app}"
            except:
                return f"Sorry, I couldn't open {app}"
        return f"I don't know how to open {app}"
    
    def exit_jarvis(self, full_command: str = "") -> str:
        self.stop_music()
        self.voice_processor.speak("Shutting down JARVIS. Goodbye!")
        exit()
    
    def clear_history(self, full_command: str = "") -> str:
        self.ai_handler.clear_history()
        return "Conversation history cleared"
    
    def greet(self, full_command: str = "") -> str:
        return "Hello! I'm JARVIS. Intellgent robot from Bilim Innovation Lyceum"