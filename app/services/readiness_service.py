"""'Is this event ready?' checks shown to the admin. Each check says what is wrong and how to fix it."""
import os
import re
import shutil
import logging
from typing import Dict, Any, List

from app.config import settings, get_setting
from app.features import feature_enabled
from app.services.db_service import db_service
from app.services.track_store import track_store
from app.services.downloader_client import downloader_client
from app.repositories.audit_repo import BACKUP_FAILED

logger = logging.getLogger("readiness")

OK, WARN, ERROR, INFO = "ok", "warn", "error", "info"
DISK_WARN_GB, DISK_ERROR_GB = 2, 1   # spec 6.8
_PLACEHOLDER_TITLES = {"tbd", "song to be selected", "song to be announced", "to be announced", "tba"}
_SONG_N_RE = re.compile(r"^song\s*\d+$", re.I)
_VERSION_SIZE_RE = re.compile(r"^v(\d+)-\d+$")  # track_version written by event_service.file_version: v<size>-<mtime>


def expected_track_size(perf: Dict[str, Any]):
    """Size in bytes recorded when the track was stored, or None when not known."""
    m = _VERSION_SIZE_RE.match(str(perf.get("track_version") or ""))
    return int(m.group(1)) if m else None


def placeholder_song(title: Any) -> bool:
    t = str(title or "").strip().lower()
    return not t or t in _PLACEHOLDER_TITLES or bool(_SONG_N_RE.match(t)) or "test" in t


def is_test_performer(name: Any) -> bool:
    n = str(name or "").strip().lower()
    return n.startswith("zztest") or "test" in n


def _act_label(p: Dict[str, Any]) -> str:
    return f"#{p.get('sequence_order') or p.get('entry_id')} {p.get('performer_name') or '(no name)'}"


def _check(cid: str, label: str, status: str, detail: str, fix: str = "") -> Dict[str, Any]:
    return {"id": cid, "label": label, "status": status, "detail": detail, "fix": fix}


class ReadinessService:
    async def run(self) -> Dict[str, Any]:
        checks: List[Dict[str, Any]] = []
        checks.append(self._pin())
        checks.append(self._storage())
        checks.append(self._disk())
        checks.append(self._db_integrity())
        checks.append(self._ffmpeg())
        checks.append(self._ffprobe())
        checks.append(await self._downloader())
        checks.extend(self._acts())
        if feature_enabled("stage_performances_enabled"):
            perfs = db_service.get_all_performances()
            if perfs:
                checks.append(self._publish_check(perfs))
        checks.append(self._track_files())
        checks.append(self._backup())
        checks.append(self._incoming())
        checks.append(self._wizard())
        counts = {s: sum(1 for c in checks if c["status"] == s) for s in (OK, WARN, ERROR, INFO)}
        overall = ERROR if counts[ERROR] else (WARN if counts[WARN] else OK)
        return {"overall": overall, "counts": counts, "checks": checks}

    # ------------------------------------------------------------------ individual checks
    def _pin(self):
        if settings.admin_pin == "2026":
            return _check("pin", "Admin PIN", WARN, "The Admin PIN is still the default.",
                          "Set ADMIN_PIN in .env and restart.")
        return _check("pin", "Admin PIN", OK, "Custom Admin PIN set.")

    def _storage(self):
        probe = os.path.join(settings.storage.event_dir, f".write_test_{os.getpid()}")
        try:
            with open(probe, "w") as f:
                f.write("ok")
            os.remove(probe)
            return _check("storage", "Event folder", OK, f"Writable: {settings.storage.event_dir}")
        except OSError as ex:
            return _check("storage", "Event folder", ERROR, f"Cannot write to {settings.storage.event_dir}: {ex}",
                          "Fix permissions on the mapped folder (Linux: chown -R 1000:1000 events).")

    def _disk(self):
        try:
            free_gb = shutil.disk_usage(settings.storage.event_dir).free / (1024 ** 3)
        except OSError:
            return _check("disk", "Free disk space", WARN, "Could not read disk usage.")
        if free_gb < DISK_ERROR_GB:
            return _check("disk", "Free disk space", ERROR, f"Only {free_gb:.1f} GB free.", "Free space before accepting uploads.")
        if free_gb < DISK_WARN_GB:
            return _check("disk", "Free disk space", WARN, f"{free_gb:.1f} GB free.", "Video tracks can be large; free more space if you expect many.")
        return _check("disk", "Free disk space", OK, f"{free_gb:.0f} GB free.")

    @staticmethod
    def _quick_check_rows() -> List[str]:
        """Rows returned by PRAGMA quick_check; a healthy database returns just 'ok'."""
        with db_service.performance_repo.get_connection() as conn:
            return [str(r[0]) for r in conn.execute("PRAGMA quick_check").fetchall()]

    def _db_integrity(self):
        try:
            rows = self._quick_check_rows()
        except Exception as ex:
            return _check("db_integrity", "Database integrity", ERROR, f"Could not run the database check: {ex}",
                          "Restore the latest snapshot from backups/.")
        if rows == ["ok"]:
            return _check("db_integrity", "Database integrity", OK, "SQLite quick check passed.")
        return _check("db_integrity", "Database integrity", ERROR, "SQLite reports damage: " + "; ".join(rows[:3]),
                      "Restore the latest snapshot from backups/ (Backup & Sync).")

    def _track_files(self):
        """Every track the database says exists must exist in tracks/, at the size it was stored with."""
        missing, wrong_size = [], []
        for p in db_service.get_all_performances():
            if not (p.get("track_file") or p.get("track_version")):
                continue
            path = track_store.find(p["entry_id"])
            if not path:
                missing.append(p["entry_id"])
                continue
            expected = expected_track_size(p)
            try:
                if expected is not None and os.path.getsize(path) != expected:
                    wrong_size.append(p["entry_id"])
            except OSError:
                missing.append(p["entry_id"])

        def names(ids):
            return ", ".join(ids[:5]) + ("..." if len(ids) > 5 else "")

        problems = []
        if missing:
            problems.append(f"{len(missing)} act(s) list a track that is not in the tracks/ folder: {names(missing)}")
        if wrong_size:
            problems.append(f"{len(wrong_size)} act(s) have a track whose size differs from when it was stored "
                            f"(possibly truncated or replaced): {names(wrong_size)}")
        if problems:
            return _check("track_files", "Track files on disk", ERROR, "; ".join(problems),
                          "Upload the track again, or copy the file back into tracks/ (or incoming/) with the entry id in its name.")
        return _check("track_files", "Track files on disk", OK, "Every listed track is on disk.")

    def _ffmpeg(self):
        if shutil.which("ffmpeg"):
            return _check("ffmpeg", "Audio/video conversion (ffmpeg)", OK, "Installed.")
        return _check("ffmpeg", "Audio/video conversion (ffmpeg)", ERROR, "ffmpeg not found, uploads cannot be converted.", "Use the Docker image, or install ffmpeg.")

    def _ffprobe(self):
        if shutil.which("ffprobe"):
            return _check("ffprobe", "Track validation (ffprobe)", OK, "Installed.")
        return _check("ffprobe", "Track validation (ffprobe)", ERROR, "ffprobe not found, uploaded tracks cannot be checked for playability.",
                      "Use the Docker image, or install ffmpeg (it includes ffprobe).")

    async def _downloader(self):
        try:
            status = await downloader_client.check_health()
        except Exception as ex:
            status = {"status": "unavailable", "error": str(ex)}
        if status.get("status") == "healthy":
            version = status.get("ytdlp_version")
            return _check("downloader", "YouTube link extractor", OK,
                          "Reachable" + (f", yt-dlp {version} (updates itself daily)." if version else ".")
                          + ("" if status.get("cookies_mounted") else " No cookies file (optional, helps with YouTube bot checks)."))
        return _check("downloader", "YouTube link extractor", WARN, "Not reachable. Pasting YouTube links will fail; file uploads still work.",
                      "Start the downloader container: docker compose up -d downloader")

    def _acts(self):
        perfs = db_service.get_all_performances()
        out = []
        stage_on = feature_enabled("stage_performances_enabled")
        if not stage_on:
            return [_check("acts", "Performances", INFO, "Stage performances are off for this event type.")]
        if not perfs:
            return [_check("acts", "Performances", INFO, "No performances registered yet.", "Share the sign-up page: /signup")]
        no_song = [p for p in perfs if p.get("is_song_name_missing")]
        out.append(_check("songs", "Song titles", WARN if no_song else OK,
                          f"{len(no_song)} act(s) have no song title yet: " + ", ".join(p["performer_name"] for p in no_song[:5]) + ("..." if len(no_song) > 5 else "")
                          if no_song else "Every act has a song title.",
                          "Ask them to fill it in on the Performer Hub." if no_song else ""))
        if feature_enabled("track_upload_enabled"):
            needs = [p for p in perfs if p.get("track_status") not in ("Uploaded", "Acoustic") and not p.get("track_version")]
            out.append(_check("tracks", "Backing tracks", WARN if needs else OK,
                              f"{len(needs)} of {len(perfs)} act(s) still need a track: " + ", ".join(p["performer_name"] for p in needs[:5]) + ("..." if len(needs) > 5 else "")
                              if needs else f"All {len(perfs)} acts have a track or are live/acoustic.",
                              "Performers upload on the Performer Hub, or drop files named with the entry id (e.g. PK-004_song.mp3) into the incoming/ folder." if needs else ""))
        return out

    @staticmethod
    def _publish_check(perfs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Before the line-up goes public: placeholder songs, test names and acts with no backing track."""
        problems = []
        for p in sorted(perfs, key=lambda x: (x.get("sequence_order") is None, x.get("sequence_order") or 0, x.get("entry_id") or "")):
            why = []
            if placeholder_song(p.get("song_title")):
                why.append(f"placeholder song \"{(p.get('song_title') or '').strip() or 'empty'}\"")
            if is_test_performer(p.get("performer_name")):
                why.append("test performer name")
            has_track = p.get("track_status") in ("Uploaded", "Acoustic") or p.get("track_version")
            if not has_track:
                why.append("no backing track")
            if why:
                problems.append(f"{_act_label(p)}: " + ", ".join(why))
        if not problems:
            return _check("publish", "Publish check", OK, "No placeholder songs, test names or missing tracks in the line-up.")
        return _check("publish", "Publish check", WARN,
                      f"{len(problems)} act(s) need attention before the line-up goes public: " + "; ".join(problems[:8]) + ("..." if len(problems) > 8 else ""),
                      "Open Lineup and fix or delete these acts.")

    def _backup(self):
        if not bool(get_setting("backup_enabled", settings.backup.enabled)):
            return _check("backup", "Exports and snapshots", WARN, "Automatic export is turned off.", "Turn it on in Backup & Sync.")
        last = db_service.get_last_backup_info()
        if not last:
            return _check("backup", "Exports and snapshots", INFO, "No export yet. One is written a few seconds after the first change.")
        if last.get("status") in (BACKUP_FAILED, "error"):
            return _check("backup", "Exports and snapshots", ERROR, f"Last export failed: {last.get('error_msg') or 'unknown error'}", "Check disk space and folder permissions.")
        return _check("backup", "Exports and snapshots", OK, f"Last export: {last.get('completed_at') or last.get('triggered_at')}")

    def _incoming(self):
        try:
            waiting = [n for n in os.listdir(track_store.incoming_dir) if not n.startswith(".") and not n.endswith(".part")]
        except OSError:
            waiting = []
        if waiting:
            return _check("incoming", "Dropped-in files", WARN, f"{len(waiting)} file(s) in incoming/ are not attached to an act: " + ", ".join(waiting[:4]),
                          "Rename them to include the entry id, e.g. PK-004_song.mp3 (see the Participants tab).")
        return _check("incoming", "Dropped-in files", OK, "Nothing waiting in incoming/.")

    def _wizard(self):
        if bool(get_setting("setup_completed", False)):
            return _check("wizard", "Event setup", OK, "Setup wizard completed.")
        return _check("wizard", "Event setup", INFO, "The setup wizard has not been run.", "Features & Presets -> Run setup wizard.")


readiness_service = ReadinessService()
