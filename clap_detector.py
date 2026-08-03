import time
import threading
import numpy as np
import sounddevice as sd
from config import SAMPLE_RATE, CHUNK_SIZE, CLAP_THRESHOLD, CLAP_MIN_INTERVAL, CLAP_MAX_INTERVAL

class ClapDetector:
    def __init__(self, on_double_clap_callback=None):
        self.on_double_clap_callback = on_double_clap_callback
        self.is_running = False
        self.is_enabled = True
        self.stream = None
        self.last_clap_time = 0
        self.lock = threading.Lock()

    def start(self):
        """Start listening for claps in a background thread."""
        if self.is_running:
            return
        self.is_running = True
        thread = threading.Thread(target=self._audio_loop, daemon=True)
        thread.start()

    def stop(self):
        """Stop listening for claps."""
        self.is_running = False
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass
            self.stream = None

    def set_enabled(self, enabled: bool):
        """Enable or disable clap detection temporarily (e.g., when Jarvis is speaking)."""
        with self.lock:
            self.is_enabled = enabled
            if not enabled:
                self.last_clap_time = 0

    def _audio_loop(self):
        """Continuous sounddevice audio callback handler."""
        def callback(indata, frames, time_info, status):
            if not self.is_running or not self.is_enabled:
                return

            # Compute Peak amplitude of audio chunk
            amplitude = np.max(np.abs(indata))

            if amplitude >= CLAP_THRESHOLD:
                current_time = time.time()
                with self.lock:
                    time_diff = current_time - self.last_clap_time
                    if CLAP_MIN_INTERVAL <= time_diff <= CLAP_MAX_INTERVAL:
                        # Double clap detected!
                        self.last_clap_time = 0 # Reset
                        if self.on_double_clap_callback:
                            # Fire callback in a separate thread so audio stream isn't blocked
                            threading.Thread(target=self.on_double_clap_callback, daemon=True).start()
                    else:
                        # Record first clap
                        self.last_clap_time = current_time

        try:
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=callback, blocksize=CHUNK_SIZE):
                while self.is_running:
                    time.sleep(0.1)
        except Exception as e:
            print(f"[ClapDetector] Audio stream error: {e}")
            self.is_running = False
