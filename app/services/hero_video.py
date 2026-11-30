"""Animated GIF posters: convert once to a small looping MP4 plus a still JPG, cached next to the original.

The original GIF stays in place and is the fallback. The derived files are <name>.hero.mp4 and
<name>.hero.jpg in the same folder, so the existing poster routes serve them. Without ffmpeg the GIF
is served unchanged."""
import logging
import os
import shutil
import subprocess
import threading
from typing import Dict, Optional
from urllib.parse import unquote

from app.config import settings

logger = logging.getLogger("hero-video")

VIDEO_SUFFIX = ".hero.mp4"
STILL_SUFFIX = ".hero.jpg"
DERIVED_SUFFIXES = (VIDEO_SUFFIX, STILL_SUFFIX)
CONVERT_TIMEOUT_S = 300
BLOCKED_TOP_LEVEL = {"tracks", "incoming", "backups", "cache", "db", "secrets"}
# Even dimensions for yuv420p; the size of the frame is kept.
SCALE = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
FFMPEG_BASE = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]

_convert_lock = threading.Lock()
_in_flight: set = set()
_in_flight_lock = threading.Lock()


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _derived_paths(gif_path: str):
    base = gif_path[: -len(".gif")]
    return base + VIDEO_SUFFIX, base + STILL_SUFFIX


def _is_fresh(derived: str, gif_path: str) -> bool:
    return os.path.isfile(derived) and os.path.getmtime(derived) >= os.path.getmtime(gif_path)


def local_gif_for_url(url: str) -> Optional[str]:
    """Map a public poster URL (/event-media/<name> or /data/<path>) to its .gif file on disk."""
    if not isinstance(url, str) or not url.lower().endswith(".gif"):
        return None
    if url.startswith("/event-media/"):
        root, rel = settings.storage.event_dir, url[len("/event-media/"):]
        if "/" in rel:
            return None
    elif url.startswith("/data/"):
        root, rel = os.getenv("DATA_DIR") or settings.storage.event_dir, url[len("/data/"):]
    else:
        return None
    rel = unquote(rel).replace("\\", "/")
    parts = rel.split("/")
    if (not rel or any(part in ("", ".", "..") or part.startswith(".") for part in parts)
            or parts[0].lower() in BLOCKED_TOP_LEVEL):
        return None
    root = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root, rel))
    if os.path.commonpath((root, full)) != root or not os.path.isfile(full):
        return None
    return full


def hero_media_urls(poster_url: Optional[str]) -> Dict[str, str]:
    """Return the MP4 and still URLs when they exist. Otherwise start a one-off background conversion."""
    gif = local_gif_for_url(poster_url or "")
    if not gif or not ffmpeg_available():
        return {}
    video, still = _derived_paths(gif)
    if _is_fresh(video, gif) and _is_fresh(still, gif):
        base = poster_url[: -len(".gif")]
        return {"poster_video_url": base + VIDEO_SUFFIX, "poster_still_url": base + STILL_SUFFIX}
    _start_background_conversion(gif)
    return {}


def _start_background_conversion(gif_path: str) -> None:
    with _in_flight_lock:
        if gif_path in _in_flight:
            return
        _in_flight.add(gif_path)

    def run():
        try:
            ensure_hero_video(gif_path)
        finally:
            with _in_flight_lock:
                _in_flight.discard(gif_path)

    threading.Thread(target=run, name="hero-video", daemon=True).start()


def _run_ffmpeg(args) -> None:
    subprocess.run(FFMPEG_BASE + args, check=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=CONVERT_TIMEOUT_S)


def ensure_hero_video(gif_path: str) -> bool:
    """Create <name>.hero.mp4 and <name>.hero.jpg next to a GIF. Returns True when both exist and are current."""
    if not gif_path.lower().endswith(".gif") or not os.path.isfile(gif_path):
        return False
    if not ffmpeg_available():
        logger.warning("ffmpeg not found; serving %s as a GIF", os.path.basename(gif_path))
        return False
    video, still = _derived_paths(gif_path)
    if _is_fresh(video, gif_path) and _is_fresh(still, gif_path):
        return True
    directory, name = os.path.split(gif_path)
    stem = name[: -len(".gif")]
    tmp_video = os.path.join(directory, f".{stem}.converting.mp4")
    tmp_still = os.path.join(directory, f".{stem}.converting.jpg")
    with _convert_lock:
        if _is_fresh(video, gif_path) and _is_fresh(still, gif_path):
            return True
        try:
            _run_ffmpeg(["-i", gif_path, "-an", "-vf", SCALE, "-c:v", "libx264", "-preset", "medium",
                         "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-f", "mp4", tmp_video])
            _run_ffmpeg(["-i", gif_path, "-frames:v", "1", "-vf", SCALE, "-q:v", "3", tmp_still])
            os.replace(tmp_video, video)
            os.replace(tmp_still, still)
            logger.info("Converted hero GIF %s to MP4 and still", name)
            return True
        except (subprocess.SubprocessError, OSError) as error:
            logger.warning("Hero GIF conversion failed for %s: %s", name, error)
            return False
        finally:
            for tmp in (tmp_video, tmp_still):
                if os.path.exists(tmp):
                    os.remove(tmp)
