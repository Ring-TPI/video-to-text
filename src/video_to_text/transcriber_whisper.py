"""faster-whisper 轉錄 + pyannote-audio 說話者辨識"""

import os

from faster_whisper import WhisperModel
from pyannote.audio import Pipeline as DiarizationPipeline
from tqdm import tqdm

from .config import DEFAULT_MODEL, DEFAULT_COMPUTE_TYPE, DEFAULT_BEAM_SIZE
from .transcriber_base import TranscriberBase, TranscriptResult, Segment


class WhisperTranscriber(TranscriberBase):
    """使用 faster-whisper 做語音轉文字，可選搭配 pyannote-audio 說話者辨識"""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        compute_type: str = DEFAULT_COMPUTE_TYPE,
        device: str = "cpu",
        enable_diarization: bool = False,
        hf_token: str | None = None,
        num_speakers: int | None = None,
        min_speakers: int | None = None,
        max_speakers: int | None = None,
    ):
        """
        Args:
            model_name: Whisper 模型名稱（tiny/base/small/medium/large-v3/large-v3-turbo）
            compute_type: 計算精度（int8/float16/float32）
            device: 裝置（cpu/cuda）
            enable_diarization: 是否啟用說話者辨識
            hf_token: Hugging Face token（說話者辨識需要）
            num_speakers: 指定說話者人數（精確值）
            min_speakers: 最少說話者人數
            max_speakers: 最多說話者人數
        """
        self.model_name = model_name
        self.compute_type = compute_type
        self.device = device
        self.enable_diarization = enable_diarization
        self.num_speakers = num_speakers
        self.min_speakers = min_speakers
        self.max_speakers = max_speakers

        print(f"載入 Whisper 模型：{model_name} ({compute_type})...")
        self.model = WhisperModel(model_name, device=device, compute_type=compute_type)

        self.diarization_pipeline = None
        if enable_diarization:
            token = hf_token or os.environ.get("HF_TOKEN")
            if not token:
                raise ValueError(
                    "說話者辨識需要 Hugging Face token。"
                    "請設定 HF_TOKEN 環境變數或透過 --hf-token 傳入。"
                    "取得方式：https://huggingface.co/settings/tokens"
                )
            print("載入 pyannote 說話者辨識模型...")
            self.diarization_pipeline = DiarizationPipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=token,
            )

    def transcribe(self, audio_path: str, language: str | None = None, progress_cb=None) -> TranscriptResult:
        """
        轉錄音訊並可選進行說話者辨識。

        流程：
        1. faster-whisper 產生帶時間戳的文字段落
        2. （可選）pyannote-audio 產生說話者時間區段
        3. 將兩者對齊：每個文字段落指派對應的說話者
        """
        # Step 1: Whisper 轉錄
        whisper_segments = self._transcribe_whisper(audio_path, language, progress_cb)

        # Step 2: 說話者辨識（如果啟用）
        speaker_map = {}
        if self.diarization_pipeline is not None:
            speaker_map = self._diarize(audio_path)

        # Step 3: 組合結果
        result = TranscriptResult(language=language or "")
        for seg in whisper_segments:
            speaker = ""
            if speaker_map:
                speaker = self._find_speaker(seg["start"], seg["end"], speaker_map)
            result.segments.append(Segment(
                start=seg["start"],
                end=seg["end"],
                text=seg["text"],
                speaker=speaker,
            ))

        # 用最後一個段落的 end 作為總時長
        if result.segments:
            result.duration = result.segments[-1].end

        return result

    def _transcribe_whisper(self, audio_path: str, language: str | None, progress_cb=None) -> list[dict]:
        """執行 faster-whisper 轉錄，回傳段落清單"""
        segments_iter, info = self.model.transcribe(
            audio_path,
            language=language,
            beam_size=DEFAULT_BEAM_SIZE,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )

        if not language:
            print(f"偵測到語言：{info.language}（機率 {info.language_probability:.1%}）")

        segments = []
        print("轉錄中...")
        for i, seg in enumerate(tqdm(segments_iter, desc="Whisper", unit="段"), 1):
            segments.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
            })
            if progress_cb and i % 10 == 0:
                progress_cb(i, seg.end)

        return segments

    def _diarize(self, audio_path: str) -> dict[tuple[float, float], str]:
        """
        執行 pyannote-audio 說話者辨識。

        Returns:
            dict 映射 (start, end) -> speaker_label
        """
        print("說話者辨識中...")
        diarization_params = {}
        if self.num_speakers is not None:
            diarization_params["num_speakers"] = self.num_speakers
        if self.min_speakers is not None:
            diarization_params["min_speakers"] = self.min_speakers
        if self.max_speakers is not None:
            diarization_params["max_speakers"] = self.max_speakers

        diarization = self.diarization_pipeline(audio_path, **diarization_params)

        speaker_map = {}
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            speaker_map[(turn.start, turn.end)] = speaker

        return speaker_map

    def _find_speaker(
        self,
        seg_start: float,
        seg_end: float,
        speaker_map: dict[tuple[float, float], str],
    ) -> str:
        """
        找出與 Whisper 段落重疊最多的說話者。

        計算每個 diarization turn 與 whisper segment 的重疊時間，
        取重疊最多的說話者。
        """
        best_speaker = ""
        best_overlap = 0.0

        for (turn_start, turn_end), speaker in speaker_map.items():
            overlap_start = max(seg_start, turn_start)
            overlap_end = min(seg_end, turn_end)
            overlap = max(0.0, overlap_end - overlap_start)

            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = speaker

        return best_speaker
