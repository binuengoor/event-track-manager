"""Gallery cache headers and the hero GIF to MP4 conversion (conversion tests need ffmpeg)."""
import os
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services import hero_video

PNG = b"\x89PNG\r\n\x1a\n" + b"test image bytes"
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")


@pytest.fixture
def admin():
    client = TestClient(app)
    client.headers.update({"X-Admin-PIN": settings.admin_pin})
    return client


def make_tiny_gif(path):
    """A 0.4 second, 64 by 64 animated GIF made by ffmpeg, so the fixture is a real GIF."""
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=0xC0392B:s=64x64:d=0.4", "-r", "5", str(path)],
                   check=True, timeout=60)
    with open(path, "rb") as handle:
        assert handle.read(6) in (b"GIF87a", b"GIF89a")
    return str(path)


def test_gallery_file_is_served_with_public_cache_header(admin):
    upload = admin.post("/api/admin/gallery", files={"file": ("cache.png", PNG, "image/png")})
    assert upload.status_code == 200, upload.text
    response = TestClient(app).get(upload.json()["url"])
    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=86400"
    assert "etag" in response.headers or "last-modified" in response.headers
    # The admin gallery API stays private and needs the PIN.
    assert TestClient(app).get("/api/admin/gallery").status_code == 401


@needs_ffmpeg
def test_gif_converts_once_to_mp4_and_still(tmp_path):
    gif = make_tiny_gif(tmp_path / "poster-tiny.gif")
    assert hero_video.ensure_hero_video(gif) is True
    video, still = hero_video._derived_paths(gif)
    with open(video, "rb") as handle:
        assert handle.read(8)[4:8] == b"ftyp"
    with open(still, "rb") as handle:
        assert handle.read(3) == b"\xff\xd8\xff"
    # A second call reuses the cached files instead of encoding again.
    before = os.path.getmtime(video)
    assert hero_video.ensure_hero_video(gif) is True
    assert os.path.getmtime(video) == before
    # No temporary files are left behind.
    assert not [name for name in os.listdir(tmp_path) if name.startswith(".")]


def test_conversion_is_skipped_without_ffmpeg(tmp_path, monkeypatch):
    gif = tmp_path / "poster-noffmpeg.gif"
    gif.write_bytes(b"GIF89a" + b"\x00" * 40)
    monkeypatch.setattr(hero_video, "ffmpeg_available", lambda: False)
    assert hero_video.ensure_hero_video(str(gif)) is False
    video, still = hero_video._derived_paths(str(gif))
    assert not os.path.exists(video) and not os.path.exists(still)


@needs_ffmpeg
def test_gif_poster_upload_exposes_mp4_and_still_urls(admin, tmp_path):
    data = open(make_tiny_gif(tmp_path / "hero.gif"), "rb").read()
    upload = admin.post("/api/admin/poster", files={"file": ("hero.gif", data, "image/gif")})
    assert upload.status_code == 200, upload.text
    gif_url = upload.json()["url"]
    info = TestClient(app).get("/api/event-info").json()
    assert info["poster_url"] == gif_url
    assert info["poster_video_url"] == gif_url[:-4] + ".hero.mp4"
    assert info["poster_still_url"] == gif_url[:-4] + ".hero.jpg"
    video = TestClient(app).get(info["poster_video_url"])
    assert video.status_code == 200
    assert video.headers["content-type"].startswith("video/mp4")
    assert video.headers["cache-control"] == "public, max-age=86400"
    assert TestClient(app).get(info["poster_still_url"]).status_code == 200
