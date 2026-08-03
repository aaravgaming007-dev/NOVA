import os
import tempfile
import threading
import asyncio
import ctypes
import win32com.client
import pythoncom
import edge_tts

class TTSEngine:
    def __init__(self):
        self.lock = threading.Lock()
        self.jarvis_voice = "en-GB-RyanNeural"  # Official British male AI voice (Iron Man JARVIS)
        self.stop_event = threading.Event()
        self.current_alias = None

    def stop(self):
        """Immediately halt active speech output and close MCI audio handles."""
        print("[TTS] Emergency Stop signal received. Halting speech playback...")
        self.stop_event.set()
        try:
            mci = ctypes.windll.winmm.mciSendStringW
            if self.current_alias:
                mci(f'stop {self.current_alias}', None, 0, 0)
                mci(f'close {self.current_alias}', None, 0, 0)
            mci('close all', None, 0, 0)
        except Exception as e:
            print(f"[TTS] MCI stop error: {e}")

    def speak(self, text: str):
        """
        Speak text aloud with authentic British JARVIS AI voice.
        Tries high-quality Edge-TTS first, falls back to Windows SAPI5 offline voice.
        """
        if not text or not text.strip():
            return

        self.stop_event.clear()

        with self.lock:
            if self.stop_event.is_set():
                return

            print(f"[TTS] Speaking: {text}")
            success = self._speak_edge_tts(text)

            if not success and not self.stop_event.is_set():
                self._speak_sapi5(text)

    def _speak_edge_tts(self, text: str) -> bool:
        """Generate and play British AI voice using Edge-TTS and native Windows MCI player."""
        try:
            if self.stop_event.is_set():
                return False

            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                temp_filename = fp.name

            async def _generate():
                communicate = edge_tts.Communicate(text, self.jarvis_voice)
                await communicate.save(temp_filename)

            # Run async edge-tts synthesis
            asyncio.run(_generate())

            if self.stop_event.is_set():
                try:
                    os.remove(temp_filename)
                except Exception:
                    pass
                return False

            if os.path.exists(temp_filename) and os.path.getsize(temp_filename) > 0:
                # Play audio natively via Windows MCI API (winmm.dll)
                mci = ctypes.windll.winmm.mciSendStringW
                alias = f"jarvis_{os.path.basename(temp_filename).replace('.', '_')}"
                self.current_alias = alias
                
                mci(f'open "{temp_filename}" alias {alias}', None, 0, 0)
                mci(f'play {alias} wait', None, 0, 0)
                mci(f'close {alias}', None, 0, 0)
                self.current_alias = None

                try:
                    os.remove(temp_filename)
                except Exception:
                    pass
                return True

            return False
        except Exception as e:
            print(f"[TTS] Edge-TTS exception: {e}")
            return False

    def _speak_sapi5(self, text: str):
        """Offline fallback voice using Windows SAPI5 COM engine."""
        if self.stop_event.is_set():
            return

        try:
            pythoncom.CoInitialize()
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            
            # Select male voice if available
            voices = speaker.GetVoices()
            for voice in voices:
                desc = voice.GetDescription().lower()
                if "david" in desc or "mark" in desc or "george" in desc or "male" in desc:
                    speaker.Voice = voice
                    break

            speaker.Rate = 1     # Slightly faster speed
            speaker.Volume = 100 # Max volume
            speaker.Speak(text)
        except Exception as e:
            print(f"[TTS] SAPI5 speak failed: {e}")
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass


