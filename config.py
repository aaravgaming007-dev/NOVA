import os
import sys
from dotenv import load_dotenv

def get_resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and for PyInstaller bundle."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# Load environment variables
env_path = get_resource_path(".env")
if os.path.exists(env_path):
    load_dotenv(env_path)
else:
    load_dotenv()

# API Keys & Configuration
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "").strip()
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM").strip() # Rachel or default voice
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

def save_env_api_keys(gemini_key: str, elevenlabs_key: str = ""):
    """Save updated API keys to .env file and update global variables."""
    global GEMINI_API_KEY, ELEVENLABS_API_KEY
    GEMINI_API_KEY = gemini_key.strip()
    ELEVENLABS_API_KEY = elevenlabs_key.strip()

    target_env = os.path.abspath(".env")
    lines = []
    lines.append(f"GEMINI_API_KEY={GEMINI_API_KEY}\n")
    lines.append(f"ELEVENLABS_API_KEY={ELEVENLABS_API_KEY}\n")
    lines.append(f"ELEVENLABS_VOICE_ID={ELEVENLABS_VOICE_ID}\n")

    try:
        with open(target_env, "w", encoding="utf-8") as f:
            f.writelines(lines)
        print(f"[Config] Updated API keys saved to {target_env}")
        return True
    except Exception as e:
        print(f"[Config] Error saving API keys: {e}")
        return False

# Audio Settings
SAMPLE_RATE = 44100
CHUNK_SIZE = 1024
CLAP_THRESHOLD = 0.22      # Minimum relative amplitude spike for clap
CLAP_MIN_INTERVAL = 0.12    # Minimum seconds between 2 claps
CLAP_MAX_INTERVAL = 1.0     # Maximum seconds between 2 claps to form double-clap

# Application Info
APP_TITLE = "NOVA OS // STARK MARK LXXXV NEURAL CORE"
APP_VERSION = "Ver 3.0.0"
SYSTEM_USER = "Boss"

