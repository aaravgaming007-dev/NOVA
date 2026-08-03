import os
import sys
import shutil
import subprocess
import customtkinter

def build_executable():
    print("==================================================")
    print("   BUILDING STANDALONE NOVA WINDOWS .EXE          ")
    print("==================================================")

    # Find customtkinter assets directory to embed
    ctk_path = os.path.dirname(customtkinter.__file__)
    print(f"[Build] CustomTkinter path: {ctk_path}")

    # Build PyInstaller command
    # --windowed / --noconsole mode so no black command prompt pops up
    cmd = [
        sys.executable,
        "-m", "PyInstaller",
        "--noconsole",
        "--name=NOVA-AI",
        f"--add-data={ctk_path};customtkinter",
        "--add-data=assets;assets",
        "--hidden-import=customtkinter",
        "--hidden-import=sounddevice",
        "--hidden-import=speech_recognition",
        "--hidden-import=pyttsx3",
        "--hidden-import=pyttsx3.drivers",
        "--hidden-import=pyttsx3.drivers.sapi5",
        "--hidden-import=edge_tts",
        "--hidden-import=win32com",
        "--hidden-import=pythoncom",
        "--hidden-import=aiohttp",
        "--hidden-import=google.generativeai",
        "--hidden-import=psutil",
        "--clean",
        "-y",
        "nova.py"
    ]

    print(f"[Build] Executing command: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=os.path.abspath("."))

    if result.returncode == 0:
        print("\n==================================================")
        print(" SUCCESS! NOVA executable created in 'dist/NOVA-AI'")
        print("==================================================")

        # Copy .env.example into dist folder as reference
        dist_dir = os.path.join("dist", "NOVA-AI")
        if os.path.exists(dist_dir):
            shutil.copy(".env.example", os.path.join(dist_dir, ".env.example"))
            if os.path.exists(".env"):
                shutil.copy(".env", os.path.join(dist_dir, ".env"))
            print(f"[Build] Copied environment files to {dist_dir}")
    else:
        print("\n[Build ERROR] PyInstaller build failed with return code:", result.returncode)

if __name__ == "__main__":
    build_executable()
