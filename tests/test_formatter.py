"""測試 formatter 模組"""
import pytest
from video_to_text.transcriber_base import Segment, TranscriptResult
from video_to_text.formatter import to_txt, to_srt


def make_result(segments, language="zh", duration=10.0):
    return TranscriptResult(segments=segments, language=language, duration=duration)


class TestToTxt:
    def test_empty(self):
        result = make_result([])
        assert to_txt(result) == "\n"

    def test_no_timestamps(self):
        result = make_result([Segment(0, 1, "大家好")])
        text = to_txt(result, timestamps=False)
        assert "大家好" in text
        assert "[" not in text

    def test_with_timestamps(self):
        result = make_result([Segment(0, 5, "大家好")])
        text = to_txt(result, timestamps=True)
        assert "[00:00:00]" in text
        assert "大家好" in text

    def test_speaker_label_shown_once_per_speaker(self):
        result = make_result([
            Segment(0, 2, "你好", speaker="SPEAKER_00"),
            Segment(2, 4, "再見", speaker="SPEAKER_00"),
            Segment(4, 6, "哈囉", speaker="SPEAKER_01"),
        ])
        text = to_txt(result)
        lines = [l for l in text.splitlines() if l.strip()]
        # First line for SPEAKER_00 should have the label
        assert "SPEAKER_00:" in lines[0]
        # Second consecutive line for same speaker should NOT re-print label
        assert "SPEAKER_00:" not in lines[1]
        # SPEAKER_01 line should have label
        assert "SPEAKER_01:" in lines[2]

    def test_no_speaker_labels_when_none(self):
        result = make_result([Segment(0, 1, "Hello"), Segment(1, 2, "World")])
        text = to_txt(result)
        assert "SPEAKER" not in text


class TestToSrt:
    def test_basic_srt_structure(self):
        result = make_result([Segment(0, 5, "Hello")])
        srt = to_srt(result)
        lines = srt.splitlines()
        assert lines[0] == "1"
        assert "-->" in lines[1]
        assert "Hello" in lines[2]

    def test_multiple_segments_numbered(self):
        result = make_result([
            Segment(0, 2, "First"),
            Segment(2, 4, "Second"),
        ])
        srt = to_srt(result)
        assert "1\n" in srt
        assert "2\n" in srt

    def test_srt_timestamp_format(self):
        result = make_result([Segment(3723.456, 3730.0, "Test")])
        srt = to_srt(result)
        assert "01:02:03,456" in srt

    def test_speaker_prefix_in_srt(self):
        result = make_result([Segment(0, 2, "Hi", speaker="SPEAKER_00")])
        srt = to_srt(result)
        assert "[SPEAKER_00]" in srt

    def test_no_speaker_prefix_when_none(self):
        result = make_result([Segment(0, 2, "Hi")])
        srt = to_srt(result)
        assert "[SPEAKER" not in srt
