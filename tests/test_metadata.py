import pytest

from app import metadata


@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://open.spotify.com/track/abc", "spotify"),
        ("https://spotify.link/xyz", "spotify"),
        ("https://www.youtube.com/watch?v=abc", "youtube"),
        ("https://youtu.be/abc", "youtube"),
    ],
)
def test_detect_source(url, expected):
    assert metadata.detect_source(url) == expected


def test_detect_source_unknown_raises():
    with pytest.raises(ValueError):
        metadata.detect_source("https://example.com/song")


def test_fetch_metadata_parses_title_and_artist(monkeypatch):
    class FakeResp:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "title": "Nightcall by Kavinsky",
                "author_name": "Kavinsky",
                "thumbnail_url": "http://t/x.jpg",
            }

    monkeypatch.setattr(metadata.httpx, "get", lambda *a, **k: FakeResp())
    meta = metadata.fetch_metadata("https://open.spotify.com/track/abc")
    assert meta["source"] == "spotify"
    assert meta["title"] == "Nightcall by Kavinsky"
    assert meta["thumbnail"] == "http://t/x.jpg"
    assert meta["url"] == "https://open.spotify.com/track/abc"


def test_parse_timecode():
    from app.main import parse_timecode

    assert parse_timecode("1:32") == 92
    assert parse_timecode("0:05") == 5
    assert parse_timecode("45") == 45
    assert parse_timecode(" 2:00 ") == 120


def test_embed_url_spotify_and_youtube():
    assert metadata.embed_url(
        "spotify", "https://open.spotify.com/track/abc123"
    ) == "https://open.spotify.com/embed/track/abc123"
    assert metadata.embed_url(
        "youtube", "https://www.youtube.com/watch?v=xyz789"
    ) == "https://www.youtube.com/embed/xyz789"
    assert metadata.embed_url(
        "youtube", "https://youtu.be/short99"
    ) == "https://www.youtube.com/embed/short99"
