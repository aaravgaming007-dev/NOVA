import speech_recognition as sr
import sounddevice as sd
import numpy as np
import io
import wave
import time
from config import SAMPLE_RATE

class STTEngine:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_time_limit = 7
        self.recognizer.non_speaking_duration = 0.5

    def listen_for_command(self, max_duration_sec: int = 7) -> str:
        """
        Dynamically listen for user speech with ultra-low latency (~0.5s silence cutoff).
        Stops recording cleanly right after speech completes to eliminate delays.
        """
        print("[STT] Dynamic voice listener active...")
        chunk_duration = 0.1  # 100ms chunks
        chunk_samples = int(SAMPLE_RATE * chunk_duration)
        
        frames = []
        speech_started = False
        silence_chunks = 0
        silence_threshold_energy = 350
        max_silence_chunks_after_speech = 5  # 0.5s of silence cuts off recording cleanly
        max_wait_chunks_before_speech = 30   # 3.0s wait timeout for user to start speaking

        total_chunks = 0
        max_total_chunks = int(max_duration_sec / chunk_duration)

        try:
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype='int16') as stream:
                while total_chunks < max_total_chunks:
                    data, _ = stream.read(chunk_samples)
                    total_chunks += 1
                    frames.append(data)

                    # Compute RMS energy of chunk
                    audio_data_np = np.frombuffer(data, dtype=np.int16).astype(np.float32)
                    rms = float(np.sqrt(np.mean(audio_data_np ** 2))) if len(audio_data_np) > 0 else 0.0

                    if rms > silence_threshold_energy:
                        speech_started = True
                        silence_chunks = 0
                    elif speech_started:
                        silence_chunks += 1
                        if silence_chunks >= max_silence_chunks_after_speech:
                            print(f"[STT] Speech end detected cleanly after {total_chunks * chunk_duration:.1f}s.")
                            break
                    else:
                        # Waiting for speech to start
                        if total_chunks >= max_wait_chunks_before_speech:
                            print("[STT] No speech detected (timeout).")
                            return ""

            if not speech_started or not frames:
                return ""

            # Combine all recorded audio frames
            audio_bytes = np.concatenate(frames, axis=0).tobytes()

            byte_io = io.BytesIO()
            with wave.open(byte_io, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2) # 16-bit PCM
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(audio_bytes)

            byte_io.seek(0)
            with sr.AudioFile(byte_io) as source:
                audio_data = self.recognizer.record(source)

            # Perform fast Google Speech Recognition
            text = self.recognizer.recognize_google(audio_data)
            print(f"[STT] User Spoke: {text}")
            return text.strip()

        except sr.UnknownValueError:
            print("[STT] Could not understand speech audio")
            return ""
        except sr.RequestError as e:
            print(f"[STT] Speech recognition request failed: {e}")
            return ""
        except Exception as e:
            print(f"[STT] Listener fallback via SpeechRecognition Microphone...")
            return self._fallback_listen_microphone()

    def _fallback_listen_microphone(self) -> str:
        """Fallback standard microphone capture using PyAudio / SpeechRecognition."""
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = self.recognizer.listen(source, timeout=4, phrase_time_limit=7)
                return self.recognizer.recognize_google(audio).strip()
        except Exception as e:
            print(f"[STT] Fallback microphone error: {e}")
            return ""


