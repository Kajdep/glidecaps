import ctypes
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional
from urllib import error as urlerror
from urllib.parse import quote
from urllib import request as urlrequest
import webbrowser

import cv2
import customtkinter as ctk
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
from ctypes import wintypes


APP_NAME = "GlideCaps"
APP_MARKETING_VERSION = "1.0.2"
WINDOW_SIZE = "1380x1120"
MIN_WINDOW_SIZE = (1120, 860)
SOURCE_PREVIEW_SIZE = (900, 420)
OUTPUT_PREVIEW_SIZE = (900, 520)
WORKSPACE_PREVIEW_SIZE = (1040, 560)

VIDEO_TYPES = "*.mp4;*.mov;*.mkv;*.avi;*.webm"
EXPORT_ASPECTS = ["Original", "9:16 Vertical", "1:1 Square", "16:9 Landscape"]
FRAME_MODES = ["Blur Fill", "Crop Center", "Matte Fit"]
PLACEMENTS = ["Bottom Safe", "Center", "Top Safe", "Free"]
PRESET_NAMES = ["Clean", "Bold Social", "Creator Mono", "Lower Third", "Highlight Word"]
FONT_OPTIONS = [
    "Arial",
    "Space Grotesk",
    "JetBrains Mono",
    "Bahnschrift",
    "Segoe UI",
    "Trebuchet MS",
    "Verdana",
    "Georgia",
]
COLOR_OPTIONS = {
    "Warm White": "#F8F3EA",
    "Pure White": "#FFFFFF",
    "Sun Gold": "#FFC96D",
    "Soft Gold": "#F6E0BF",
    "Neon Orange": "#FF9A3C",
    "Hot Pink": "#FF68B5",
    "Mint": "#8BF7CE",
    "Sky Blue": "#7AC8FF",
    "Black": "#050505",
}
OUTLINE_COLOR_OPTIONS = {
    "Ink Black": "#050505",
    "Warm Black": "#0E0A07",
    "Soft Brown": "#2D2118",
    "Pure White": "#FFFFFF",
    "Sun Gold": "#FFC96D",
}

ASSEMBLYAI_REFERRAL_URL = "https://assemblyai.cello.so/WzLOpGw6Lnp"
ASSEMBLYAI_DOCS_URL = "https://www.assemblyai.com/docs/api-reference"
ASSEMBLYAI_KEY_HELP_URL = "https://www.assemblyai.com/docs/faq/how-to-get-your-api-key"
ASSEMBLYAI_DASHBOARD_KEYS_URL = "https://www.assemblyai.com/dashboard/api-keys"
ASSEMBLYAI_BASE_URL = "https://api.assemblyai.com"
SUPPORT_EMAIL = "support@glidevideo.com"

COLORS = {
    "bg_primary": "#050505",
    "bg_secondary": "#111111",
    "bg_tertiary": "#191919",
    "surface": "#151515",
    "surface_alt": "#202020",
    "primary": "#D86B21",
    "primary_hover": "#F28135",
    "primary_soft": "#FFB36B",
    "text_primary": "#F5EFE6",
    "text_secondary": "#B59C84",
    "text_muted": "#7C6E61",
    "border": "#2D2118",
    "track": "#24170F",
    "success": "#38C172",
    "error": "#FF6B6B",
}

STYLE_PRESETS = {
    "Clean": {
        "font_name": "Arial",
        "font_size": 56,
        "text_color": "#F8F3EA",
        "stroke_color": "#060606",
        "outline": 2.8,
        "shadow": 0.8,
        "background": False,
        "background_color": "#000000",
        "bold": True,
        "italic": False,
        "underline": False,
        "width": 0.82,
        "height": 0.18,
        "placement": "Bottom Safe",
        "x": 0.5,
        "y": 0.88,
    },
    "Bold Social": {
        "font_name": "Arial",
        "font_size": 66,
        "text_color": "#FFF6E8",
        "stroke_color": "#060606",
        "outline": 3.6,
        "shadow": 0.0,
        "background": True,
        "background_color": "#000000",
        "bold": True,
        "italic": False,
        "underline": False,
        "width": 0.84,
        "height": 0.22,
        "placement": "Bottom Safe",
        "x": 0.5,
        "y": 0.86,
    },
    "Creator Mono": {
        "font_name": "JetBrains Mono",
        "font_size": 52,
        "text_color": "#F6E0BF",
        "stroke_color": "#050505",
        "outline": 2.2,
        "shadow": 1.1,
        "background": False,
        "background_color": "#000000",
        "bold": True,
        "italic": False,
        "underline": False,
        "width": 0.8,
        "height": 0.18,
        "placement": "Bottom Safe",
        "x": 0.5,
        "y": 0.88,
    },
    "Lower Third": {
        "font_name": "Arial",
        "font_size": 48,
        "text_color": "#FFF7EE",
        "stroke_color": "#040404",
        "outline": 1.8,
        "shadow": 0.6,
        "background": True,
        "background_color": "#000000",
        "bold": True,
        "italic": False,
        "underline": False,
        "width": 0.78,
        "height": 0.16,
        "placement": "Bottom Safe",
        "x": 0.5,
        "y": 0.82,
    },
    "Highlight Word": {
        "font_name": "Arial",
        "font_size": 64,
        "text_color": "#FFC96D",
        "stroke_color": "#050505",
        "outline": 3.4,
        "shadow": 0.8,
        "background": False,
        "background_color": "#000000",
        "bold": True,
        "italic": False,
        "underline": False,
        "width": 0.74,
        "height": 0.18,
        "placement": "Bottom Safe",
        "x": 0.5,
        "y": 0.86,
    },
}


@dataclass
class VideoInfo:
    duration: float
    width: int
    height: int
    has_audio: bool
    frame_rate: Optional[float]


@dataclass
class CaptionSegment:
    start: float
    end: float
    text: str


@dataclass
class WorkspacePreviewState:
    canvas_box: tuple[int, int, int, int]
    caption_box: Optional[tuple[int, int, int, int]]
    handle_boxes: dict[str, tuple[int, int, int, int]]


class ExportCancelledError(RuntimeError):
    pass


DPAPI_STORE_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "GlideCaps"
DPAPI_STORE_PATH = DPAPI_STORE_DIR / "assemblyai_api_key.bin"
SETTINGS_PATH = DPAPI_STORE_DIR / "settings.json"


def ui_font(size: int, weight: str = "normal"):
    return ("Space Grotesk", size, weight)


def mono_font(size: int, weight: str = "normal"):
    return ("JetBrains Mono", size, weight)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def format_seconds(seconds: float) -> str:
    total = max(0.0, float(seconds))
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:05.2f}"
    return f"{minutes:02d}:{secs:05.2f}"


def parse_timecode(value: str) -> float:
    text = value.strip().replace(",", ".")
    if not text:
        raise ValueError("Time cannot be empty.")
    parts = text.split(":")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    raise ValueError(f"Could not parse time value '{value}'.")


def shorten_middle(text: str, max_length: int = 72) -> str:
    if len(text) <= max_length:
        return text
    lead = max(14, (max_length - 3) // 2)
    tail = max(14, max_length - 3 - lead)
    return f"{text[:lead]}...{text[-tail:]}"


def fit_dimensions(width: float, height: float, max_width: float, max_height: float) -> tuple[int, int]:
    if width <= 0 or height <= 0:
        return (1, 1)
    scale = min(max_width / width, max_height / height)
    return (
        max(1, int(round(width * scale))),
        max(1, int(round(height * scale))),
    )


def subprocess_window_kwargs() -> dict:
    if os.name != "nt":
        return {}
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return {
        "startupinfo": startupinfo,
        "creationflags": subprocess.CREATE_NO_WINDOW,
    }


FONT_FILE_CANDIDATES = {
    "Arial": {
        "regular": ["C:/Windows/Fonts/arial.ttf"],
        "bold": ["C:/Windows/Fonts/arialbd.ttf"],
        "italic": ["C:/Windows/Fonts/ariali.ttf"],
        "bold_italic": ["C:/Windows/Fonts/arialbi.ttf"],
    },
    "Space Grotesk": {
        "regular": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/SpaceGrotesk-VariableFont_wght.ttf"],
        "bold": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/SpaceGrotesk-VariableFont_wght.ttf"],
        "italic": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/SpaceGrotesk-VariableFont_wght.ttf"],
        "bold_italic": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/SpaceGrotesk-VariableFont_wght.ttf"],
    },
    "JetBrains Mono": {
        "regular": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Regular.ttf"],
        "bold": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Bold.ttf", "C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Regular.ttf"],
        "italic": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Italic.ttf", "C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Regular.ttf"],
        "bold_italic": ["C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-BoldItalic.ttf", "C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Regular.ttf"],
    },
    "Bahnschrift": {
        "regular": ["C:/Windows/Fonts/bahnschrift.ttf"],
        "bold": ["C:/Windows/Fonts/bahnschrift.ttf"],
        "italic": ["C:/Windows/Fonts/bahnschrift.ttf"],
        "bold_italic": ["C:/Windows/Fonts/bahnschrift.ttf"],
    },
    "Segoe UI": {
        "regular": ["C:/Windows/Fonts/segoeui.ttf"],
        "bold": ["C:/Windows/Fonts/segoeuib.ttf"],
        "italic": ["C:/Windows/Fonts/segoeuii.ttf"],
        "bold_italic": ["C:/Windows/Fonts/segoeuiz.ttf"],
    },
    "Trebuchet MS": {
        "regular": ["C:/Windows/Fonts/trebuc.ttf"],
        "bold": ["C:/Windows/Fonts/trebucbd.ttf"],
        "italic": ["C:/Windows/Fonts/trebucit.ttf"],
        "bold_italic": ["C:/Windows/Fonts/trebucbi.ttf"],
    },
    "Verdana": {
        "regular": ["C:/Windows/Fonts/verdana.ttf"],
        "bold": ["C:/Windows/Fonts/verdanab.ttf"],
        "italic": ["C:/Windows/Fonts/verdanai.ttf"],
        "bold_italic": ["C:/Windows/Fonts/verdanaz.ttf"],
    },
    "Georgia": {
        "regular": ["C:/Windows/Fonts/georgia.ttf"],
        "bold": ["C:/Windows/Fonts/georgiab.ttf"],
        "italic": ["C:/Windows/Fonts/georgiai.ttf"],
        "bold_italic": ["C:/Windows/Fonts/georgiaz.ttf"],
    },
}


def _font_variant_key(bold: bool, italic: bool) -> str:
    if bold and italic:
        return "bold_italic"
    if bold:
        return "bold"
    if italic:
        return "italic"
    return "regular"


def load_brand_font(
    size: int,
    font_name: str = "Space Grotesk",
    bold: bool = True,
    italic: bool = False,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    variant = _font_variant_key(bold, italic)
    candidates = FONT_FILE_CANDIDATES.get(font_name, {}).get(variant, [])
    fallbacks = [
        *candidates,
        "C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/SpaceGrotesk-VariableFont_wght.ttf",
        "C:/Users/kajal/AppData/Local/Microsoft/Windows/Fonts/JetBrainsMono-Regular.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/bahnschrift.ttf",
    ]
    for candidate in fallbacks:
        path = Path(candidate)
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def color_choice_name(hex_value: str, choices: dict[str, str]) -> str:
    normalized = hex_value.upper()
    for label, value in choices.items():
        if value.upper() == normalized:
            return label
    return next(iter(choices))


def color_choice_value(label: str, choices: dict[str, str]) -> str:
    return choices.get(label, next(iter(choices.values())))


def _binary_filenames(binary_name: str) -> list[str]:
    if os.name == "nt":
        return [f"{binary_name}.exe", binary_name]
    return [binary_name]


def _iter_ffmpeg_roots() -> list[Path]:
    roots: list[Path] = []

    if getattr(sys, "frozen", False):
        roots.append(Path(sys.executable).resolve().parent)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            roots.append(Path(meipass).resolve())

    script_dir = Path(__file__).resolve().parent
    roots.extend([script_dir, *script_dir.parents])

    for env_key in ("GLIDECAPS_FFMPEG_DIR", "FFMPEG_DIR", "FFMPEG_ROOT"):
        raw_value = os.environ.get(env_key)
        if raw_value:
            roots.append(Path(raw_value))

    unique_roots: list[Path] = []
    seen: set[Path] = set()
    for root in roots:
        try:
            normalized = root.resolve()
        except FileNotFoundError:
            continue
        if normalized.exists() and normalized not in seen:
            unique_roots.append(normalized)
            seen.add(normalized)
    return unique_roots


@lru_cache(maxsize=None)
def resolve_binary(binary_name: str) -> str:
    explicit_env = os.environ.get(f"{binary_name.upper()}_PATH")
    if explicit_env and Path(explicit_env).exists():
        return explicit_env

    for root in _iter_ffmpeg_roots():
        for relative in (Path("ffmpeg") / "bin", Path("ffmpeg"), Path("bin"), Path(".")):
            candidate_dir = (root / relative).resolve()
            if not candidate_dir.exists():
                continue
            for filename in _binary_filenames(binary_name):
                candidate = candidate_dir / filename
                if candidate.exists():
                    return str(candidate)

    located = shutil.which(binary_name)
    if located:
        return located

    raise RuntimeError(
        f"Could not find {binary_name}. Bundle it in an ffmpeg/bin folder or set {binary_name.upper()}_PATH."
    )


def parse_frame_rate(value: str | None) -> Optional[float]:
    if not value or value in {"0/0", "N/A"}:
        return None
    numerator, denominator = value.split("/")
    denominator_value = float(denominator)
    if denominator_value == 0:
        return None
    return float(numerator) / denominator_value


def probe_video(path: Path, ffprobe_path: str) -> VideoInfo:
    command = [
        ffprobe_path,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        **subprocess_window_kwargs(),
    )
    import json

    payload = json.loads(result.stdout or "{}")
    streams = payload.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video_stream:
        raise RuntimeError("The selected file does not contain a video stream.")

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(video_stream.get("duration") or payload.get("format", {}).get("duration") or 0.0)
    if duration <= 0:
        raise RuntimeError("Could not determine the video duration.")

    return VideoInfo(
        duration=duration,
        width=int(video_stream.get("width") or 0),
        height=int(video_stream.get("height") or 0),
        has_audio=audio_stream is not None,
        frame_rate=parse_frame_rate(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate")),
    )


def extract_frame(path: Path, timestamp: float) -> Image.Image:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise RuntimeError("Could not open the source video for preview.")
    capture.set(cv2.CAP_PROP_POS_MSEC, max(0.0, timestamp) * 1000.0)
    success, frame = capture.read()
    capture.release()
    if not success or frame is None:
        raise RuntimeError("Could not read a preview frame from the source video.")
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _blob_from_bytes(data: bytes) -> DATA_BLOB:
    buffer = ctypes.create_string_buffer(data)
    return DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))


def _bytes_from_blob(blob: DATA_BLOB) -> bytes:
    return ctypes.string_at(blob.pbData, blob.cbData)


def protect_text(plain_text: str) -> bytes:
    if os.name != "nt":
        return plain_text.encode("utf-8")
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    in_blob = _blob_from_bytes(plain_text.encode("utf-8"))
    out_blob = DATA_BLOB()
    if not crypt32.CryptProtectData(ctypes.byref(in_blob), "GlideCaps", None, None, None, 0, ctypes.byref(out_blob)):
        raise ctypes.WinError()
    try:
        return _bytes_from_blob(out_blob)
    finally:
        if out_blob.pbData:
            kernel32.LocalFree(out_blob.pbData)


def unprotect_text(cipher_bytes: bytes) -> str:
    if os.name != "nt":
        return cipher_bytes.decode("utf-8")
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    in_blob = _blob_from_bytes(cipher_bytes)
    out_blob = DATA_BLOB()
    if not crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
        raise ctypes.WinError()
    try:
        return _bytes_from_blob(out_blob).decode("utf-8")
    finally:
        if out_blob.pbData:
            kernel32.LocalFree(out_blob.pbData)


def load_saved_assemblyai_key() -> str:
    if not DPAPI_STORE_PATH.exists():
        return ""
    try:
        return unprotect_text(DPAPI_STORE_PATH.read_bytes())
    except Exception:
        return ""


def save_assemblyai_key(api_key: str) -> None:
    DPAPI_STORE_DIR.mkdir(parents=True, exist_ok=True)
    DPAPI_STORE_PATH.write_bytes(protect_text(api_key.strip()))


def clear_saved_assemblyai_key() -> None:
    if DPAPI_STORE_PATH.exists():
        DPAPI_STORE_PATH.unlink()


def load_app_settings() -> dict:
    if not SETTINGS_PATH.exists():
        return {}
    try:
        return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_app_settings(settings: dict) -> None:
    DPAPI_STORE_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def _assemblyai_request(
    method: str,
    path: str,
    api_key: str,
    payload: Optional[dict] = None,
    raw_data: Optional[bytes] = None,
    content_type: str = "application/json",
) -> dict:
    url = f"{ASSEMBLYAI_BASE_URL}{path}"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    else:
        data = raw_data

    request = urlrequest.Request(url, data=data, method=method)
    request.add_header("authorization", api_key)
    if data is not None:
        request.add_header("content-type", content_type)

    try:
        with urlrequest.urlopen(request, timeout=180) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urlerror.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"AssemblyAI HTTP {exc.code}: {body}") from exc
    except urlerror.URLError as exc:
        raise RuntimeError(f"Could not reach AssemblyAI: {exc}") from exc


def extract_audio_for_transcription(video_path: Path, output_audio_path: Path, ffmpeg_path: str) -> None:
    command = [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "96k",
        str(output_audio_path),
    ]
    subprocess.run(command, capture_output=True, text=True, check=True, **subprocess_window_kwargs())


def upload_audio_to_assemblyai(audio_path: Path, api_key: str) -> str:
    payload = _assemblyai_request(
        "POST",
        "/v2/upload",
        api_key=api_key,
        raw_data=audio_path.read_bytes(),
        content_type="application/octet-stream",
    )
    upload_url = payload.get("upload_url")
    if not upload_url:
        raise RuntimeError("AssemblyAI did not return an upload URL.")
    return str(upload_url)


def create_transcript_job(upload_url: str, api_key: str) -> str:
    payload = _assemblyai_request(
        "POST",
        "/v2/transcript",
        api_key=api_key,
        payload={
            "audio_url": upload_url,
            "speech_models": ["universal-3-pro", "universal-2"],
            "language_detection": True,
            "punctuate": True,
            "format_text": True,
        },
    )
    transcript_id = payload.get("id")
    if not transcript_id:
        raise RuntimeError("AssemblyAI did not return a transcript ID.")
    return str(transcript_id)


def poll_transcript_job(transcript_id: str, api_key: str, progress_callback) -> dict:
    status_path = f"/v2/transcript/{transcript_id}"
    started = time.time()
    while True:
        payload = _assemblyai_request("GET", status_path, api_key=api_key)
        status = payload.get("status", "")
        progress_callback(status, time.time() - started)
        if status == "completed":
            return payload
        if status == "error":
            raise RuntimeError(payload.get("error") or "AssemblyAI reported an unknown transcription error.")
        time.sleep(3)


def build_captions_from_words(words: list[dict]) -> list[CaptionSegment]:
    segments: list[CaptionSegment] = []
    current_words: list[str] = []
    current_start: Optional[float] = None
    current_end: Optional[float] = None

    for word in words:
        text = str(word.get("text") or "").strip()
        start = float(word.get("start", 0)) / 1000.0
        end = float(word.get("end", 0)) / 1000.0
        if not text:
            continue

        if current_start is None:
            current_start = start

        should_break = False
        if current_end is not None:
            gap = start - current_end
            duration = end - current_start
            joined = " ".join(current_words + [text])
            if gap > 0.7 or len(joined) > 42 or duration > 3.8:
                should_break = True
            if current_words and current_words[-1].endswith((".", "?", "!")) and len(" ".join(current_words)) > 18:
                should_break = True

        if should_break and current_words and current_start is not None and current_end is not None:
            segments.append(CaptionSegment(start=current_start, end=current_end, text=" ".join(current_words)))
            current_words = []
            current_start = start

        current_words.append(text)
        current_end = end

    if current_words and current_start is not None and current_end is not None:
        segments.append(CaptionSegment(start=current_start, end=current_end, text=" ".join(current_words)))

    return segments


def parse_caption_file(path: Path) -> list[CaptionSegment]:
    raw = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n").strip()
    if path.suffix.lower() == ".vtt":
        raw = re.sub(r"^WEBVTT.*?\n+", "", raw)
    blocks = re.split(r"\n\s*\n", raw)
    segments: list[CaptionSegment] = []

    for block in blocks:
        lines = [line.strip("\ufeff") for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        if re.fullmatch(r"\d+", lines[0]):
            lines = lines[1:]
        if not lines or "-->" not in lines[0]:
            continue
        start_text, end_text = [part.strip() for part in lines[0].split("-->", 1)]
        end_text = end_text.split(" ")[0]
        start = parse_timecode(start_text.replace(",", "."))
        end = parse_timecode(end_text.replace(",", "."))
        text = "\n".join(lines[1:]).strip()
        if end > start and text:
            segments.append(CaptionSegment(start=start, end=end, text=text))

    if not segments:
        raise RuntimeError("No captions could be read from that file.")
    return segments


def ass_escape_text(text: str) -> str:
    return (
        text.replace("\\", r"\\")
        .replace("{", "(")
        .replace("}", ")")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", r"\N")
    )


def ass_color(hex_color: str, alpha: int = 0) -> str:
    red, green, blue = ImageColor.getrgb(hex_color)
    return f"&H{alpha:02X}{blue:02X}{green:02X}{red:02X}"


def ass_timestamp(seconds: float) -> str:
    total = max(0.0, seconds)
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60
    return f"{hours}:{minutes:02d}:{secs:05.2f}"


def get_aspect_dimensions(aspect_label: str, source_width: int, source_height: int) -> tuple[int, int]:
    if aspect_label == "9:16 Vertical":
        return (1080, 1920)
    if aspect_label == "1:1 Square":
        return (1080, 1080)
    if aspect_label == "16:9 Landscape":
        return (1920, 1080)
    return (source_width, source_height)


def normalized_offset_expression(container: str, content: str, anchor: float) -> str:
    free_space = f"({container}-{content})"
    if anchor <= 0.0001:
        return "0"
    if anchor >= 0.9999:
        return free_space
    return f"{free_space}*{anchor:.6f}"


def build_canvas_filter(
    aspect_label: str,
    frame_mode: str,
    source_width: int,
    source_height: int,
) -> tuple[str, int, int]:
    target_w, target_h = get_aspect_dimensions(aspect_label, source_width, source_height)
    if aspect_label == "Original":
        return ("[0:v]setsar=1,format=yuv420p[canvas]", target_w, target_h)

    target_aspect = target_w / target_h
    crop_x = normalized_offset_expression("iw", str(target_w), 0.5)
    crop_y = normalized_offset_expression("ih", str(target_h), 0.5)
    overlay_x = normalized_offset_expression(str(target_w), "w", 0.5)
    overlay_y = normalized_offset_expression(str(target_h), "h", 0.5)

    if frame_mode == "Crop Center":
        return (
            (
                f"[0:v]scale=w='if(gt(a,{target_aspect:.8f}),-2,{target_w})':"
                f"h='if(gt(a,{target_aspect:.8f}),{target_h},-2)',"
                f"crop={target_w}:{target_h}:{crop_x}:{crop_y},setsar=1,format=yuv420p[canvas]"
            ),
            target_w,
            target_h,
        )

    if frame_mode == "Matte Fit":
        return (
            (
                f"color=c=black:s={target_w}x{target_h}[bg];"
                f"[0:v]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease[fit];"
                f"[bg][fit]overlay={overlay_x}:{overlay_y},setsar=1,format=yuv420p[canvas]"
            ),
            target_w,
            target_h,
        )

    return (
        (
            f"[0:v]split=2[bg][fg];"
            f"[bg]scale={target_w}:{target_h}:force_original_aspect_ratio=increase,"
            f"crop={target_w}:{target_h},gblur=sigma=28[blurred];"
            f"[fg]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease[fit];"
            f"[blurred][fit]overlay={overlay_x}:{overlay_y},setsar=1,format=yuv420p[canvas]"
        ),
        target_w,
        target_h,
    )


def ffmpeg_filter_path(path: Path) -> str:
    text = str(path.resolve()).replace("\\", "/")
    text = text.replace(":", r"\:")
    text = text.replace("'", r"\'")
    text = text.replace("[", r"\[")
    text = text.replace("]", r"\]")
    text = text.replace(",", r"\,")
    return text


def validate_ass_file(ass_path: Path) -> None:
    if not ass_path.exists():
        raise RuntimeError("Generated subtitle file is missing before export.")
    raw = ass_path.read_text(encoding="utf-8", errors="replace").strip()
    required_sections = ["[Script Info]", "[V4+ Styles]", "[Events]", "Dialogue:"]
    missing = [section for section in required_sections if section not in raw]
    if missing:
        raise RuntimeError(f"Generated subtitle file was invalid before export. Missing: {', '.join(missing)}")


def generate_ass_file(
    segments: list[CaptionSegment],
    ass_path: Path,
    font_name: str,
    source_width: int,
    source_height: int,
    aspect_label: str,
    font_size: int,
    placement: str,
    x_norm: float,
    y_norm: float,
    caption_width: float,
    caption_height: float,
    text_color: str,
    stroke_color: str,
    outline: float,
    background: bool,
    background_color: str,
    bold: bool,
    italic: bool,
    underline: bool,
) -> None:
    target_w, target_h = get_aspect_dimensions(aspect_label, source_width, source_height)
    alignment_map = {"Bottom Safe": 2, "Center": 5, "Top Safe": 8, "Free": 5}
    alignment = alignment_map.get(placement, 2)
    margin_v = max(36, int(target_h * 0.06))
    if placement == "Top Safe":
        margin_v = max(36, int(target_h * 0.07))
    if placement in {"Center", "Free"}:
        margin_v = 0

    border_style = 3 if background else 1
    x_pos = int(clamp(x_norm, 0.05, 0.95) * target_w)
    y_pos = int(clamp(y_norm, 0.05, 0.95) * target_h)
    max_text_width = int(target_w * clamp(caption_width, 0.22, 0.96))
    max_text_height = int(target_h * clamp(caption_height, 0.10, 0.60))

    header = "\n".join(
        [
            "[Script Info]",
            "ScriptType: v4.00+",
            f"PlayResX: {target_w}",
            f"PlayResY: {target_h}",
            "ScaledBorderAndShadow: yes",
            "WrapStyle: 2",
            "",
            "[V4+ Styles]",
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,"
            "Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,"
            "Alignment,MarginL,MarginR,MarginV,Encoding",
            (
                "Style: GlideCaps,"
                f"{font_name},{font_size},{ass_color(text_color)},{ass_color('#FFFFFF')},"
                f"{ass_color(stroke_color)},{ass_color(background_color, 100)},"
                f"{-1 if bold else 0},{-1 if italic else 0},{-1 if underline else 0},0,100,100,0,0,"
                f"{border_style},{outline:.1f},0.8,{alignment},64,64,{margin_v},1"
            ),
            "",
            "[Events]",
            "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
        ]
    )

    ass_lines = [header]
    for segment in segments:
        wrapped_lines, _, fitted_font_size, _ = layout_caption_text(
            segment.text.strip(),
            font_name,
            font_size,
            bold,
            italic,
            max_text_width,
            max_text_height,
        )
        clean_text = ass_escape_text("\n".join(wrapped_lines).strip())
        if not clean_text:
            continue
        overrides = [f"\\q2", f"\\fsp0", f"\\fs{fitted_font_size}"]
        if placement == "Free":
            overrides.extend([f"\\an5", f"\\pos({x_pos},{y_pos})"])
        overrides.append(f"\\org({x_pos},{y_pos})")
        overrides.append(f"\\clip(0,0,{target_w},{target_h})")
        overrides.append(f"\\c{ass_color(text_color)}")
        overrides.append(f"\\3c{ass_color(stroke_color)}")
        overrides.append(f"\\bord{outline:.1f}")
        overrides.append(f"\\xbord{outline:.1f}")
        overrides.append(f"\\ybord{outline:.1f}")
        overrides.append(f"\\fscx100")
        overrides.append(f"\\fscy100")
        overrides.append(f"\\blur0.6")
        overrides.append(f"\\fax0")
        overrides.append(f"\\fay0")
        if max_text_width > 0:
            overrides.append(f"\\xbord{outline:.1f}")
        override_text = "{" + "".join(overrides) + "}" if overrides else ""
        ass_lines.append(
            "Dialogue: 0,"
            f"{ass_timestamp(segment.start)},"
            f"{ass_timestamp(segment.end)},"
            f"GlideCaps,,0,0,0,,{override_text}{clean_text}"
        )

    ass_path.write_text("\n".join(ass_lines) + "\n", encoding="utf-8")
    validate_ass_file(ass_path)


def build_export_command(
    input_path: Path,
    output_path: Path,
    ass_path: Path,
    source_info: VideoInfo,
    aspect_label: str,
    frame_mode: str,
    ffmpeg_path: str,
) -> list[str]:
    canvas_filter, _, _ = build_canvas_filter(
        aspect_label,
        frame_mode,
        source_info.width,
        source_info.height,
    )
    subtitle_filter = f"subtitles=filename='{ffmpeg_filter_path(ass_path)}'"
    filter_complex = f"{canvas_filter};[canvas]{subtitle_filter},format=yuv420p[vout]"

    command = [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-i",
        str(input_path),
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
    ]
    if source_info.has_audio:
        command.extend(["-map", "0:a?"])
    command.extend(["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"])
    if source_info.has_audio:
        command.extend(["-c:a", "aac", "-b:a", "192k"])
    else:
        command.append("-an")
    command.extend(["-movflags", "+faststart", str(output_path)])
    return command


def export_captioned_video(
    command: list[str],
    duration: float,
    log_callback,
    progress_callback,
    cancel_event: threading.Event,
    process_callback=None,
) -> None:
    progress_command = command[:1] + ["-progress", "pipe:1", "-nostats", "-loglevel", "error"] + command[1:]
    process = subprocess.Popen(
        progress_command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        **subprocess_window_kwargs(),
    )
    if process_callback is not None:
        process_callback(process)
    output_lines: list[str] = []
    try:
        assert process.stdout is not None
        for raw_line in process.stdout:
            if cancel_event.is_set() and process.poll() is None:
                process.terminate()
            line = raw_line.strip()
            if not line:
                continue
            output_lines.append(line)
            if line.startswith("out_time_ms="):
                try:
                    out_time = int(line.split("=", 1)[1]) / 1_000_000.0
                    progress_callback(min(1.0, max(0.0, out_time / max(duration, 0.25))))
                except ValueError:
                    pass
            elif line.startswith("progress=") and line.endswith("end"):
                progress_callback(1.0)
            else:
                log_callback(f"[ffmpeg] {line}")
    finally:
        return_code = process.wait()
    if cancel_event.is_set():
        raise ExportCancelledError("Export cancelled.")
    if return_code != 0:
        excerpt = "\n".join(output_lines[-50:]) or f"FFmpeg failed with exit code {return_code}."
        raise RuntimeError(excerpt)


def wrap_text_for_preview(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def layout_caption_text(
    text: str,
    font_name: str,
    requested_font_size: int,
    bold: bool,
    italic: bool,
    max_width: int,
    max_height: int,
) -> tuple[list[str], ImageFont.ImageFont, int, int]:
    scratch = Image.new("RGBA", (max(1, max_width), max(1, max_height)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scratch)
    font_size = int(clamp(requested_font_size, 18, 112))

    while True:
        font = load_brand_font(font_size, font_name=font_name, bold=bold, italic=italic)
        lines = wrap_text_for_preview(text.strip(), font, max_width, draw)
        line_height = max(20, int(font_size * 1.22))
        total_height = line_height * len(lines)
        if total_height <= max_height or font_size <= 18:
            return lines, font, font_size, line_height
        font_size -= 1


def compose_canvas_preview(frame: Optional[Image.Image], aspect_label: str, frame_mode: str, target_size: tuple[int, int]) -> tuple[Image.Image, tuple[int, int, int, int]]:
    base = Image.new("RGBA", target_size, COLORS["bg_secondary"])
    draw = ImageDraw.Draw(base)
    content_left, content_top = 28, 70
    content_right, content_bottom = target_size[0] - 28, target_size[1] - 48
    content_w = content_right - content_left
    content_h = content_bottom - content_top
    draw.rounded_rectangle(
        (content_left, content_top, content_right, content_bottom),
        radius=28,
        fill=COLORS["bg_tertiary"],
        outline=COLORS["border"],
        width=2,
    )

    if frame is None:
        return base, (content_left, content_top, content_right, content_bottom)

    target_w, target_h = get_aspect_dimensions(aspect_label, frame.width, frame.height)
    canvas_w, canvas_h = fit_dimensions(target_w, target_h, content_w, content_h)
    canvas_left = content_left + (content_w - canvas_w) // 2
    canvas_top = content_top + (content_h - canvas_h) // 2
    canvas_box = (canvas_left, canvas_top, canvas_left + canvas_w, canvas_top + canvas_h)
    frame_rgba = frame.convert("RGBA")

    if aspect_label == "Original":
        base.alpha_composite(frame_rgba.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS), (canvas_left, canvas_top))
        return base, canvas_box

    if frame_mode == "Matte Fit":
        base.alpha_composite(Image.new("RGBA", (canvas_w, canvas_h), "#000000"), (canvas_left, canvas_top))
        fit_w, fit_h = fit_dimensions(frame.width, frame.height, canvas_w, canvas_h)
        fg = frame_rgba.resize((fit_w, fit_h), Image.Resampling.LANCZOS)
        base.alpha_composite(fg, (canvas_left + (canvas_w - fit_w) // 2, canvas_top + (canvas_h - fit_h) // 2))
        return base, canvas_box

    if frame_mode == "Crop Center":
        cover_scale = max(canvas_w / frame.width, canvas_h / frame.height)
        cover = frame_rgba.resize(
            (max(1, int(round(frame.width * cover_scale))), max(1, int(round(frame.height * cover_scale)))),
            Image.Resampling.LANCZOS,
        )
        crop_left = max(0, (cover.width - canvas_w) // 2)
        crop_top = max(0, (cover.height - canvas_h) // 2)
        cropped = cover.crop((crop_left, crop_top, crop_left + canvas_w, crop_top + canvas_h))
        base.alpha_composite(cropped, (canvas_left, canvas_top))
        return base, canvas_box

    blurred = frame_rgba.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(18))
    base.alpha_composite(blurred, (canvas_left, canvas_top))
    fit_w, fit_h = fit_dimensions(frame.width, frame.height, canvas_w, canvas_h)
    fg = frame_rgba.resize((fit_w, fit_h), Image.Resampling.LANCZOS)
    base.alpha_composite(fg, (canvas_left + (canvas_w - fit_w) // 2, canvas_top + (canvas_h - fit_h) // 2))
    return base, canvas_box


def draw_caption_overlay(
    image: Image.Image,
    canvas_box: tuple[int, int, int, int],
    text: str,
    font_name: str,
    font_size: int,
    placement: str,
    x_norm: float,
    y_norm: float,
    caption_width: float,
    caption_height: float,
    text_color: str,
    stroke_color: str,
    outline: float,
    background: bool,
    background_color: str,
    bold: bool,
    italic: bool,
    underline: bool,
) -> tuple[Image.Image, Optional[tuple[int, int, int, int]], dict[str, tuple[int, int, int, int]]]:
    if not text.strip():
        return image, None, {}

    overlay = image.copy()
    draw = ImageDraw.Draw(overlay)
    left, top, right, bottom = canvas_box
    canvas_w = right - left
    canvas_h = bottom - top

    width_ratio = clamp(caption_width, 0.22, 0.96)
    height_ratio = clamp(caption_height, 0.10, 0.60)
    box_width = int(canvas_w * width_ratio)
    box_height = int(canvas_h * height_ratio)

    if placement == "Bottom Safe":
        center_x = left + canvas_w * 0.5
        center_y = top + canvas_h * 0.88
    elif placement == "Top Safe":
        center_x = left + canvas_w * 0.5
        center_y = top + canvas_h * 0.16
    elif placement == "Center":
        center_x = left + canvas_w * 0.5
        center_y = top + canvas_h * 0.5
    else:
        center_x = left + canvas_w * clamp(x_norm, 0.06, 0.94)
        center_y = top + canvas_h * clamp(y_norm, 0.06, 0.94)

    box_left = int(center_x - box_width / 2)
    box_top = int(center_y - box_height / 2)
    box_left = max(left + 8, min(right - 8 - box_width, box_left))
    box_top = max(top + 8, min(bottom - 8 - box_height, box_top))
    box_right = box_left + box_width
    box_bottom = box_top + box_height

    inner_padding_x = 22
    inner_padding_y = 18
    max_text_width = max(80, box_width - inner_padding_x * 2)
    max_text_height = max(34, box_height - inner_padding_y * 2)
    lines, font, fitted_font_size, line_height = layout_caption_text(
        text,
        font_name,
        font_size,
        bold,
        italic,
        max_text_width,
        max_text_height,
    )
    text_block_height = line_height * len(lines)
    widest = max(draw.textlength(line, font=font) for line in lines) if lines else 0

    if background:
        bg = Image.new("RGBA", overlay.size, (0, 0, 0, 0))
        bg_draw = ImageDraw.Draw(bg)
        bg_fill = ImageColor.getrgb(background_color)
        bg_draw.rounded_rectangle((box_left, box_top, box_right, box_bottom), radius=24, fill=(*bg_fill, 188))
        overlay.alpha_composite(bg)
        draw = ImageDraw.Draw(overlay)

    outline_alpha = 182
    outline_fill = ImageColor.getrgb(COLORS["primary_soft"])
    draw.rectangle((box_left, box_top, box_right, box_bottom), outline=(*outline_fill, outline_alpha), width=2)

    text_y = box_top + inner_padding_y + max(0, (max_text_height - text_block_height) / 2)
    stroke_width = max(0, int(round(outline)))
    for line in lines:
        line_width = draw.textlength(line, font=font)
        text_x = box_left + inner_padding_x + max(0, (max_text_width - line_width) / 2)
        draw.text(
            (text_x, text_y),
            line,
            font=font,
            fill=text_color,
            stroke_width=stroke_width,
            stroke_fill=stroke_color,
        )
        if underline:
            underline_y = text_y + line_height - max(4, int(font_size * 0.08))
            draw.line((text_x, underline_y, text_x + line_width, underline_y), fill=text_color, width=max(2, int(font_size * 0.06)))
        text_y += line_height

    handle_size = 18
    edge_half = 18
    handle_boxes = {
        "nw": (box_left - handle_size // 2, box_top - handle_size // 2, box_left + handle_size // 2, box_top + handle_size // 2),
        "n": (int((box_left + box_right) / 2 - edge_half), box_top - handle_size // 2, int((box_left + box_right) / 2 + edge_half), box_top + handle_size // 2),
        "ne": (box_right - handle_size // 2, box_top - handle_size // 2, box_right + handle_size // 2, box_top + handle_size // 2),
        "e": (box_right - handle_size // 2, int((box_top + box_bottom) / 2 - edge_half), box_right + handle_size // 2, int((box_top + box_bottom) / 2 + edge_half)),
        "se": (box_right - handle_size // 2, box_bottom - handle_size // 2, box_right + handle_size // 2, box_bottom + handle_size // 2),
        "s": (int((box_left + box_right) / 2 - edge_half), box_bottom - handle_size // 2, int((box_left + box_right) / 2 + edge_half), box_bottom + handle_size // 2),
        "sw": (box_left - handle_size // 2, box_bottom - handle_size // 2, box_left + handle_size // 2, box_bottom + handle_size // 2),
        "w": (box_left - handle_size // 2, int((box_top + box_bottom) / 2 - edge_half), box_left + handle_size // 2, int((box_top + box_bottom) / 2 + edge_half)),
    }
    handle_fill = ImageColor.getrgb(COLORS["primary"])
    for name, handle_box in handle_boxes.items():
        radius = 3 if len(name) == 2 else 2
        draw.rectangle(handle_box, fill=(*handle_fill, 212), outline=COLORS["text_primary"], width=1)
    return overlay, (box_left, box_top, box_right, box_bottom), handle_boxes


def build_workspace_preview(
    frame: Optional[Image.Image],
    text: str,
    font_name: str,
    font_size: int,
    placement: str,
    x_norm: float,
    y_norm: float,
    caption_width: float,
    caption_height: float,
    text_color: str,
    stroke_color: str,
    outline: float,
    background: bool,
    background_color: str,
    bold: bool,
    italic: bool,
    underline: bool,
    aspect_label: str,
    frame_mode: str,
    footer: str,
) -> tuple[Image.Image, WorkspacePreviewState]:
    base, canvas_box = compose_canvas_preview(frame, aspect_label, frame_mode, WORKSPACE_PREVIEW_SIZE)
    base, caption_box, stretch_handle_box = draw_caption_overlay(
        base,
        canvas_box,
        text,
        font_name,
        font_size,
        placement,
        x_norm,
        y_norm,
        caption_width,
        caption_height,
        text_color,
        stroke_color,
        outline,
        background,
        background_color,
        bold,
        italic,
        underline,
    )
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((26, 20, 250, 60), radius=20, fill=(18, 18, 18, 232), outline=COLORS["border"], width=1)
    draw.text((44, 30), "Caption Workspace", font=load_brand_font(22, font_name="Space Grotesk", bold=True), fill=COLORS["primary_soft"])
    if footer:
        draw.rounded_rectangle((24, WORKSPACE_PREVIEW_SIZE[1] - 78, WORKSPACE_PREVIEW_SIZE[0] - 24, WORKSPACE_PREVIEW_SIZE[1] - 20), radius=22, fill=(0, 0, 0, 184))
        draw.text((42, WORKSPACE_PREVIEW_SIZE[1] - 62), footer, font=load_brand_font(20, font_name="Space Grotesk", bold=False), fill=COLORS["text_primary"])
    return base, WorkspacePreviewState(canvas_box=canvas_box, caption_box=caption_box, handle_boxes=stretch_handle_box)


def active_caption_text(captions: list[CaptionSegment], timestamp: float) -> str:
    for segment in captions:
        if segment.start <= timestamp <= segment.end:
            return segment.text
    return ""


class GlideCapsApp(TkinterDnD.Tk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(APP_NAME)
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_WINDOW_SIZE)
        self.configure(bg=COLORS["bg_primary"])

        self.video_path: Optional[Path] = None
        self.video_info: Optional[VideoInfo] = None
        self.current_frame: Optional[Image.Image] = None
        self.preview_time = 0.0
        self.captions: list[CaptionSegment] = []
        self.selected_caption_index: Optional[int] = None
        self.output_dir = Path.home() / "Videos" / "GlideCaps Exports"
        self.output_path: Optional[Path] = None
        self.source_preview_image: Optional[ctk.CTkImage] = None
        self.output_preview_image: Optional[ctk.CTkImage] = None
        self.workspace_state = WorkspacePreviewState((0, 0, 0, 0), None, {})
        self.workspace_drag_mode: Optional[str] = None
        self.workspace_drag_origin: Optional[dict] = None
        self.ui_queue: queue.SimpleQueue = queue.SimpleQueue()
        self.export_thread: Optional[threading.Thread] = None
        self.transcribe_thread: Optional[threading.Thread] = None
        self.export_process: Optional[subprocess.Popen] = None
        self.export_cancel_event = threading.Event()
        self.is_exporting = False
        self.is_transcribing = False
        self.auto_caption_available = self._check_auto_caption_support()
        self.settings = load_app_settings()
        self.has_seen_assemblyai_signup = bool(self.settings.get("assemblyai_signup_opened"))
        self.assembly_api_key_var = ctk.StringVar(value=load_saved_assemblyai_key())
        self.save_api_key_var = ctk.BooleanVar(value=bool(self.assembly_api_key_var.get()))

        self.aspect_var = ctk.StringVar(value="Original")
        self.frame_mode_var = ctk.StringVar(value="Blur Fill")
        self.style_preset_var = ctk.StringVar(value="Clean")
        self.placement_var = ctk.StringVar(value="Bottom Safe")
        self.font_name_var = ctk.StringVar(value=STYLE_PRESETS["Clean"]["font_name"])
        self.font_size_var = ctk.IntVar(value=STYLE_PRESETS["Clean"]["font_size"])
        self.text_color_var = ctk.StringVar(value=color_choice_name(STYLE_PRESETS["Clean"]["text_color"], COLOR_OPTIONS))
        self.stroke_color_var = ctk.StringVar(value=color_choice_name(STYLE_PRESETS["Clean"]["stroke_color"], OUTLINE_COLOR_OPTIONS))
        self.outline_var = ctk.DoubleVar(value=STYLE_PRESETS["Clean"]["outline"])
        self.background_var = ctk.BooleanVar(value=STYLE_PRESETS["Clean"]["background"])
        self.bold_var = ctk.BooleanVar(value=STYLE_PRESETS["Clean"]["bold"])
        self.italic_var = ctk.BooleanVar(value=STYLE_PRESETS["Clean"]["italic"])
        self.underline_var = ctk.BooleanVar(value=STYLE_PRESETS["Clean"]["underline"])
        self.caption_width_var = ctk.DoubleVar(value=STYLE_PRESETS["Clean"]["width"])
        self.caption_height_var = ctk.DoubleVar(value=STYLE_PRESETS["Clean"]["height"])
        self.pos_x_var = ctk.DoubleVar(value=0.5)
        self.pos_y_var = ctk.DoubleVar(value=0.88)
        self.export_status_var = ctk.StringVar(value="Select a video, add captions, then export.")
        self.assembly_pulse_phase = 0.0
        self.assembly_work_phase = 0
        self.provider_collapsed = False

        self._build_ui()
        self._apply_style_preset("Clean")
        self._refresh_source_preview()
        self._refresh_output_preview()
        self.after(40, self._drain_ui_events)
        self.after(140, self._tick_assemblyai_button_animation)

    def _check_auto_caption_support(self) -> bool:
        try:
            import importlib.util

            return importlib.util.find_spec("faster_whisper") is not None
        except Exception:
            return False

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_primary"])
        header.pack(fill="x", padx=28, pady=(18, 10))

        badge = ctk.CTkLabel(
            header,
            text="DESKTOP CAPS UTILITY",
            fg_color=COLORS["surface"],
            text_color=COLORS["primary_soft"],
            corner_radius=18,
            font=mono_font(13, "bold"),
            padx=18,
            pady=8,
        )
        badge.pack(anchor="w")

        title_row = ctk.CTkFrame(header, fg_color="transparent")
        title_row.pack(fill="x", pady=(16, 0))

        mark = ctk.CTkLabel(
            title_row,
            text="GC",
            width=72,
            height=72,
            fg_color=COLORS["surface"],
            text_color=COLORS["primary_soft"],
            corner_radius=24,
            font=ui_font(26, "bold"),
        )
        mark.pack(side="left")

        title_stack = ctk.CTkFrame(title_row, fg_color="transparent")
        title_stack.pack(side="left", padx=(18, 0), fill="x", expand=True)

        ctk.CTkLabel(title_stack, text=APP_NAME, text_color=COLORS["text_primary"], font=ui_font(54, "bold")).pack(anchor="w")
        ctk.CTkLabel(
            title_stack,
            text="Turn spoken video into clean, readable, platform-ready captions fast.",
            text_color=COLORS["text_secondary"],
            font=ui_font(22),
        ).pack(anchor="w", pady=(2, 0))

        self.scroll = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg_primary"], corner_radius=0)
        self.scroll.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        self._build_source_section()
        self._build_style_section()
        self._build_captions_section()
        self._build_export_section()
        self._build_log_section()

    def _build_section(self, parent, title: str, subtitle: str) -> ctk.CTkFrame:
        section = ctk.CTkFrame(parent, fg_color=COLORS["surface"], corner_radius=28, border_width=1, border_color=COLORS["border"])
        section.pack(fill="x", pady=(0, 22), padx=8)
        ctk.CTkLabel(section, text=title, text_color=COLORS["text_primary"], font=ui_font(22, "bold")).pack(anchor="w", padx=24, pady=(20, 0))
        ctk.CTkLabel(section, text=subtitle, text_color=COLORS["text_secondary"], font=ui_font(15)).pack(anchor="w", padx=24, pady=(4, 16))
        return section

    def _build_source_section(self) -> None:
        section = self._build_section(self.scroll, "Source Video", "Load a clip, scrub it, and use the preview as the live caption workspace.")

        preview_row = ctk.CTkFrame(section, fg_color="transparent")
        preview_row.pack(fill="x", padx=22, pady=(0, 16))

        self.source_preview_frame = ctk.CTkFrame(preview_row, fg_color=COLORS["bg_secondary"], corner_radius=28, border_width=1, border_color=COLORS["border"])
        self.source_preview_frame.pack(fill="x", expand=True)
        self.source_preview_label = ctk.CTkLabel(self.source_preview_frame, text="")
        self.source_preview_label.pack(fill="both", expand=True, padx=8, pady=8)
        self._register_drop_target(self.source_preview_frame)
        self._register_drop_target(self.source_preview_label)
        self._bind_workspace_events(self.source_preview_frame)
        self._bind_workspace_events(self.source_preview_label)

        action_row = ctk.CTkFrame(section, fg_color="transparent")
        action_row.pack(fill="x", padx=24, pady=(0, 10))

        self.select_video_button = ctk.CTkButton(
            action_row,
            text="Select Video",
            command=self._select_video,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color="#0A0908",
            corner_radius=18,
            height=44,
            font=ui_font(16, "bold"),
        )
        self.select_video_button.pack(side="left")

        self.import_captions_button = ctk.CTkButton(
            action_row,
            text="Import SRT / VTT",
            command=self._import_captions,
            fg_color="transparent",
            hover_color=COLORS["bg_secondary"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            corner_radius=18,
            height=44,
            font=ui_font(16, "bold"),
            state="disabled",
        )
        self.import_captions_button.pack(side="left", padx=(12, 0))

        self.auto_caption_glow = ctk.CTkFrame(action_row, fg_color="#2A1508", corner_radius=22)
        self.auto_caption_glow.pack(side="left", padx=(12, 0))
        auto_shell = ctk.CTkFrame(self.auto_caption_glow, fg_color=COLORS["surface"], corner_radius=20, border_width=1, border_color=COLORS["border"])
        auto_shell.pack(padx=3, pady=3)
        self.auto_caption_button = ctk.CTkButton(
            auto_shell,
            text="Transcribe with AssemblyAI",
            command=self._auto_caption,
            fg_color="transparent",
            hover_color=COLORS["bg_secondary"],
            border_width=0,
            text_color=COLORS["text_primary"],
            corner_radius=18,
            height=44,
            font=ui_font(16, "bold"),
            state="disabled",
        )
        self.auto_caption_button.pack(padx=2, pady=2)

        self.add_caption_button = ctk.CTkButton(
            action_row,
            text="Add Caption Here",
            command=self._add_caption_here,
            fg_color="transparent",
            hover_color=COLORS["bg_secondary"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            corner_radius=18,
            height=44,
            font=ui_font(16, "bold"),
            state="disabled",
        )
        self.add_caption_button.pack(side="left", padx=(12, 0))

        self.video_info_label = ctk.CTkLabel(section, text="Drop a source video here or choose one from disk.", text_color=COLORS["text_primary"], font=ui_font(18, "bold"))
        self.video_info_label.pack(anchor="w", padx=24)
        self.video_meta_label = ctk.CTkLabel(section, text="Duration: --:--.-- | Resolution: -- | Audio: --", text_color=COLORS["primary_soft"], font=mono_font(14, "bold"))
        self.video_meta_label.pack(anchor="w", padx=24, pady=(6, 0))

        scrub_row = ctk.CTkFrame(section, fg_color="transparent")
        scrub_row.pack(fill="x", padx=24, pady=(16, 0))
        ctk.CTkLabel(scrub_row, text="Preview Time", text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(side="left")
        self.preview_time_label = ctk.CTkLabel(scrub_row, text="00:00.00", text_color=COLORS["primary_soft"], font=mono_font(14, "bold"))
        self.preview_time_label.pack(side="right")
        self.preview_slider = ctk.CTkSlider(
            section,
            from_=0,
            to=1,
            number_of_steps=100,
            command=self._on_preview_scrub,
            progress_color=COLORS["primary"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            fg_color=COLORS["track"],
            state="disabled",
        )
        self.preview_slider.pack(fill="x", padx=24, pady=(6, 12))

        self.workspace_hint_label = ctk.CTkLabel(
            section,
            text="Grab inside the box to move it. Grab a side to change width or height. Grab a corner to resize both. Hold Shift and use the wheel to widen or tighten the box.",
            text_color=COLORS["text_muted"],
            font=ui_font(13),
        )
        self.workspace_hint_label.pack(anchor="w", padx=24, pady=(0, 16))

        self.provider_card = ctk.CTkFrame(section, fg_color=COLORS["bg_secondary"], corner_radius=24, border_width=1, border_color=COLORS["border"])
        self.provider_card.pack(fill="x", padx=22, pady=(0, 22))

        glow_row = ctk.CTkFrame(self.provider_card, fg_color="transparent")
        glow_row.pack(fill="x", padx=18, pady=(18, 8))

        self.provider_title_glow = ctk.CTkFrame(glow_row, fg_color="#3B1A07", corner_radius=22)
        self.provider_title_glow.pack(side="left", padx=(0, 12))
        provider_title_shell = ctk.CTkFrame(self.provider_title_glow, fg_color=COLORS["surface"], corner_radius=20, border_width=1, border_color="#5A2A0D")
        provider_title_shell.pack(padx=3, pady=3)
        ctk.CTkLabel(provider_title_shell, text="AssemblyAI Cloud Transcription", text_color=COLORS["primary_soft"], font=ui_font(18, "bold"), padx=18, pady=10).pack()

        self.signup_glow = ctk.CTkFrame(glow_row, fg_color="#512108", corner_radius=22)
        self.signup_glow.pack(side="left")
        signup_shell = ctk.CTkFrame(self.signup_glow, fg_color=COLORS["surface"], corner_radius=20, border_width=1, border_color="#6A2D0D")
        signup_shell.pack(padx=3, pady=3)
        self.signup_button = ctk.CTkButton(
            signup_shell,
            text="Sign Up / $100 Free Credit",
            command=self._open_assemblyai_signup,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color="#090807",
            corner_radius=18,
            height=42,
            font=ui_font(14, "bold"),
        )
        self.signup_button.pack(padx=3, pady=3)

        self.provider_toggle_button = ctk.CTkButton(
            glow_row,
            text="Hide",
            command=self._toggle_provider_card,
            fg_color="transparent",
            hover_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            corner_radius=18,
            height=40,
            font=ui_font(13, "bold"),
            width=86,
        )
        self.provider_toggle_button.pack(side="right")

        self.provider_body = ctk.CTkFrame(self.provider_card, fg_color="transparent")
        self.provider_body.pack(fill="x", padx=0, pady=(0, 0))

        ctk.CTkLabel(
            self.provider_body,
            text="AssemblyAI is an independent third-party provider. GlideCaps is not part of or endorsed by AssemblyAI. If you choose to sign up using our link, you may receive promotional credits and Natfla Ltd may receive referral compensation at no extra cost to you. Only extracted audio is uploaded for transcription, not the full video file.",
            text_color=COLORS["text_secondary"],
            font=ui_font(14),
            wraplength=1080,
            justify="left",
        ).pack(anchor="w", padx=20)

        self.provider_links = ctk.CTkFrame(self.provider_body, fg_color="transparent")
        self.provider_links.pack(fill="x", padx=20, pady=(14, 12))
        self.api_keys_button = ctk.CTkButton(self.provider_links, text="API Keys Page", command=lambda: webbrowser.open(ASSEMBLYAI_DASHBOARD_KEYS_URL), fg_color="transparent", hover_color=COLORS["surface"], border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=40, font=ui_font(14, "bold"))
        self.docs_button = ctk.CTkButton(self.provider_links, text="Docs", command=lambda: webbrowser.open(ASSEMBLYAI_DOCS_URL), fg_color="transparent", hover_color=COLORS["surface"], border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=40, font=ui_font(14, "bold"))
        self._update_provider_link_visibility()

        ctk.CTkLabel(self.provider_body, text="How to connect: 1. Click the signup button once. 2. Open API Keys. 3. Copy a key from the AssemblyAI dashboard. 4. Paste it below. 5. Save the key. 6. Use Transcribe with AssemblyAI.", text_color=COLORS["primary_soft"], font=ui_font(14)).pack(anchor="w", padx=20, pady=(0, 10))

        api_row = ctk.CTkFrame(self.provider_body, fg_color="transparent")
        api_row.pack(fill="x", padx=20, pady=(0, 12))
        self.api_key_entry = ctk.CTkEntry(api_row, textvariable=self.assembly_api_key_var, placeholder_text="Paste your AssemblyAI API key", show="*", fg_color=COLORS["surface_alt"], border_color=COLORS["border"], text_color=COLORS["text_primary"], font=mono_font(14))
        self.api_key_entry.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(api_row, text="Save Key", command=self._save_api_key, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color="#090807", corner_radius=18, height=40, font=ui_font(14, "bold")).pack(side="left", padx=(10, 0))
        ctk.CTkButton(api_row, text="Clear", command=self._clear_api_key, fg_color="transparent", hover_color=COLORS["surface"], border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=40, font=ui_font(14, "bold")).pack(side="left", padx=(10, 0))

        self.save_key_checkbox = ctk.CTkCheckBox(self.provider_body, text="Save this key securely on this device", variable=self.save_api_key_var, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color=COLORS["text_secondary"], border_color=COLORS["border"], font=ui_font(13))
        self.save_key_checkbox.pack(anchor="w", padx=20, pady=(0, 16))

    def _build_captions_section(self) -> None:
        section = self._build_section(self.scroll, "Captions", "Edit the lines, timing, and wording that will be burned into the video.")
        body = ctk.CTkFrame(section, fg_color="transparent")
        body.pack(fill="x", padx=22, pady=(0, 22))
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)

        list_card = ctk.CTkFrame(body, fg_color=COLORS["bg_secondary"], corner_radius=26, border_width=1, border_color=COLORS["border"])
        list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ctk.CTkLabel(list_card, text="Caption Blocks", text_color=COLORS["text_primary"], font=ui_font(20, "bold")).pack(anchor="w", padx=20, pady=(18, 10))
        self.caption_list = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.caption_list.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        editor = ctk.CTkFrame(body, fg_color=COLORS["bg_secondary"], corner_radius=26, border_width=1, border_color=COLORS["border"])
        editor.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
        ctk.CTkLabel(editor, text="Selected Caption", text_color=COLORS["text_primary"], font=ui_font(20, "bold")).pack(anchor="w", padx=20, pady=(18, 10))

        time_row = ctk.CTkFrame(editor, fg_color="transparent")
        time_row.pack(fill="x", padx=20, pady=(0, 12))
        time_row.grid_columnconfigure(0, weight=1)
        time_row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(time_row, text="Start", text_color=COLORS["text_primary"], font=ui_font(14, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(time_row, text="End", text_color=COLORS["text_primary"], font=ui_font(14, "bold")).grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.start_entry = ctk.CTkEntry(time_row, fg_color=COLORS["surface_alt"], border_color=COLORS["border"], text_color=COLORS["text_primary"], font=mono_font(15))
        self.start_entry.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.end_entry = ctk.CTkEntry(time_row, fg_color=COLORS["surface_alt"], border_color=COLORS["border"], text_color=COLORS["text_primary"], font=mono_font(15))
        self.end_entry.grid(row=1, column=1, sticky="ew", padx=(12, 0), pady=(6, 0))

        self.caption_textbox = ctk.CTkTextbox(editor, fg_color=COLORS["surface_alt"], border_color=COLORS["border"], border_width=1, text_color=COLORS["text_primary"], font=ui_font(16), wrap="word", height=200)
        self.caption_textbox.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        button_row = ctk.CTkFrame(editor, fg_color="transparent")
        button_row.pack(fill="x", padx=20, pady=(0, 18))
        self.save_caption_button = ctk.CTkButton(button_row, text="Save Caption", command=self._save_selected_caption, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color="#090807", corner_radius=18, height=42, font=ui_font(15, "bold"), state="disabled")
        self.save_caption_button.pack(side="left")
        self.split_caption_button = ctk.CTkButton(button_row, text="Split at Preview Time", command=self._split_selected_caption, fg_color="transparent", hover_color=COLORS["surface"], border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=42, font=ui_font(15, "bold"), state="disabled")
        self.split_caption_button.pack(side="left", padx=(12, 0))
        self.delete_caption_button = ctk.CTkButton(button_row, text="Delete", command=self._delete_selected_caption, fg_color="transparent", hover_color="#291414", border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=42, font=ui_font(15, "bold"), state="disabled")
        self.delete_caption_button.pack(side="right")

    def _build_style_section(self) -> None:
        section = self._build_section(self.scroll, "Style and Placement", "These controls update the source workspace directly. Drag inside the preview to move the caption, then fine-tune here.")
        control_grid = ctk.CTkFrame(section, fg_color="transparent")
        control_grid.pack(fill="x", padx=24, pady=(0, 18))
        for idx in range(4):
            control_grid.grid_columnconfigure(idx, weight=1)

        self._add_combo_field(control_grid, "Style Preset", self.style_preset_var, PRESET_NAMES, self._on_style_changed, 0, 0)
        self._add_combo_field(control_grid, "Export Aspect", self.aspect_var, EXPORT_ASPECTS, self._refresh_source_preview, 0, 1)
        self._add_combo_field(control_grid, "Frame Mode", self.frame_mode_var, FRAME_MODES, self._refresh_source_preview, 0, 2)
        self._add_combo_field(control_grid, "Placement", self.placement_var, PLACEMENTS, self._on_placement_changed, 0, 3)
        self._add_combo_field(control_grid, "Font", self.font_name_var, FONT_OPTIONS, self._refresh_source_preview, 1, 0)
        self._add_combo_field(control_grid, "Text Color", self.text_color_var, list(COLOR_OPTIONS.keys()), self._refresh_source_preview, 1, 1)
        self._add_combo_field(control_grid, "Outline Color", self.stroke_color_var, list(OUTLINE_COLOR_OPTIONS.keys()), self._refresh_source_preview, 1, 2)

        toggle_frame = ctk.CTkFrame(control_grid, fg_color="transparent")
        toggle_frame.grid(row=1, column=3, sticky="ew", padx=10, pady=12)
        ctk.CTkLabel(toggle_frame, text="Text Tools", text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(anchor="w")
        toggle_row = ctk.CTkFrame(toggle_frame, fg_color="transparent")
        toggle_row.pack(fill="x", pady=(8, 0))
        self.bold_checkbox = ctk.CTkCheckBox(toggle_row, text="Bold", variable=self.bold_var, command=self._refresh_source_preview, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color=COLORS["text_primary"], border_color=COLORS["border"], font=ui_font(13))
        self.bold_checkbox.pack(side="left")
        self.italic_checkbox = ctk.CTkCheckBox(toggle_row, text="Italic", variable=self.italic_var, command=self._refresh_source_preview, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color=COLORS["text_primary"], border_color=COLORS["border"], font=ui_font(13))
        self.italic_checkbox.pack(side="left", padx=(12, 0))
        self.underline_checkbox = ctk.CTkCheckBox(toggle_row, text="Underline", variable=self.underline_var, command=self._refresh_source_preview, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color=COLORS["text_primary"], border_color=COLORS["border"], font=ui_font(13))
        self.underline_checkbox.pack(side="left", padx=(12, 0))
        self.background_checkbox = ctk.CTkCheckBox(toggle_frame, text="Background Plate", variable=self.background_var, command=self._refresh_source_preview, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color=COLORS["text_primary"], border_color=COLORS["border"], font=ui_font(13))
        self.background_checkbox.pack(anchor="w", pady=(8, 0))

        slider_grid = ctk.CTkFrame(section, fg_color="transparent")
        slider_grid.pack(fill="x", padx=24, pady=(0, 18))
        for idx in range(4):
            slider_grid.grid_columnconfigure(idx, weight=1)

        font_frame = ctk.CTkFrame(slider_grid, fg_color="transparent")
        font_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=12)
        ctk.CTkLabel(font_frame, text="Font Size", text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(anchor="w")
        self.font_size_label = ctk.CTkLabel(font_frame, text=str(self.font_size_var.get()), text_color=COLORS["primary_soft"], font=mono_font(13, "bold"))
        self.font_size_label.pack(anchor="e")
        self.font_size_slider = ctk.CTkSlider(font_frame, from_=24, to=112, number_of_steps=88, command=self._on_font_size_changed, progress_color=COLORS["primary"], button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"], fg_color=COLORS["track"])
        self.font_size_slider.set(self.font_size_var.get())
        self.font_size_slider.pack(fill="x", pady=(6, 0))

        outline_frame = ctk.CTkFrame(slider_grid, fg_color="transparent")
        outline_frame.grid(row=0, column=1, sticky="ew", padx=10, pady=12)
        ctk.CTkLabel(outline_frame, text="Outline", text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(anchor="w")
        self.outline_label = ctk.CTkLabel(outline_frame, text=f"{self.outline_var.get():.1f}", text_color=COLORS["primary_soft"], font=mono_font(13, "bold"))
        self.outline_label.pack(anchor="e")
        self.outline_slider = ctk.CTkSlider(outline_frame, from_=0, to=8, number_of_steps=40, command=self._on_outline_changed, progress_color=COLORS["primary"], button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"], fg_color=COLORS["track"])
        self.outline_slider.set(self.outline_var.get())
        self.outline_slider.pack(fill="x", pady=(6, 0))

        width_frame = ctk.CTkFrame(slider_grid, fg_color="transparent")
        width_frame.grid(row=0, column=2, sticky="ew", padx=10, pady=12)
        ctk.CTkLabel(width_frame, text="Caption Box", text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(anchor="w")
        self.caption_width_label = ctk.CTkLabel(width_frame, text=f"{int(round(self.caption_width_var.get() * 100))}%", text_color=COLORS["primary_soft"], font=mono_font(13, "bold"))
        self.caption_width_label.pack(anchor="e")
        self.caption_width_slider = ctk.CTkSlider(width_frame, from_=0.45, to=0.96, number_of_steps=51, command=self._on_caption_width_changed, progress_color=COLORS["primary"], button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"], fg_color=COLORS["track"])
        self.caption_width_slider.set(self.caption_width_var.get())
        self.caption_width_slider.pack(fill="x", pady=(6, 0))
        self.caption_height_label = ctk.CTkLabel(width_frame, text=f"{int(round(self.caption_height_var.get() * 100))}%", text_color=COLORS["text_secondary"], font=mono_font(12, "bold"))
        self.caption_height_label.pack(anchor="e", pady=(8, 0))
        self.caption_height_slider = ctk.CTkSlider(width_frame, from_=0.10, to=0.60, number_of_steps=50, command=self._on_caption_height_changed, progress_color=COLORS["primary"], button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"], fg_color=COLORS["track"])
        self.caption_height_slider.set(self.caption_height_var.get())
        self.caption_height_slider.pack(fill="x", pady=(6, 0))

        free_pos_frame = ctk.CTkFrame(slider_grid, fg_color="transparent")
        free_pos_frame.grid(row=0, column=3, sticky="ew", padx=10, pady=12)
        ctk.CTkLabel(free_pos_frame, text="Placement Indicators", text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(anchor="w")
        self.pos_x_label = ctk.CTkLabel(free_pos_frame, text="X 50%", text_color=COLORS["text_secondary"], font=mono_font(12))
        self.pos_x_label.pack(anchor="w", pady=(6, 0))
        self.pos_x_slider = ctk.CTkSlider(free_pos_frame, from_=0.05, to=0.95, number_of_steps=90, command=self._on_position_changed, progress_color=COLORS["primary"], button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"], fg_color=COLORS["track"])
        self.pos_x_slider.set(self.pos_x_var.get())
        self.pos_x_slider.pack(fill="x")
        self.pos_y_label = ctk.CTkLabel(free_pos_frame, text="Y 88%", text_color=COLORS["text_secondary"], font=mono_font(12))
        self.pos_y_label.pack(anchor="w", pady=(8, 0))
        self.pos_y_slider = ctk.CTkSlider(free_pos_frame, from_=0.05, to=0.95, number_of_steps=90, command=self._on_position_changed, progress_color=COLORS["primary"], button_color=COLORS["primary"], button_hover_color=COLORS["primary_hover"], fg_color=COLORS["track"])
        self.pos_y_slider.set(self.pos_y_var.get())
        self.pos_y_slider.pack(fill="x")

    def _build_export_section(self) -> None:
        section = self._build_section(self.scroll, "Export", "Burn the captions into a final MP4 with the current style settings.")
        output_row = ctk.CTkFrame(section, fg_color="transparent")
        output_row.pack(fill="x", padx=24, pady=(0, 14))
        self.output_label = ctk.CTkLabel(output_row, text=str(self.output_dir), text_color=COLORS["text_secondary"], font=mono_font(13))
        self.output_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(output_row, text="Choose Output", command=self._choose_output_path, fg_color="transparent", hover_color=COLORS["surface"], border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=42, font=ui_font(15, "bold")).pack(side="right")

        self.export_progress = ctk.CTkProgressBar(section, progress_color=COLORS["primary"], fg_color=COLORS["track"], height=14, corner_radius=8)
        self.export_progress.set(0)
        self.export_progress.pack(fill="x", padx=24, pady=(2, 12))
        self.export_status_label = ctk.CTkLabel(section, textvariable=self.export_status_var, text_color=COLORS["text_secondary"], font=ui_font(14))
        self.export_status_label.pack(anchor="w", padx=24)
        action_row = ctk.CTkFrame(section, fg_color="transparent")
        action_row.pack(anchor="w", padx=24, pady=(16, 24))
        self.export_button = ctk.CTkButton(action_row, text="Create Captioned Video", command=self._export_video, fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"], text_color="#090807", corner_radius=18, height=52, font=ui_font(17, "bold"), state="disabled")
        self.export_button.pack(side="left")
        self.stop_export_button = ctk.CTkButton(action_row, text="Stop Export", command=self._abort_export, fg_color="transparent", hover_color="#291414", border_width=1, border_color=COLORS["border"], text_color=COLORS["text_primary"], corner_radius=18, height=52, font=ui_font(16, "bold"), state="disabled")
        self.stop_export_button.pack(side="left", padx=(12, 0))

    def _build_log_section(self) -> None:
        section = self._build_section(self.scroll, "Console", "Development-phase logs and FFmpeg output appear here.")
        self.log_box = ctk.CTkTextbox(section, fg_color=COLORS["bg_secondary"], border_color=COLORS["border"], border_width=1, text_color=COLORS["text_primary"], font=mono_font(13), height=220, wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=22, pady=(0, 10))
        footer = ctk.CTkFrame(section, fg_color="transparent")
        footer.pack(fill="x", padx=22, pady=(0, 16))
        ctk.CTkButton(
            footer,
            text="Report issue",
            command=self._report_issue,
            fg_color="transparent",
            hover_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_muted"],
            corner_radius=14,
            height=30,
            width=100,
            font=ui_font(12),
        ).pack(side="right")
        self._log("GlideCaps ready.")

    def _default_caption_range(self) -> tuple[float, float]:
        if self.video_info is None:
            return (0.0, 2.5)
        start = clamp(self.preview_time, 0.0, max(0.0, self.video_info.duration - 0.2))
        end = clamp(start + 2.5, start + 0.2, self.video_info.duration)
        return (start, end)

    def _add_combo_field(self, parent, label: str, variable, values: list[str], command, row: int, column: int) -> None:
        field = ctk.CTkFrame(parent, fg_color="transparent")
        field.grid(row=row, column=column, sticky="ew", padx=10, pady=12)
        ctk.CTkLabel(field, text=label, text_color=COLORS["text_primary"], font=ui_font(15, "bold")).pack(anchor="w")
        combo = ctk.CTkComboBox(
            field,
            variable=variable,
            values=values,
            command=lambda _value: command(),
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface_alt"],
            dropdown_hover_color=COLORS["surface"],
            dropdown_text_color=COLORS["text_primary"],
            text_color=COLORS["text_primary"],
            corner_radius=18,
            height=44,
            font=ui_font(15),
        )
        combo.pack(fill="x", pady=(6, 0))

    def _set_image(self, label: ctk.CTkLabel, image: Image.Image, slot: str) -> None:
        tk_image = ctk.CTkImage(light_image=image, dark_image=image, size=image.size)
        if slot == "source":
            self.source_preview_image = tk_image
        else:
            self.output_preview_image = tk_image
        label.configure(image=tk_image, text="")

    def _bind_workspace_events(self, widget) -> None:
        widget.bind("<ButtonPress-1>", self._on_workspace_press)
        widget.bind("<B1-Motion>", self._on_workspace_drag)
        widget.bind("<ButtonRelease-1>", self._on_workspace_release)
        widget.bind("<MouseWheel>", self._on_workspace_wheel)
        widget.bind("<Shift-MouseWheel>", self._on_workspace_wheel)

    def _current_style_payload(self) -> dict:
        return {
            "font_name": self.font_name_var.get(),
            "font_size": int(self.font_size_var.get()),
            "placement": self.placement_var.get(),
            "x_norm": float(self.pos_x_var.get()),
            "y_norm": float(self.pos_y_var.get()),
            "caption_width": float(self.caption_width_var.get()),
            "caption_height": float(self.caption_height_var.get()),
            "text_color": color_choice_value(self.text_color_var.get(), COLOR_OPTIONS),
            "stroke_color": color_choice_value(self.stroke_color_var.get(), OUTLINE_COLOR_OPTIONS),
            "outline": float(self.outline_var.get()),
            "background": bool(self.background_var.get()),
            "background_color": "#000000",
            "bold": bool(self.bold_var.get()),
            "italic": bool(self.italic_var.get()),
            "underline": bool(self.underline_var.get()),
            "aspect": self.aspect_var.get(),
            "frame_mode": self.frame_mode_var.get(),
        }

    def _selected_or_active_caption_text(self) -> str:
        if self.selected_caption_index is not None and 0 <= self.selected_caption_index < len(self.captions):
            return self.captions[self.selected_caption_index].text
        return active_caption_text(self.captions, self.preview_time)

    def _refresh_action_button_states(self) -> None:
        has_video = self.video_path is not None
        has_key = bool(self.assembly_api_key_var.get().strip())
        import_state = "normal" if has_video else "disabled"
        self.import_captions_button.configure(state=import_state)
        self.add_caption_button.configure(state=import_state)
        self.export_button.configure(state="normal" if has_video and not self.is_transcribing and not self.is_exporting else "disabled")
        self.stop_export_button.configure(state="normal" if self.is_exporting else "disabled")
        if self.is_transcribing:
            self.auto_caption_button.configure(state="disabled")
        else:
            self.auto_caption_button.configure(state="normal" if has_video and has_key else "disabled")

    def _report_issue(self) -> None:
        subject = quote(f"{APP_NAME} support request")
        body = quote(
            "Please describe what happened and paste the console output if possible.\n\n"
            f"App version: {APP_MARKETING_VERSION}\n"
        )
        webbrowser.open(f"mailto:{SUPPORT_EMAIL}?subject={subject}&body={body}")

    @staticmethod
    def _point_in_box(x: int, y: int, box: Optional[tuple[int, int, int, int]]) -> bool:
        if box is None:
            return False
        left, top, right, bottom = box
        return left <= x <= right and top <= y <= bottom

    def _hit_workspace_handle(self, x: int, y: int) -> Optional[str]:
        for name, handle_box in self.workspace_state.handle_boxes.items():
            if self._point_in_box(x, y, handle_box):
                return name
        return None

    def _set_workspace_position_from_pointer(self, event, clamp_x: bool = True) -> None:
        canvas_left, canvas_top, canvas_right, canvas_bottom = self.workspace_state.canvas_box
        if canvas_right <= canvas_left or canvas_bottom <= canvas_top:
            return
        x_norm = (event.x - canvas_left) / max(1, canvas_right - canvas_left)
        y_norm = (event.y - canvas_top) / max(1, canvas_bottom - canvas_top)
        self.placement_var.set("Free")
        self.pos_x_var.set(clamp(x_norm, 0.05 if clamp_x else 0.0, 0.95))
        self.pos_y_var.set(clamp(y_norm, 0.05, 0.95))
        self.pos_x_slider.set(self.pos_x_var.get())
        self.pos_y_slider.set(self.pos_y_var.get())
        self._update_position_labels()
        self._toggle_position_controls()

    def _on_workspace_press(self, event) -> None:
        if self.video_path is None or self.current_frame is None or not self.captions:
            return
        handle = self._hit_workspace_handle(event.x, event.y)
        if handle:
            self.workspace_drag_mode = f"resize:{handle}"
        elif self._point_in_box(event.x, event.y, self.workspace_state.caption_box):
            self.workspace_drag_mode = "move"
        elif self._point_in_box(event.x, event.y, self.workspace_state.canvas_box):
            self.workspace_drag_mode = "move"
        else:
            self.workspace_drag_mode = None
            return

        self.workspace_drag_origin = {
            "event_x": event.x,
            "event_y": event.y,
            "pos_x": self.pos_x_var.get(),
            "pos_y": self.pos_y_var.get(),
            "width": self.caption_width_var.get(),
            "height": self.caption_height_var.get(),
        }
        if self.workspace_drag_mode == "move":
            self._set_workspace_position_from_pointer(event)
            self._refresh_source_preview()

    def _on_workspace_drag(self, event) -> None:
        if self.workspace_drag_origin is None:
            return
        canvas_left, canvas_top, canvas_right, canvas_bottom = self.workspace_state.canvas_box
        canvas_width = max(1, canvas_right - canvas_left)
        canvas_height = max(1, canvas_bottom - canvas_top)
        dx = (event.x - self.workspace_drag_origin["event_x"]) / canvas_width
        dy = (event.y - self.workspace_drag_origin["event_y"]) / canvas_height
        if self.workspace_drag_mode == "move":
            self.placement_var.set("Free")
            self.pos_x_var.set(clamp(self.workspace_drag_origin["pos_x"] + dx, 0.05, 0.95))
            self.pos_y_var.set(clamp(self.workspace_drag_origin["pos_y"] + dy, 0.05, 0.95))
        elif self.workspace_drag_mode and self.workspace_drag_mode.startswith("resize:"):
            self.placement_var.set("Free")
            handle = self.workspace_drag_mode.split(":", 1)[1]
            width = self.workspace_drag_origin["width"]
            height = self.workspace_drag_origin["height"]
            pos_x = self.workspace_drag_origin["pos_x"]
            pos_y = self.workspace_drag_origin["pos_y"]

            if "e" in handle:
                width += dx
                pos_x += dx / 2
            if "w" in handle:
                width -= dx
                pos_x += dx / 2
            if "s" in handle:
                height += dy
                pos_y += dy / 2
            if "n" in handle:
                height -= dy
                pos_y += dy / 2

            self.caption_width_var.set(clamp(width, 0.22, 0.96))
            self.caption_height_var.set(clamp(height, 0.10, 0.60))
            self.pos_x_var.set(clamp(pos_x, 0.05, 0.95))
            self.pos_y_var.set(clamp(pos_y, 0.05, 0.95))

        self.pos_x_slider.set(self.pos_x_var.get())
        self.pos_y_slider.set(self.pos_y_var.get())
        self.caption_width_slider.set(self.caption_width_var.get())
        self.caption_height_slider.set(self.caption_height_var.get())
        self.caption_width_label.configure(text=f"{int(round(self.caption_width_var.get() * 100))}%")
        self.caption_height_label.configure(text=f"{int(round(self.caption_height_var.get() * 100))}%")
        self._update_position_labels()
        self._toggle_position_controls()
        self._refresh_source_preview()

    def _on_workspace_release(self, _event) -> None:
        self.workspace_drag_mode = None
        self.workspace_drag_origin = None

    def _on_workspace_wheel(self, event) -> None:
        if self.video_path is None:
            return
        delta = 1 if event.delta > 0 else -1
        if event.state & 0x0001:
            next_width = clamp(self.caption_width_var.get() + (0.02 * delta), 0.45, 0.96)
            self.caption_width_var.set(next_width)
            self.caption_width_slider.set(next_width)
            self.caption_width_label.configure(text=f"{int(round(next_width * 100))}%")
        else:
            next_height = clamp(self.caption_height_var.get() + (0.02 * delta), 0.10, 0.60)
            self.caption_height_var.set(next_height)
            self.caption_height_slider.set(next_height)
            self.caption_height_label.configure(text=f"{int(round(next_height * 100))}%")
        self._refresh_source_preview()

    def _register_drop_target(self, widget) -> None:
        widget.drop_target_register(DND_FILES)
        widget.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drop(self, event) -> None:
        raw = event.data.strip()
        if raw.startswith("{") and raw.endswith("}"):
            raw = raw[1:-1]
        path = Path(raw.strip('"')).expanduser()
        if not path.exists():
            messagebox.showerror(APP_NAME, "The dropped file could not be found.")
            return
        self._load_video(path)

    def _select_video(self) -> None:
        file_path = filedialog.askopenfilename(title="Select Source Video", filetypes=[("Video files", VIDEO_TYPES), ("All files", "*.*")])
        if file_path:
            self._load_video(Path(file_path))

    def _load_video(self, path: Path) -> None:
        try:
            ffprobe_path = resolve_binary("ffprobe")
            info = probe_video(path, ffprobe_path)
            preview = extract_frame(path, min(info.duration * 0.2, 4.0))
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            self._log(traceback.format_exc())
            return

        self.video_path = path
        self.video_info = info
        self.current_frame = preview
        self.preview_time = min(info.duration * 0.2, 4.0)
        self.output_path = self.output_dir / f"{path.stem}_captioned.mp4"
        self.preview_slider.configure(state="normal", from_=0, to=max(info.duration, 0.01), number_of_steps=max(1, int(info.duration * 5)))
        self.preview_slider.set(self.preview_time)
        self.preview_time_label.configure(text=format_seconds(self.preview_time))
        self.video_info_label.configure(text=shorten_middle(path.name, 72))
        frame_rate_text = f"{info.frame_rate:.2f}fps" if info.frame_rate else "fps unknown"
        self.video_meta_label.configure(text=f"Duration: {format_seconds(info.duration)} | Resolution: {info.width}x{info.height} | Audio {'Yes' if info.has_audio else 'No'} | {frame_rate_text}")
        self.output_label.configure(text=str(self.output_path))
        self._refresh_action_button_states()
        if not self.captions:
            self._populate_caption_editor()
        self._log(f"Loaded source video: {path}")
        self._refresh_source_preview()
        self._refresh_output_preview()

    def _refresh_source_preview(self) -> None:
        style = self._current_style_payload()
        if self.video_path is None:
            footer = "Load a source clip to start styling captions in-place."
        else:
            footer = (
                f"{self.aspect_var.get()} | {self.frame_mode_var.get()} | "
                f"Size {self.font_size_var.get()} | W {int(round(self.caption_width_var.get() * 100))}% | H {int(round(self.caption_height_var.get() * 100))}%"
            )
        image, state = build_workspace_preview(
            self.current_frame,
            self._selected_or_active_caption_text(),
            style["font_name"],
            style["font_size"],
            style["placement"],
            style["x_norm"],
            style["y_norm"],
            style["caption_width"],
            style["caption_height"],
            style["text_color"],
            style["stroke_color"],
            style["outline"],
            style["background"],
            style["background_color"],
            style["bold"],
            style["italic"],
            style["underline"],
            style["aspect"],
            style["frame_mode"],
            footer,
        )
        self.workspace_state = state
        self._set_image(self.source_preview_label, image, "source")

    def _refresh_output_preview(self) -> None:
        self._refresh_source_preview()

    def _on_preview_scrub(self, value: float) -> None:
        if self.video_path is None or self.video_info is None:
            return
        self.preview_time = clamp(float(value), 0.0, self.video_info.duration)
        self.preview_time_label.configure(text=format_seconds(self.preview_time))
        try:
            self.current_frame = extract_frame(self.video_path, self.preview_time)
        except Exception as exc:
            self._log(f"Preview refresh failed: {exc}")
        self._refresh_source_preview()
        self._refresh_output_preview()

    def _import_captions(self) -> None:
        file_path = filedialog.askopenfilename(title="Import Captions", filetypes=[("Caption files", "*.srt;*.vtt"), ("All files", "*.*")])
        if not file_path:
            return
        try:
            self.captions = parse_caption_file(Path(file_path))
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            self._log(traceback.format_exc())
            return
        self.selected_caption_index = 0 if self.captions else None
        self._rebuild_caption_list()
        self._populate_caption_editor()
        self._refresh_source_preview()
        self._log(f"Imported {len(self.captions)} caption blocks from {file_path}.")

    def _save_api_key(self) -> None:
        api_key = self.assembly_api_key_var.get().strip()
        if not api_key:
            messagebox.showinfo(APP_NAME, "Paste an AssemblyAI API key first.")
            return
        if self.save_api_key_var.get():
            try:
                save_assemblyai_key(api_key)
                self._log("Saved AssemblyAI API key securely for this Windows user.")
            except Exception as exc:
                messagebox.showerror(APP_NAME, f"Could not save the API key securely: {exc}")
                return
        else:
            clear_saved_assemblyai_key()
            self._log("AssemblyAI API key will be used for this session only.")
        self.provider_collapsed = True
        self._set_provider_collapsed(True)
        self._refresh_action_button_states()
        self.export_status_var.set("AssemblyAI key saved. Cloud transcription is ready.")
        self._log("AssemblyAI API key saved.")

    def _clear_api_key(self) -> None:
        self.assembly_api_key_var.set("")
        clear_saved_assemblyai_key()
        self._log("Cleared the saved AssemblyAI API key.")
        self.provider_collapsed = False
        self._set_provider_collapsed(False)
        self._refresh_action_button_states()
        messagebox.showinfo(APP_NAME, "Saved AssemblyAI API key cleared from this device.")

    def _open_assemblyai_signup(self) -> None:
        webbrowser.open(ASSEMBLYAI_REFERRAL_URL)
        if not self.has_seen_assemblyai_signup:
            self.has_seen_assemblyai_signup = True
            self.settings["assemblyai_signup_opened"] = True
            save_app_settings(self.settings)
            self._update_provider_link_visibility()
            self._log("AssemblyAI signup link opened. API Keys and Docs shortcuts are now visible.")
        self.provider_collapsed = False
        self._set_provider_collapsed(False)

    def _update_provider_link_visibility(self) -> None:
        for child in self.provider_links.winfo_children():
            child.pack_forget()
        if self.has_seen_assemblyai_signup:
            self.api_keys_button.pack(side="left")
            self.docs_button.pack(side="left", padx=(10, 0))

    def _set_provider_collapsed(self, collapsed: bool) -> None:
        self.provider_collapsed = collapsed
        if collapsed:
            self.provider_body.pack_forget()
            self.provider_toggle_button.configure(text="Show Setup")
        else:
            if not self.provider_body.winfo_manager():
                self.provider_body.pack(fill="x", padx=0, pady=(0, 0))
            self.provider_toggle_button.configure(text="Hide")

    def _toggle_provider_card(self) -> None:
        self._set_provider_collapsed(not self.provider_collapsed)

    def _tick_assemblyai_button_animation(self) -> None:
        self.assembly_pulse_phase += 0.22
        self.assembly_work_phase = (self.assembly_work_phase + 1) % 4
        has_key = bool(self.assembly_api_key_var.get().strip())
        ready_glow = int(46 + 26 * ((math.sin(self.assembly_pulse_phase) + 1) / 2))

        if self.is_transcribing:
            work_labels = [
                "AssemblyAI Working",
                "AssemblyAI Working.",
                "AssemblyAI Working..",
                "AssemblyAI Working...",
            ]
            self.auto_caption_button.configure(text=work_labels[self.assembly_work_phase], text_color=COLORS["primary_soft"])
            self.auto_caption_glow.configure(fg_color=f"#{min(255, 95 + ready_glow):02X}2A0D")
        else:
            self.auto_caption_button.configure(text="Transcribe with AssemblyAI")
            self.auto_caption_glow.configure(fg_color=f"#{ready_glow:02X}220B" if has_key else "#2A1508")
            if has_key:
                self.auto_caption_button.configure(text_color=COLORS["primary_soft"])
            else:
                self.auto_caption_button.configure(text_color=COLORS["text_primary"])

        self.provider_title_glow.configure(fg_color=f"#{max(34, ready_glow - 10):02X}1B08")
        self.signup_glow.configure(fg_color=f"#{max(42, ready_glow):02X}2108")
        self.after(140, self._tick_assemblyai_button_animation)

    def _auto_caption(self) -> None:
        if self.video_path is None:
            messagebox.showinfo(APP_NAME, "Load a source video first.")
            return
        api_key = self.assembly_api_key_var.get().strip()
        if not api_key:
            messagebox.showinfo(APP_NAME, "Paste an AssemblyAI API key first. Use the signup or API Keys buttons if you need help.")
            return
        if self.is_transcribing:
            return

        if self.save_api_key_var.get():
            try:
                save_assemblyai_key(api_key)
            except Exception:
                self._log("Could not persist the API key securely, continuing with session-only use.")

        self.is_transcribing = True
        self._refresh_action_button_states()
        self.export_status_var.set("Uploading audio to AssemblyAI and generating captions...")
        self.export_progress.set(0)
        self._log("Starting AssemblyAI transcription. Only extracted audio will be uploaded.")
        self.transcribe_thread = threading.Thread(
            target=self._run_assemblyai_transcription_worker,
            args=(self.video_path, api_key),
            daemon=True,
        )
        self.transcribe_thread.start()

    def _run_assemblyai_transcription_worker(self, video_path: Path, api_key: str) -> None:
        temp_dir: Optional[Path] = None
        try:
            ffmpeg_path = resolve_binary("ffmpeg")
            temp_dir = Path(tempfile.mkdtemp(prefix="glidecaps-aai-"))
            audio_path = temp_dir / "audio_for_transcription.mp3"
            self._queue_log("Extracting audio-only file for cloud transcription...")
            extract_audio_for_transcription(video_path, audio_path, ffmpeg_path)
            self._queue_progress(0.1, "Uploading audio to AssemblyAI...")
            upload_url = upload_audio_to_assemblyai(audio_path, api_key)
            self._queue_log("Audio uploaded. Creating AssemblyAI transcript job...")
            transcript_id = create_transcript_job(upload_url, api_key)
            self._queue_log(f"AssemblyAI transcript id: {transcript_id}")
            payload = poll_transcript_job(
                transcript_id,
                api_key,
                lambda status, elapsed: self._queue_poll_status(status, elapsed),
            )
            words = payload.get("words") or []
            if not words:
                raise RuntimeError("AssemblyAI completed the job but did not return word timestamps.")
            captions = build_captions_from_words(words)
            self._post_ui(lambda generated=captions: self._complete_transcription(generated))
        except Exception as exc:
            details = traceback.format_exc()
            self._post_ui(lambda error_text=str(exc), trace_text=details: self._fail_transcription(error_text, trace_text))
        finally:
            if temp_dir and temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)

    def _queue_poll_status(self, status: str, elapsed_seconds: float) -> None:
        ratio = 0.2 + min(0.75, elapsed_seconds / 120.0)
        self._queue_progress(ratio, f"AssemblyAI status: {status}")
        self._queue_log(f"AssemblyAI status: {status}")

    def _complete_transcription(self, captions: list[CaptionSegment]) -> None:
        self.is_transcribing = False
        self._refresh_action_button_states()
        self.export_progress.set(1.0)
        self.export_status_var.set(f"AssemblyAI complete: {len(captions)} caption blocks added.")
        self.captions = captions
        self.selected_caption_index = 0 if captions else None
        self._rebuild_caption_list()
        self._populate_caption_editor()
        if self.selected_caption_index is not None:
            self.preview_time = self.captions[self.selected_caption_index].start
            self.preview_slider.set(self.preview_time)
            self.preview_time_label.configure(text=format_seconds(self.preview_time))
            try:
                if self.video_path is not None:
                    self.current_frame = extract_frame(self.video_path, self.preview_time)
            except Exception as exc:
                self._log(f"Preview refresh failed after transcription: {exc}")
        self._refresh_source_preview()
        self._log(f"AssemblyAI transcription complete. Loaded {len(captions)} caption blocks.")

    def _fail_transcription(self, error_text: str, trace_text: str) -> None:
        self.is_transcribing = False
        self._refresh_action_button_states()
        self.export_progress.set(0)
        self.export_status_var.set("AssemblyAI transcription failed. See console output.")
        self._log(trace_text)
        messagebox.showerror(APP_NAME, error_text)

    def _add_caption_here(self) -> None:
        if self.video_info is None:
            return
        self.selected_caption_index = None
        self._populate_caption_editor(prefill_text="")
        self._set_caption_buttons_state(False)
        self.caption_textbox.focus_set()
        self._log(f"Ready to create a new caption block at {format_seconds(self._default_caption_range()[0])}.")

    def _rebuild_caption_list(self) -> None:
        for child in list(self.caption_list.winfo_children()):
            try:
                child.destroy()
            except Exception:
                pass
        if not self.captions:
            ctk.CTkLabel(
                self.caption_list,
                text="No caption blocks yet.\nType in the editor and click Create Caption, or use Add Caption Here at the current preview time.",
                text_color=COLORS["text_secondary"],
                font=ui_font(15),
                justify="left",
            ).pack(fill="x", padx=8, pady=12)
            self._set_caption_buttons_state(False)
            return
        self._set_caption_buttons_state(True)
        for index, segment in enumerate(self.captions):
            selected = index == self.selected_caption_index
            card = ctk.CTkFrame(
                self.caption_list,
                fg_color=COLORS["surface_alt"] if not selected else COLORS["primary"],
                corner_radius=18,
                border_width=1,
                border_color=COLORS["border"],
            )
            card.pack(fill="x", padx=8, pady=6)
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=(10, 4))
            badge = ctk.CTkLabel(
                row,
                text=f"#{index + 1}",
                width=36,
                height=28,
                corner_radius=12,
                fg_color=COLORS["surface"] if not selected else "#090807",
                text_color=COLORS["primary_soft"] if not selected else COLORS["primary_soft"],
                font=mono_font(12, "bold"),
            )
            badge.pack(side="left")
            time_label = ctk.CTkLabel(
                row,
                text=f"{format_seconds(segment.start)} - {format_seconds(segment.end)}",
                text_color=COLORS["text_primary"] if not selected else "#090807",
                font=ui_font(14, "bold"),
            )
            time_label.pack(side="left", padx=(10, 0))
            text_label = ctk.CTkLabel(
                card,
                text=shorten_middle(segment.text, 72),
                text_color=COLORS["text_secondary"] if not selected else "#2B1908",
                font=ui_font(13),
                wraplength=420,
                justify="left",
                anchor="w",
            )
            text_label.pack(fill="x", padx=14, pady=(0, 12))
            for widget in (card, row, badge, time_label, text_label):
                widget.bind("<Button-1>", lambda _event, idx=index: self._select_caption(idx))

    def _set_caption_buttons_state(self, enabled: bool) -> None:
        can_create = self.video_info is not None
        self.save_caption_button.configure(
            state="normal" if can_create else "disabled",
            text="Save Caption" if enabled else "Create Caption",
        )
        state = "normal" if enabled else "disabled"
        self.split_caption_button.configure(state=state)
        self.delete_caption_button.configure(state=state)

    def _select_caption(self, index: int) -> None:
        self.selected_caption_index = index
        if 0 <= index < len(self.captions) and self.video_path is not None:
            segment = self.captions[index]
            self.preview_time = clamp(segment.start, 0.0, self.video_info.duration if self.video_info else segment.start)
            self.preview_slider.set(self.preview_time)
            self.preview_time_label.configure(text=format_seconds(self.preview_time))
            try:
                self.current_frame = extract_frame(self.video_path, self.preview_time)
            except Exception as exc:
                self._log(f"Preview refresh failed when selecting caption: {exc}")
        self._rebuild_caption_list()
        self._populate_caption_editor()
        self._refresh_source_preview()

    def _populate_caption_editor(self, prefill_text: Optional[str] = None) -> None:
        self.caption_textbox.delete("1.0", "end")
        if self.selected_caption_index is None or self.selected_caption_index >= len(self.captions):
            start, end = self._default_caption_range()
            self.start_entry.delete(0, "end")
            self.end_entry.delete(0, "end")
            self.start_entry.insert(0, format_seconds(start))
            self.end_entry.insert(0, format_seconds(end))
            if prefill_text is not None:
                self.caption_textbox.insert("1.0", prefill_text)
            return
        segment = self.captions[self.selected_caption_index]
        self.start_entry.delete(0, "end")
        self.end_entry.delete(0, "end")
        self.start_entry.insert(0, format_seconds(segment.start))
        self.end_entry.insert(0, format_seconds(segment.end))
        self.caption_textbox.insert("1.0", segment.text)

    def _save_selected_caption(self) -> None:
        try:
            start = parse_timecode(self.start_entry.get())
            end = parse_timecode(self.end_entry.get())
            if end <= start:
                raise ValueError("Caption end time must be after the start time.")
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc))
            return
        text = self.caption_textbox.get("1.0", "end").strip()
        if not text:
            messagebox.showerror(APP_NAME, "Caption text cannot be empty.")
            return
        is_new_caption = self.selected_caption_index is None or self.selected_caption_index >= len(self.captions)
        if is_new_caption:
            segment = CaptionSegment(start=start, end=end, text=text)
            self.captions.append(segment)
            self.captions.sort(key=lambda item: item.start)
            self.selected_caption_index = self.captions.index(segment)
        else:
            self.captions[self.selected_caption_index] = CaptionSegment(start=start, end=end, text=text)
            self.captions.sort(key=lambda item: item.start)
            updated = CaptionSegment(start=start, end=end, text=text)
            self.selected_caption_index = next(
                (index for index, segment in enumerate(self.captions) if segment == updated),
                min(self.selected_caption_index, len(self.captions) - 1),
            )
        self._rebuild_caption_list()
        self._populate_caption_editor()
        self._refresh_source_preview()
        self._log("Created caption block." if is_new_caption else "Saved caption changes.")

    def _split_selected_caption(self) -> None:
        if self.selected_caption_index is None or self.selected_caption_index >= len(self.captions):
            return
        segment = self.captions[self.selected_caption_index]
        split_time = clamp(self.preview_time, segment.start + 0.05, segment.end - 0.05)
        if split_time <= segment.start or split_time >= segment.end:
            messagebox.showinfo(APP_NAME, "Move the preview time inside the caption block to split it.")
            return
        original_text = segment.text.strip() or "New caption"
        self.captions[self.selected_caption_index:self.selected_caption_index + 1] = [
            CaptionSegment(segment.start, split_time, original_text),
            CaptionSegment(split_time, segment.end, original_text),
        ]
        self.selected_caption_index += 1
        self._rebuild_caption_list()
        self._populate_caption_editor()
        self._refresh_source_preview()
        self._log(f"Split caption at {format_seconds(split_time)}.")

    def _delete_selected_caption(self) -> None:
        if self.selected_caption_index is None or self.selected_caption_index >= len(self.captions):
            return
        del self.captions[self.selected_caption_index]
        self.selected_caption_index = None if not self.captions else min(self.selected_caption_index, len(self.captions) - 1)
        self._rebuild_caption_list()
        self._populate_caption_editor()
        self._refresh_source_preview()
        self._log("Deleted caption block.")

    def _apply_style_preset(self, preset_name: str) -> None:
        preset = STYLE_PRESETS[preset_name]
        self.font_name_var.set(str(preset["font_name"]))
        self.font_size_var.set(int(preset["font_size"]))
        self.font_size_slider.set(int(preset["font_size"]))
        self.font_size_label.configure(text=str(int(preset["font_size"])))
        self.text_color_var.set(color_choice_name(str(preset["text_color"]), COLOR_OPTIONS))
        self.stroke_color_var.set(color_choice_name(str(preset["stroke_color"]), OUTLINE_COLOR_OPTIONS))
        self.outline_var.set(float(preset["outline"]))
        self.outline_slider.set(float(preset["outline"]))
        self.outline_label.configure(text=f"{float(preset['outline']):.1f}")
        self.background_var.set(bool(preset["background"]))
        self.bold_var.set(bool(preset["bold"]))
        self.italic_var.set(bool(preset["italic"]))
        self.underline_var.set(bool(preset["underline"]))
        self.caption_width_var.set(float(preset["width"]))
        self.caption_width_slider.set(float(preset["width"]))
        self.caption_width_label.configure(text=f"{int(round(float(preset['width']) * 100))}%")
        self.caption_height_var.set(float(preset["height"]))
        self.caption_height_slider.set(float(preset["height"]))
        self.caption_height_label.configure(text=f"{int(round(float(preset['height']) * 100))}%")
        self.placement_var.set(str(preset["placement"]))
        self.pos_x_var.set(float(preset["x"]))
        self.pos_y_var.set(float(preset["y"]))
        self.pos_x_slider.set(float(preset["x"]))
        self.pos_y_slider.set(float(preset["y"]))
        self._update_position_labels()
        self._toggle_position_controls()

    def _on_style_changed(self) -> None:
        self._apply_style_preset(self.style_preset_var.get())
        self._refresh_source_preview()

    def _on_placement_changed(self) -> None:
        self._toggle_position_controls()
        self._refresh_source_preview()

    def _toggle_position_controls(self) -> None:
        state = "normal" if self.placement_var.get() == "Free" else "disabled"
        self.pos_x_slider.configure(state=state)
        self.pos_y_slider.configure(state=state)

    def _on_font_size_changed(self, value: float) -> None:
        rounded = int(round(value))
        self.font_size_var.set(rounded)
        self.font_size_label.configure(text=str(rounded))
        self._refresh_source_preview()

    def _on_outline_changed(self, value: float) -> None:
        rounded = round(float(value), 1)
        self.outline_var.set(rounded)
        self.outline_label.configure(text=f"{rounded:.1f}")
        self._refresh_source_preview()

    def _on_caption_width_changed(self, value: float) -> None:
        self.caption_width_var.set(float(value))
        self.caption_width_label.configure(text=f"{int(round(float(value) * 100))}%")
        self._refresh_source_preview()

    def _on_caption_height_changed(self, value: float) -> None:
        self.caption_height_var.set(float(value))
        self.caption_height_label.configure(text=f"{int(round(float(value) * 100))}%")
        self._refresh_source_preview()

    def _on_position_changed(self, _value: float) -> None:
        self.pos_x_var.set(self.pos_x_slider.get())
        self.pos_y_var.set(self.pos_y_slider.get())
        self._update_position_labels()
        self._refresh_source_preview()

    def _update_position_labels(self) -> None:
        self.pos_x_label.configure(text=f"X {int(round(self.pos_x_slider.get() * 100))}%")
        self.pos_y_label.configure(text=f"Y {int(round(self.pos_y_slider.get() * 100))}%")

    def _choose_output_path(self) -> None:
        initial_name = self.output_path.name if self.output_path else "glidecaps_output.mp4"
        selected = filedialog.asksaveasfilename(
            title="Save Captioned Video",
            initialdir=str(self.output_dir),
            initialfile=initial_name,
            defaultextension=".mp4",
            filetypes=[("MP4 video", "*.mp4")],
        )
        if selected:
            self.output_path = Path(selected)
            self.output_label.configure(text=str(self.output_path))

    def _set_export_process(self, process: Optional[subprocess.Popen]) -> None:
        self.export_process = process

    def _abort_export(self) -> None:
        if not self.is_exporting:
            return
        self.export_cancel_event.set()
        process = self.export_process
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except Exception as exc:
                self._log(f"Could not terminate export immediately: {exc}")
        self.export_status_var.set("Stopping export...")
        self.stop_export_button.configure(state="disabled")
        self._log("Stop requested for the active export.")

    def _export_video(self) -> None:
        if self.video_path is None or self.video_info is None:
            messagebox.showinfo(APP_NAME, "Load a source video first.")
            return
        if not self.captions:
            messagebox.showinfo(APP_NAME, "Add or import at least one caption block before exporting.")
            return

        output_path = self.output_path or (self.output_dir / f"{self.video_path.stem}_captioned.mp4")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path = output_path
        self.output_label.configure(text=str(output_path))
        self.is_exporting = True
        self.export_cancel_event.clear()
        self._set_export_process(None)
        self._refresh_action_button_states()
        self.export_progress.set(0)
        self.export_status_var.set("Creating captioned video...")

        worker_args = (
            self.video_path,
            self.video_info,
            [CaptionSegment(item.start, item.end, item.text) for item in self.captions],
            output_path,
            self.font_name_var.get(),
            self.aspect_var.get(),
            self.frame_mode_var.get(),
            self.font_size_var.get(),
            self.placement_var.get(),
            self.pos_x_var.get(),
            self.pos_y_var.get(),
            self.caption_width_var.get(),
            self.caption_height_var.get(),
            color_choice_value(self.text_color_var.get(), COLOR_OPTIONS),
            color_choice_value(self.stroke_color_var.get(), OUTLINE_COLOR_OPTIONS),
            self.outline_var.get(),
            self.background_var.get(),
            "#000000",
            self.bold_var.get(),
            self.italic_var.get(),
            self.underline_var.get(),
        )
        self.export_thread = threading.Thread(target=self._run_export_worker, args=worker_args, daemon=True)
        self.export_thread.start()

    def _run_export_worker(
        self,
        video_path: Path,
        video_info: VideoInfo,
        captions: list[CaptionSegment],
        output_path: Path,
        font_name: str,
        aspect_label: str,
        frame_mode: str,
        font_size: int,
        placement: str,
        x_norm: float,
        y_norm: float,
        caption_width: float,
        caption_height: float,
        text_color: str,
        stroke_color: str,
        outline: float,
        background: bool,
        background_color: str,
        bold: bool,
        italic: bool,
        underline: bool,
    ) -> None:
        temp_dir: Optional[Path] = None
        command: Optional[list[str]] = None
        keep_temp_dir = False
        try:
            ffmpeg_path = resolve_binary("ffmpeg")
            temp_dir = Path(tempfile.mkdtemp(prefix="glidecaps-"))
            ass_path = temp_dir / "captions.ass"
            generate_ass_file(
                captions,
                ass_path,
                font_name,
                video_info.width,
                video_info.height,
                aspect_label,
                font_size,
                placement,
                x_norm,
                y_norm,
                caption_width,
                caption_height,
                text_color,
                stroke_color,
                outline,
                background,
                background_color,
                bold,
                italic,
                underline,
            )
            self._queue_log(f"Generated subtitle file: {ass_path}")
            command = build_export_command(video_path, output_path, ass_path, video_info, aspect_label, frame_mode, ffmpeg_path)
            self._queue_log("Running export command:")
            self._queue_log(" ".join(command))
            export_captioned_video(
                command,
                video_info.duration,
                self._queue_log,
                lambda ratio: self._queue_progress(ratio, "Creating captioned video..."),
                self.export_cancel_event,
                process_callback=self._set_export_process,
            )
            self._post_ui(lambda: self._complete_export(output_path))
        except ExportCancelledError:
            if output_path.exists():
                try:
                    output_path.unlink()
                except OSError as exc:
                    self._queue_log(f"Could not remove partial export: {exc}")
            self._post_ui(lambda cancelled_path=output_path: self._complete_cancelled_export(cancelled_path))
        except Exception as exc:
            details = traceback.format_exc()
            keep_temp_dir = temp_dir is not None
            debug_path = ""
            if temp_dir is not None:
                debug_path = str(temp_dir)
                try:
                    debug_lines = [f"Error: {exc}", "", details]
                    if command is not None:
                        debug_lines.extend(["", "Command:", " ".join(command)])
                    (temp_dir / "export-debug.txt").write_text("\n".join(debug_lines), encoding="utf-8")
                    self._queue_log(f"Kept export debug files at: {temp_dir}")
                except OSError as write_exc:
                    self._queue_log(f"Could not write export debug file: {write_exc}")
            self._post_ui(
                lambda error_text=str(exc), trace_text=details, path_text=debug_path: self._fail_export(
                    error_text,
                    trace_text,
                    path_text,
                )
            )
        finally:
            self._set_export_process(None)
            if temp_dir and temp_dir.exists() and not keep_temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)

    def _complete_export(self, output_path: Path) -> None:
        self.is_exporting = False
        self.export_cancel_event.clear()
        self._set_export_process(None)
        self._refresh_action_button_states()
        self.export_progress.set(1.0)
        self.export_status_var.set(f"Export complete: {output_path.name}")
        self._log(f"Export complete: {output_path}")
        messagebox.showinfo(APP_NAME, f"Captioned video saved to:\n{output_path}")

    def _complete_cancelled_export(self, output_path: Path) -> None:
        self.is_exporting = False
        self.export_cancel_event.clear()
        self._set_export_process(None)
        self._refresh_action_button_states()
        self.export_progress.set(0)
        self.export_status_var.set("Export cancelled.")
        self._log(f"Export cancelled by user. Partial output removed: {output_path}")

    def _fail_export(self, error_text: str, trace_text: str, debug_path: str = "") -> None:
        self.is_exporting = False
        self.export_cancel_event.clear()
        self._set_export_process(None)
        self._refresh_action_button_states()
        self.export_progress.set(0)
        self.export_status_var.set("Export failed. See console output.")
        self._log(trace_text)
        message = error_text
        if debug_path:
            message += f"\n\nDebug files kept at:\n{debug_path}"
        messagebox.showerror(APP_NAME, message)

    def _queue_progress(self, ratio: float, status_text: str) -> None:
        self._post_ui(lambda: self._set_progress(ratio, status_text))

    def _set_progress(self, ratio: float, status_text: str) -> None:
        self.export_progress.set(clamp(ratio, 0.0, 1.0))
        self.export_status_var.set(status_text)

    def _log(self, message: str) -> None:
        self.log_box.insert("end", message.rstrip() + "\n")
        self.log_box.see("end")

    def _queue_log(self, message: str) -> None:
        self._post_ui(lambda: self._log(message))

    def _post_ui(self, callback) -> None:
        self.ui_queue.put(callback)

    def _drain_ui_events(self) -> None:
        while True:
            try:
                callback = self.ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                callback()
            except Exception:
                self._log(traceback.format_exc())
        self.after(40, self._drain_ui_events)


def main() -> None:
    app = GlideCapsApp()
    app.mainloop()


if __name__ == "__main__":
    main()
