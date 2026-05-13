"""測試 utils 模組的純函式"""
from pathlib import Path
import pytest

from video_to_text.utils import is_video, is_audio, is_supported, format_timestamp, format_srt_time


class TestFileTypeChecks:
    def test_video_extensions(self):
        for ext in [".mp4", ".mkv", ".webm", ".avi", ".mov"]:
            assert is_video(Path(f"file{ext}")), f"{ext} should be video"

    def test_audio_extensions(self):
        for ext in [".mp3", ".wav", ".m4a", ".flac", ".ogg"]:
            assert is_audio(Path(f"file{ext}")), f"{ext} should be audio"

    def test_video_is_not_audio(self):
        assert not is_audio(Path("file.mp4"))

    def test_audio_is_not_video(self):
        assert not is_video(Path("file.mp3"))

    def test_supported_includes_video_and_audio(self):
        assert is_supported(Path("file.mp4"))
        assert is_supported(Path("file.wav"))

    def test_unsupported_extension(self):
        assert not is_supported(Path("file.txt"))
        assert not is_supported(Path("file.pdf"))
        assert not is_supported(Path("file.doc"))

    def test_case_insensitive(self):
        assert is_video(Path("file.MP4"))
        assert is_audio(Path("FILE.WAV"))


class TestFormatTimestamp:
    def test_zero(self):
        assert format_timestamp(0) == "00:00:00"

    def test_one_hour(self):
        assert format_timestamp(3600) == "01:00:00"

    def test_mixed(self):
        assert format_timestamp(3661) == "01:01:01"

    def test_seconds_only(self):
        assert format_timestamp(45) == "00:00:45"

    def test_truncates_subseconds(self):
        assert format_timestamp(1.9) == "00:00:01"


class TestFormatSrtTime:
    def test_zero(self):
        assert format_srt_time(0) == "00:00:00,000"

    def test_with_milliseconds(self):
        assert format_srt_time(1.5) == "00:00:01,500"

    def test_one_hour(self):
        assert format_srt_time(3600) == "01:00:00,000"

    def test_complex(self):
        assert format_srt_time(3723.456) == "01:02:03,456"
