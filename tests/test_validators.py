from utils.validators import normalize_url, validate_url


def test_valid_youtube_urls():
    samples = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ&t=10",
        "youtube.com/watch?v=dQw4w9WgXcQ",
    ]
    for sample in samples:
        result = validate_url(sample)
        assert result.valid, sample
        assert result.is_youtube
        assert result.video_id == "dQw4w9WgXcQ"
        assert normalize_url(sample) == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def test_valid_generic_and_playlist_urls():
    assert validate_url("https://example.com/audio/sample.mp3").valid
    playlist = validate_url("https://www.youtube.com/playlist?list=PL1234567890abcdef")
    assert playlist.valid and playlist.is_youtube and not playlist.video_id


def test_invalid_urls():
    invalid = [
        "",
        "   ",
        "not a url",
        "ftp://example.com/file.mp3",
        "https://www.youtube.com/watch?v=short",
        "https://www.youtube.com/",
        "http://bad host/watch",
        "https://user:pass@example.com/a",
    ]
    for sample in invalid:
        result = validate_url(sample)
        assert not result.valid, sample
        assert result.reason


def test_validator_rejects_duplicate_normalized_forms():
    first = normalize_url("https://youtu.be/dQw4w9WgXcQ")
    second = normalize_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert first == second
