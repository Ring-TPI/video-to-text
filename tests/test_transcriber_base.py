"""測試 transcriber_base 資料結構"""
import pytest
from video_to_text.transcriber_base import Segment, TranscriptResult


class TestSegment:
    def test_basic_creation(self):
        seg = Segment(start=0.0, end=5.0, text="Hello")
        assert seg.start == 0.0
        assert seg.end == 5.0
        assert seg.text == "Hello"
        assert seg.speaker == ""

    def test_with_speaker(self):
        seg = Segment(start=1.0, end=3.0, text="Hi", speaker="SPEAKER_00")
        assert seg.speaker == "SPEAKER_00"


class TestTranscriptResult:
    def test_empty_result(self):
        result = TranscriptResult()
        assert result.segments == []
        assert result.language == ""
        assert result.duration == 0.0
        assert result.full_text == ""
        assert result.has_speakers is False

    def test_full_text(self):
        result = TranscriptResult(segments=[
            Segment(0, 1, "Hello "),
            Segment(1, 2, "world"),
        ])
        assert result.full_text == "Hello world"

    def test_has_speakers_true(self):
        result = TranscriptResult(segments=[
            Segment(0, 1, "Hi", speaker="SPEAKER_00"),
        ])
        assert result.has_speakers is True

    def test_has_speakers_false_when_no_labels(self):
        result = TranscriptResult(segments=[
            Segment(0, 1, "Hi"),
        ])
        assert result.has_speakers is False

    def test_has_speakers_partial(self):
        result = TranscriptResult(segments=[
            Segment(0, 1, "Hi", speaker="SPEAKER_00"),
            Segment(1, 2, "Bye"),
        ])
        assert result.has_speakers is True
