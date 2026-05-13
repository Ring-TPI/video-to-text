"""轉錄結果資料結構與抽象介面"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Segment:
    """單一語音段落"""
    start: float          # 開始時間（秒）
    end: float            # 結束時間（秒）
    text: str             # 轉錄文字
    speaker: str = ""     # 說話者標籤（例如 "SPEAKER_00"）


@dataclass
class TranscriptResult:
    """完整轉錄結果"""
    segments: list[Segment] = field(default_factory=list)
    language: str = ""
    duration: float = 0.0  # 音訊總時長（秒）

    @property
    def full_text(self) -> str:
        """取得不含時間戳的完整文字"""
        return "".join(seg.text for seg in self.segments)

    @property
    def has_speakers(self) -> bool:
        return any(seg.speaker for seg in self.segments)


class TranscriberBase(ABC):
    """轉錄器抽象介面"""

    @abstractmethod
    def transcribe(self, audio_path: str, language: str | None = None) -> TranscriptResult:
        """
        轉錄音訊檔案。

        Args:
            audio_path: 音訊檔案路徑（WAV 16kHz mono）
            language: 語言代碼（例如 "zh"），None 為自動偵測

        Returns:
            TranscriptResult 包含所有段落與中繼資料
        """
        ...
