# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['nova.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\ACER\\AppData\\Roaming\\Python\\Python314\\site-packages\\customtkinter', 'customtkinter'), ('assets', 'assets')],
    hiddenimports=['customtkinter', 'sounddevice', 'speech_recognition', 'pyttsx3', 'pyttsx3.drivers', 'pyttsx3.drivers.sapi5', 'edge_tts', 'win32com', 'pythoncom', 'aiohttp', 'google.generativeai', 'psutil'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='NOVA-AI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='NOVA-AI',
)
