# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Time
Builds a standalone executable for Windows
"""

block_cipher = None

a = Analysis(
    ['cli_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        # Include README and LICENSE
        ('README.md', '.'),
        ('LICENSE', '.'),
    ],
    hiddenimports=[
        'win32timezone',
        'win32api',
        'win32con',
        'win32gui',
        'win32process',
        'pywintypes',
        'psutil',
        'keyboard',
        'pygetwindow',
        'rich',
        'click',
        'backend.tracker',
        'cli.dashboard',
        'cli.commands',
        'cli.views',
        'cli.formatters',
        'cli.banner',
        'cli.command_suggestions',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PyQt5',
        'PyQt6',
        'PySide2',
        'PySide6',
        'tkinter',
        'matplotlib',
        'numpy',
        'scipy',
        'pandas',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='time',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
