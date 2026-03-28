# -*- mode: python ; coding: utf-8 -*-

"""PyInstaller specification file for GlideCaps."""

import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

ROOT = Path(globals().get("SPECPATH", ".")).resolve()
APP_VERSION = "1.0.2.0"
PRODUCT_NAME = "GlideCaps"
COMPANY_NAME = "Natfla Ltd"
STORE_IDENTITY_NAME = os.environ.get("GLIDECAPS_STORE_IDENTITY_NAME", "NatflaLtd.GlideCaps")
STORE_PUBLISHER = os.environ.get("GLIDECAPS_STORE_PUBLISHER", "CN=5A609937-1921-4929-89C2-766139363CA0")
STORE_PUBLISHER_DISPLAY_NAME = os.environ.get("GLIDECAPS_STORE_PUBLISHER_DISPLAY_NAME", "Natfla Ltd")
ICON_FILE = ROOT / "glidecaps.ico"
VERSION_FILE = ROOT / "file_version_info.txt"
BRANDING_FILES = [
    "glidecaps.ico",
    "glidecaps-logo.png",
    "StoreLogo.png",
    "Square44x44Logo.png",
    "Square71x71Logo.png",
    "Square150x150Logo.png",
    "Square310x310Logo.png",
    "Wide310x150Logo.png",
    "LargeTile.png",
    "SplashScreen.png",
]

ctk_datas = collect_data_files("customtkinter")
tkdnd_datas = collect_data_files("tkinterdnd2")
branding_assets = [(str(ROOT / name), ".") for name in BRANDING_FILES if (ROOT / name).exists()]

ffmpeg_binaries = []
ffmpeg_path = ROOT / "ffmpeg" / "bin"
if ffmpeg_path.exists():
    ffmpeg_binaries = [
        (str(ffmpeg_path / "ffmpeg.exe"), "ffmpeg/bin"),
        (str(ffmpeg_path / "ffprobe.exe"), "ffmpeg/bin"),
    ]
    ffmpeg_license = ROOT / "ffmpeg" / "LICENSE.txt"
    if ffmpeg_license.exists():
        ffmpeg_binaries.append((str(ffmpeg_license), "ffmpeg"))

version_info = {
    "filevers": (1, 0, 2, 0),
    "prodvers": (1, 0, 2, 0),
    "lang": 0x0409,
    "charset": 1,
    "comments": "GlideCaps - Caption videos locally with manual or cloud-assisted transcription",
    "CompanyName": COMPANY_NAME,
    "FileDescription": "GlideCaps - Add styled captions to videos and shorts",
    "InternalName": PRODUCT_NAME,
    "LegalCopyright": "Copyright © 2026 Natfla Ltd",
    "OriginalFilename": f"{PRODUCT_NAME}.exe",
    "ProductName": PRODUCT_NAME,
    "ProductVersion": APP_VERSION,
}

version_file_content = """
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={filevers},
    prodvers={prodvers},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        u'040904b0',
        [StringStruct(u'CompanyName', u'{CompanyName}'),
         StringStruct(u'FileDescription', u'{FileDescription}'),
         StringStruct(u'FileVersion', u'{filevers_str}'),
         StringStruct(u'InternalName', u'{InternalName}'),
         StringStruct(u'LegalCopyright', u'{LegalCopyright}'),
         StringStruct(u'OriginalFilename', u'{OriginalFilename}'),
         StringStruct(u'ProductName', u'{ProductName}'),
         StringStruct(u'ProductVersion', u'{prodvers_str}')])
    ]),
    VarFileInfo([
      VarStruct(u'Translation', [0x0409, 1200])
    ])
  ]
)
""".format(
    filevers_str=".".join(map(str, version_info["filevers"])),
    prodvers_str=".".join(map(str, version_info["prodvers"])),
    **version_info,
)
VERSION_FILE.write_text(version_file_content, encoding="utf-8")

a = Analysis(
    ["glidecaps.py"],
    pathex=[str(ROOT)],
    binaries=ffmpeg_binaries,
    datas=ctk_datas + tkdnd_datas + branding_assets,
    hiddenimports=["customtkinter", "tkinterdnd2", "cv2"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name=PRODUCT_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON_FILE),
    version_file=str(VERSION_FILE),
)
