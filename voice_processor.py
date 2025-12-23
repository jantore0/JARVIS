# voice_processor_elevenlabs.py (updated)
import os
import requests
import json
import io
import pygame
import time
import platform
import wave
import tempfile
import subprocess
import os
import sys
import threading
import pyaudio
import vosk
import queue
from typing import Optional

class VoiceProcessor:
    def __init__(self, model_path: str = "models/vosk-model-en-us-0.22", audio_device_index: Optional[int] = None, output_device_index: Optional[int] = None, voice_id: Optional[str] = None):
        # 🔑 Your ElevenLabs API key
        self.elevenlabs_api_key = "sk_cc62e4b88abaa9fde4a808100a7813729743f6819746a764"
        # Preferred PyAudio input device index (None = auto-select)
        self.audio_device_index = audio_device_index
        # Preferred PyAudio output device index (None = use pygame / system default)
        self.output_device_index = output_device_index

        # Voice id selection: prefer explicit parameter, then environment variable, then default
        env_voice = os.environ.get("ELEVENLABS_VOICE_ID") or os.environ.get("XI_VOICE_ID")
        self.voice_id = voice_id or env_voice or "pNInz6obpgDQGcFmaJgB"  # default voice (Adam)
        
        # Initialize pygame for audio playback
        pygame.mixer.init()
        
        # Voice recognition setup
        self.model_path = model_path
        self.is_listening = False
        # Flag to allow/disallow TTS playback while other audio (music) is playing
        self.speech_enabled = True
        self.vosk_model = None
        self.recognizer = None
        
        # Initialize voice recognition
        self._init_voice_recognition()
        
        if self.elevenlabs_api_key == "YOUR_ELEVENLABS_API_KEY_HERE":
            print("❌ Please set your ElevenLabs API key!")
        else:
            print("✅ ElevenLabs configured for JARVIS voice")

        # If no audio device index provided, try to auto-choose a USB/external mic
        if self.audio_device_index is None:
            try:
                # Auto-choose a likely external mic first
                idx = self.choose_input_device()
                if idx is not None:
                    # If we're in an interactive terminal and multiple distinct device types exist,
                    # offer the user a choice between USB (external) and built-in microphones.
                    if sys.stdin.isatty():
                        chosen = self._ask_user_choose_builtin_or_usb(preselected_index=idx)
                        if chosen is not None:
                            self.audio_device_index = chosen
                        else:
                            self.audio_device_index = idx
                    else:
                        self.audio_device_index = idx
                    print(f"[VoiceProcessor] selected audio input device index: {self.audio_device_index}")
            except Exception:
                pass

        # If no output device specified, attempt to auto-select a likely external output
        if getattr(self, 'output_device_index', None) is None:
            try:
                out_idx = self.choose_output_device()
                if out_idx is not None:
                    if sys.stdin.isatty():
                        chosen_out = self._ask_user_choose_output(preselected_index=out_idx)
                        if chosen_out is not None:
                            self.output_device_index = chosen_out
                        else:
                            self.output_device_index = out_idx
                    else:
                        self.output_device_index = out_idx
                    print(f"[VoiceProcessor] selected audio output device index: {self.output_device_index}")
            except Exception:
                pass

    def _ask_user_choose_builtin_or_usb(self, preselected_index: Optional[int] = None) -> Optional[int]:
        """If multiple input devices are present, prompt the user to choose between USB (external)
        and built-in microphones. Returns the selected device index or None to accept preselected.
        """
        try:
            devices = self.list_input_devices()
            if not devices:
                return None

            # Classify devices into usb/external vs builtin/other
            usb_candidates = []
            builtin_candidates = []
            other = []

            usb_keywords = ('usb', 'external', 'logitech', 'usb audio', 'uac', 'headset')
            builtin_keywords = ('built-in', 'built in', 'internal', 'microphone array', 'stereo mix')

            for idx, name in devices:
                lname = (name or '').lower()
                if any(k in lname for k in usb_keywords):
                    usb_candidates.append((idx, name))
                elif any(k in lname for k in builtin_keywords):
                    builtin_candidates.append((idx, name))
                else:
                    other.append((idx, name))

            # If no clear distinction, return None to accept preselected
            if not usb_candidates and not builtin_candidates:
                return None

            print("\nMultiple microphone types detected. Choose which to use:")
            if usb_candidates:
                print("[1] USB / External microphones:")
                for i, (idx, name) in enumerate(usb_candidates, start=1):
                    print(f"   {i}. index={idx} name='{name}'")
            else:
                print("[1] No USB / External microphones detected.")

            if builtin_candidates:
                print("[2] Built-in / Internal microphones:")
                for i, (idx, name) in enumerate(builtin_candidates, start=1):
                    print(f"   {i}. index={idx} name='{name}'")
            else:
                print("[2] No built-in / internal microphones detected.")

            print("[Enter] accept automatic selection\n")
            choice = input("Choose 1 for USB, 2 for Built-in, or Enter to accept auto: ").strip()
            if not choice:
                return None
            if choice == '1' and usb_candidates:
                # If multiple, pick the first USB candidate
                return usb_candidates[0][0]
            if choice == '2' and builtin_candidates:
                return builtin_candidates[0][0]
            # If user typed an index directly, try to parse and accept if valid
            try:
                v = int(choice)
                for idx, _ in devices:
                    if idx == v:
                        return v
            except Exception:
                pass
            return None
        except Exception:
            return None

    def _ask_user_choose_output(self, preselected_index: Optional[int] = None) -> Optional[int]:
        """Prompt the user to choose an output device (USB/external vs built-in).

        Returns the chosen device index or None to accept preselected.
        """
        try:
            devices = self.list_output_devices()
            if not devices:
                return None

            usb_candidates = []
            builtin_candidates = []
            other = []

            usb_keywords = ('usb', 'external', 'headset', 'speaker', 'logitech')
            builtin_keywords = ('built-in', 'built in', 'internal')

            for idx, name in devices:
                lname = (name or '').lower()
                if any(k in lname for k in usb_keywords):
                    usb_candidates.append((idx, name))
                elif any(k in lname for k in builtin_keywords):
                    builtin_candidates.append((idx, name))
                else:
                    other.append((idx, name))

            print("\nDetected output audio devices:")
            for idx, name in devices:
                print(f"  index={idx} name='{name}'")

            print("\nChoose output device type:")
            print("[1] USB / External (if available)")
            print("[2] Built-in / Internal (if available)")
            print("[Enter] accept automatic selection\n")
            choice = input("Choose 1 for USB, 2 for Built-in, or Enter to accept auto: ").strip()
            if not choice:
                return None
            if choice == '1' and usb_candidates:
                return usb_candidates[0][0]
            if choice == '2' and builtin_candidates:
                return builtin_candidates[0][0]
            try:
                v = int(choice)
                for idx, _ in devices:
                    if idx == v:
                        return v
            except Exception:
                pass
            return None
        except Exception:
            return None

    @staticmethod
    def list_input_devices() -> list:
        """Return a list of (index, name) tuples for input devices."""
        devices = []
        try:
            p = pyaudio.PyAudio()
            for i in range(p.get_device_count()):
                try:
                    info = p.get_device_info_by_index(i)
                    if info.get('maxInputChannels', 0) > 0:
                        devices.append((i, info.get('name', '')))
                except Exception:
                    continue
        except Exception:
            return devices
        finally:
            try:
                p.terminate()
            except Exception:
                pass
        return devices

    @staticmethod
    def list_output_devices() -> list:
        """Return a list of (index, name) tuples for output devices."""
        devices = []
        try:
            p = pyaudio.PyAudio()
            for i in range(p.get_device_count()):
                try:
                    info = p.get_device_info_by_index(i)
                    if info.get('maxOutputChannels', 0) > 0:
                        devices.append((i, info.get('name', '')))
                except Exception:
                    continue
        except Exception:
            return devices
        finally:
            try:
                p.terminate()
            except Exception:
                pass
        return devices

    @staticmethod
    def choose_input_device(prefer_usb: bool = True) -> Optional[int]:
        """Choose an input device index, preferring USB/external devices when possible.

        Returns the device index or `None` if none found.
        """
        try:
            devices = VoiceProcessor.list_input_devices()
            if not devices:
                return None

            # keywords indicating external/USB microphones
            keywords = ('usb', 'external', 'logitech', 'microphone array', 'amd', 'usb audio', 'uac', 'headset', 'mic')

            # prefer matches on keywords in device name
            for idx, name in devices:
                lname = (name or '').lower()
                if any(k in lname for k in keywords):
                    return idx

            # if no keyword matches, prefer non-zero device index (often external)
            for idx, name in devices:
                if idx != 0:
                    return idx

            # fallback to first available
            return devices[0][0]
        except Exception:
            return None

    @staticmethod
    def choose_output_device(prefer_usb: bool = True) -> Optional[int]:
        """Choose an output device index, preferring USB/external devices when possible."""
        try:
            devices = VoiceProcessor.list_output_devices()
            if not devices:
                return None

            keywords = ('usb', 'external', 'logitech', 'headset', 'speakers', 'usb audio')
            for idx, name in devices:
                lname = (name or '').lower()
                if any(k in lname for k in keywords):
                    return idx

            for idx, name in devices:
                if idx != 0:
                    return idx

            return devices[0][0]
        except Exception:
            return None
    
    def _init_voice_recognition(self):
        """Initialize Vosk voice recognition"""
        try:
            print("🎤 Initializing voice recognition...")
            self.vosk_model = vosk.Model(self.model_path)
            self.recognizer = vosk.KaldiRecognizer(self.vosk_model, 16000)
            print("✅ Voice recognition ready")
        except Exception as e:
            print(f"❌ Voice recognition init failed: {e}")
            self.vosk_model = None
    
    def speak(self, text: str):
        """Use ElevenLabs for movie-quality JARVIS voice.

        If `self.speech_enabled` is False, this returns immediately (suppresses speech).
        """
        if not getattr(self, "speech_enabled", True):
            # Speech disabled (e.g., music is playing) — do nothing
            return

        if self.elevenlabs_api_key == "YOUR_ELEVENLABS_API_KEY_HERE":
            print(f"🔊 JARVIS: {text}")
            return
            
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.elevenlabs_api_key
            }
            
            data = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.3,
                    "similarity_boost": 0.7,
                    "style": 0.2,
                    "use_speaker_boost": True
                }
            }
            
            print(f"🔊 JARVIS: {text}")
            
            response = requests.post(url, json=data, headers=headers, timeout=30)

            if response.status_code == 200:
                audio_bytes = response.content

                # If user selected an output device, attempt to play via PyAudio routed to that device.
                if getattr(self, 'output_device_index', None) is not None:
                    try:
                        if self._has_ffmpeg():
                            self._play_audio_bytes_to_output_device(audio_bytes, self.output_device_index)
                            return
                        else:
                            print("[VoiceProcessor] ffmpeg not found — falling back to default audio output")
                    except Exception as e:
                        print(f"[VoiceProcessor] audio routing failed: {e}; falling back to default output")

                # Fallback: play via pygame (system default output)
                audio_file = io.BytesIO(audio_bytes)
                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.play()

                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)

            else:
                print(f"❌ ElevenLabs error: {response.text}")
                print(f"🔊 JARVIS: {text}")
                
        except Exception as e:
            print(f"❌ Voice error: {e}")
            print(f"🔊 JARVIS: {text}")

    def _has_ffmpeg(self) -> bool:
        try:
            subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            return False

    def _play_audio_bytes_to_output_device(self, audio_bytes: bytes, output_device_index: int) -> None:
        """Convert audio bytes (mp3/ogg) to WAV via ffmpeg and play to a specific PyAudio output device."""
        tmp_mp3 = None
        tmp_wav = None
        try:
            tmp_mp3 = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            tmp_mp3.write(audio_bytes)
            tmp_mp3.flush()
            tmp_mp3.close()

            tmp_wav = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
            tmp_wav.close()

            # Convert to WAV 16k mono for playback compatibility
            cmd = [
                'ffmpeg', '-y', '-i', tmp_mp3.name,
                '-ar', '16000', '-ac', '1', tmp_wav.name
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

            wf = wave.open(tmp_wav.name, 'rb')
            p = pyaudio.PyAudio()

            stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                            channels=wf.getnchannels(),
                            rate=wf.getframerate(),
                            output=True,
                            output_device_index=output_device_index)

            chunk = 1024
            data = wf.readframes(chunk)
            while data:
                stream.write(data)
                data = wf.readframes(chunk)

            stream.stop_stream()
            stream.close()
            wf.close()
            p.terminate()

        finally:
            try:
                if tmp_mp3 is not None:
                    os.unlink(tmp_mp3.name)
            except Exception:
                pass
            try:
                if tmp_wav is not None:
                    os.unlink(tmp_wav.name)
            except Exception:
                pass

    def disable_speech(self) -> None:
        """Disable TTS output until `enable_speech` is called."""
        self.speech_enabled = False

    def set_voice_id(self, voice_id: str) -> None:
        """Set ElevenLabs voice id to use for TTS.

        Example voice ids can be retrieved from the ElevenLabs API (see instructions).
        """
        self.voice_id = voice_id

    def enable_speech(self) -> None:
        """Re-enable TTS output."""
        self.speech_enabled = True
    
    def listen(self, timeout=10) -> str:
        """Listen for voice input with timeout"""
        if not self.vosk_model:
            return ""
            
        try:
            audio = pyaudio.PyAudio()
            stream = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=4096
            )
            
            print("🎤 Listening... (Speak now)")
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                data = stream.read(2048, exception_on_overflow=False)
                
                if self.recognizer.AcceptWaveform(data):
                    result = json.loads(self.recognizer.Result())
                    text = result.get('text', '').strip()
                    if text:
                        print(f"👤 You said: {text}")
                        stream.stop_stream()
                        stream.close()
                        audio.terminate()
                        return text
            
            stream.stop_stream()
            stream.close()
            audio.terminate()
            print("⏰ Listening timeout")
            return ""
            
        except Exception as e:
            print(f"❌ Listening error: {e}")
            return ""
    
    def start_continuous_listening(self, callback, activation_mode: str = "wake_word", wake_word: str = "jarvis", wake_cooldown: float = 3.0, push_key: str = 'o'):
        """Start continuous voice listening that only activates on the wake word.

        Behavior:
        - Ignores ambient speech until the wake word (default: 'jarvis') is heard.
        - After wake-word detection, prompts the user and records a full command via `listen()`.
        - Calls `callback(command)` with the captured command (if any).
        - Respects `wake_cooldown` (seconds) to avoid repeated activations.
        """
        if not self.vosk_model:
            print("❌ Voice recognition not available")
            return

        self.is_listening = True
        self.command_callback = callback

        def listen_loop():
            audio = pyaudio.PyAudio()

            while self.is_listening:
                try:
                    stream = audio.open(
                        format=pyaudio.paInt16,
                        channels=1,
                        rate=16000,
                        input=True,
                        frames_per_buffer=4096
                    )

                    # Two activation modes supported:
                    # - 'wake_word': listen passively and activate on wake word
                    # - 'push_to_talk': don't listen until the user presses a key (push_key)
                    if activation_mode == 'push_to_talk':
                        print(f"🔊 Push-to-talk active — press '{push_key.upper()}' to speak (global if keyboard module available)")
                    else:
                        print(f"🔊 Wake-word listener active (say '{wake_word}' to trigger)")
                    last_wake_word_time = 0.0

                    while self.is_listening:
                        if activation_mode == 'push_to_talk':
                            # Prefer global hotkey detection if `keyboard` is available, otherwise
                            # fall back to console key detection using msvcrt (Windows-only) or typing 'o' + Enter.
                            try:
                                # Try global keyboard module first
                                import keyboard

                                # Wait until push_key is pressed
                                keyboard.wait(push_key)
                                # brief debounce
                                time.sleep(0.1)

                                if not self.is_listening:
                                    break

                                print("🎤 Push-to-talk activated — listening for command")
                                command = self.listen(timeout=10)
                                if command:
                                    try:
                                        self.command_callback(command)
                                    except Exception as e:
                                        print(f"❌ Command callback error: {e}")
                                else:
                                    print("⏱️ No command received during push-to-talk")
                                continue
                            except Exception:
                                # keyboard not available — try msvcrt (console key detection on Windows)
                                if platform.system() == 'Windows':
                                    try:
                                        import msvcrt

                                        if msvcrt.kbhit():
                                            ch = msvcrt.getwch()
                                            if ch.lower() == push_key.lower():
                                                print("🎤 Push-to-talk key pressed — listening for command")
                                                command = self.listen(timeout=10)
                                                if command:
                                                    try:
                                                        self.command_callback(command)
                                                    except Exception as e:
                                                        print(f"❌ Command callback error: {e}")
                                                else:
                                                    print("⏱️ No command received during push-to-talk")
                                                # small delay to avoid capturing the same key again
                                                time.sleep(0.2)
                                                continue
                                    except Exception:
                                        # fallback: typed input reactor — user types push_key + Enter to trigger
                                        try:
                                            inp = input().strip().lower()
                                            if inp == push_key.lower():
                                                print("🎤 Push-to-talk typed trigger — listening for command")
                                                command = self.listen(timeout=10)
                                                if command:
                                                    try:
                                                        self.command_callback(command)
                                                    except Exception as e:
                                                        print(f"❌ Command callback error: {e}")
                                                else:
                                                    print("⏱️ No command received during push-to-talk")
                                        except Exception:
                                            # avoid busy-looping if input() is not available
                                            time.sleep(0.1)
                                            continue
                                    # small pause so we don't spin the thread when relying on msvcrt polling
                                    time.sleep(0.05)

                        # FALLBACK: wake_word behavior (original)
                        data = stream.read(2048, exception_on_overflow=False)

                        if self.recognizer.AcceptWaveform(data):
                            result = json.loads(self.recognizer.Result())
                            text = result.get('text', '').strip().lower()

                            if not text:
                                continue

                            print(f"👂 Detected (ambient): {text}")

                            current_time = time.time()
                            # Check for wake word
                            if wake_word in text and (current_time - last_wake_word_time) > wake_cooldown:
                                print("🎯 Wake word detected!")
                                last_wake_word_time = current_time
                                # Prompt the user and actively listen for a command
                                try:
                                    self.speak("Yes?")
                                except Exception:
                                    pass

                                command = self.listen(timeout=10)
                                if command:
                                    print(f"📝 Command after wake: {command}")
                                    # Pass command to callback for handling
                                    try:
                                        self.command_callback(command)
                                    except Exception as e:
                                        print(f"❌ Command callback error: {e}")
                                else:
                                    print("⏱️ No command received after wake word")

                            # Optional: allow a spoken shutdown phrase at any time
                            elif any(word in text for word in ['exit', 'stop', 'shutdown', 'quit']):
                                print("🔒 Shutdown phrase detected; stopping listener")
                                try:
                                    self.speak("Shutting down JARVIS. Goodbye.")
                                except Exception:
                                    pass
                                self.is_listening = False
                                break

                    try:
                        stream.stop_stream()
                        stream.close()
                    except Exception:
                        pass

                except Exception as e:
                    print(f"❌ Continuous listening error: {e}")
                    time.sleep(1)

            try:
                audio.terminate()
            except:
                pass

        self.listening_thread = threading.Thread(target=listen_loop, daemon=True)
        self.listening_thread.start()
    
    def stop_listening(self):
        """Stop continuous listening"""
        self.is_listening = False
    
    def stop(self):
        """Clean up"""
        self.stop_listening()
        try:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        except:
            pass