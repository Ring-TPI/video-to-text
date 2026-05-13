"""預設設定與常數"""

from pathlib import Path

# 支援的輸入格式
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".wmv", ".mpg", ".mpeg", ".3gp"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".opus", ".aac", ".wma"}
SUPPORTED_EXTENSIONS = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS

# 支援的輸出格式
OUTPUT_FORMATS = {"txt", "srt", "pdf"}

# faster-whisper 預設值
DEFAULT_MODEL = "large-v3-turbo"
DEFAULT_LANGUAGE = "zh"
DEFAULT_COMPUTE_TYPE = "int8"
DEFAULT_BEAM_SIZE = 5

# 音訊抽取設定
AUDIO_SAMPLE_RATE = 16000
AUDIO_CHANNELS = 1

# 輸出目錄
DEFAULT_OUTPUT_DIR = Path("output")
