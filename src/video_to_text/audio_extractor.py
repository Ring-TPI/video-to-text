"""音訊抽取模組：從影片中抽取音訊，或將音訊轉換為統一格式"""

import tempfile
from pathlib import Path

import ffmpeg

from .config import AUDIO_SAMPLE_RATE, AUDIO_CHANNELS
from .utils import is_video


def extract_audio(input_path: str, output_path: str | None = None) -> str:
    """
    從影片抽取音訊，或將音訊轉換為 WAV 16kHz mono。

    Args:
        input_path: 輸入的影片或音訊檔案路徑
        output_path: 輸出的 WAV 檔案路徑。若為 None，自動產生暫存檔。

    Returns:
        輸出的 WAV 檔案路徑
    """
    src = Path(input_path)
    if not src.exists():
        raise FileNotFoundError(f"找不到檔案：{input_path}")

    if output_path is None:
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        output_path = tmp.name
        tmp.close()

    stream = ffmpeg.input(str(src))

    if is_video(src):
        stream = stream.audio

    stream = stream.output(
        output_path,
        ar=AUDIO_SAMPLE_RATE,
        ac=AUDIO_CHANNELS,
        acodec="pcm_s16le",
        format="wav",
    )

    stream.overwrite_output().run(quiet=True)

    return output_path
