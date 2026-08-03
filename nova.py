import sys
import os
import time
import threading

from ui.app_gui import JarvisGUI
from tts_engine import TTSEngine
from stt_engine import STTEngine
from ai_brain import AIBrain
from clap_detector import ClapDetector
from config import APP_TITLE

class NovaAssistant:
    def __init__(self):
        # Initialize engines
        self.tts = TTSEngine()
        self.stt = STTEngine()
        self.brain = AIBrain()
        self.is_busy = False

        # Initialize GUI
        self.gui = JarvisGUI(
            on_manual_wake_cb=self.trigger_wake_up_sequence,
            on_toggle_clap_cb=self.on_toggle_clap,
            on_save_keys_cb=self.on_reload_keys,
            on_emergency_stop_cb=self.handle_emergency_stop
        )
        self.gui.on_manual_query_cb = self.process_direct_query

        # Initialize Clap Detector
        self.clap_detector = ClapDetector(on_double_clap_callback=self.on_double_clap_detected)
        self.clap_detector.start()

        # Log startup
        self.gui.append_log("SYSTEM", "NOVA Neural Core Initialized.")
        self.gui.append_log("SYSTEM", "Clap Detection Active: Listening for 2 claps...")

    def handle_emergency_stop(self):
        """Halt all active speech output and reset NOVA to idle standby mode."""
        print("[NOVA] Emergency Stop triggered!")
        self.tts.stop()
        self.is_busy = False
        self.gui.update_status("CLAP_LISTEN")
        if self.gui.clap_enabled:
            self.clap_detector.set_enabled(True)
        self.gui.append_log("SYSTEM", "System reset to standby mode. Press ESC or Clap twice to reactivate.")

    def process_direct_query(self, query: str):
        """Process a text command directly from UI search button or voice input."""
        if self.is_busy:
            return
        self.is_busy = True
        self.clap_detector.set_enabled(False)

        try:
            self.gui.update_status("PROCESSING")
            response_text, _ = self.brain.process_command(query)
            if response_text:
                self.gui.append_log("NOVA", response_text)
                self.gui.update_status("SPEAKING")
                self.tts.speak(response_text)
        except Exception as e:
            self.gui.append_log("SYSTEM", f"Error processing query: {e}")
        finally:
            self.is_busy = False
            self.gui.update_status("CLAP_LISTEN")
            if self.gui.clap_enabled:
                self.clap_detector.set_enabled(True)

    def on_reload_keys(self):
        """Reload API model when user saves keys in UI Settings tab."""
        active = self.brain.reload_api_key()
        msg = "Google Gemini AI Brain connected successfully!" if active else "Switched to local knowledge engine."
        self.gui.append_log("SYSTEM", f"Key update complete: {msg}")

    def on_toggle_clap(self, enabled: bool):
        self.clap_detector.set_enabled(enabled)
        state_str = "ENABLED" if enabled else "DISABLED"
        self.gui.append_log("SYSTEM", f"Clap Detection {state_str}.")

    def on_double_clap_detected(self):
        """Triggered automatically when 2 claps are detected in short succession."""
        if self.is_busy:
            return
        self.gui.append_log("SYSTEM", "⚡ DUAL CLAP DETECTED! WAKING UP...")
        self.trigger_wake_up_sequence()

    def trigger_wake_up_sequence(self):
        """Start the continuous voice assistant loop in a separate worker thread."""
        if self.is_busy:
            return

        thread = threading.Thread(target=self._continuous_conversation_loop, daemon=True)
        thread.start()

    def _continuous_conversation_loop(self):
        """
        Continuous conversation mode:
        1. Speak greeting.
        2. Keep listening for user commands iteratively.
        3. If speech is received, process, respond, and continue listening for next command.
        4. If silent twice or explicit sleep command is given, return to clap standby.
        """
        self.is_busy = True
        self.clap_detector.set_enabled(False) # Disable clap detector during voice session

        try:
            # Silent listening initialization (UI indicator updates without verbal noise)
            self.gui.update_status("CMD_LISTEN")

            consecutive_silence = 0

            while True:
                # Listen for command dynamically (silently)
                self.gui.update_status("CMD_LISTEN")
                user_speech = self.stt.listen_for_command(max_duration_sec=7)

                if not user_speech:
                    consecutive_silence += 1
                    if consecutive_silence >= 2:
                        # Return to standby silently
                        self.gui.update_status("CLAP_LISTEN")
                        break
                    else:
                        # Update status silently to listening for next retry
                        self.gui.update_status("CMD_LISTEN")
                        continue

                # Reset silence counter on valid speech
                consecutive_silence = 0
                self.gui.append_log("USER", user_speech)

                # Process command with AI Brain
                self.gui.update_status("PROCESSING")
                response_text, go_to_sleep = self.brain.process_command(user_speech)

                if response_text:
                    self.gui.append_log("NOVA", response_text)
                    self.gui.update_status("SPEAKING")
                    self.tts.speak(response_text)

                if go_to_sleep:
                    break

        except Exception as e:
            err_msg = f"Voice loop exception: {e}"
            print(err_msg)
            self.gui.append_log("SYSTEM", err_msg)
        finally:
            # Return to Clap Standby
            self.is_busy = False
            self.gui.update_status("CLAP_LISTEN")
            if self.gui.clap_enabled:
                self.clap_detector.set_enabled(True)


    def run(self):
        """Run the CustomTkinter GUI main loop."""
        try:
            self.gui.mainloop()
        finally:
            self.clap_detector.stop()

if __name__ == "__main__":
    app = NovaAssistant()
    app.run()
