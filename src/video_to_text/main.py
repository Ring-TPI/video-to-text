"""CLI 入口：影片/音檔轉文字稿"""

import argparse
import os
import sys
import tempfile
from pathlib import Path

from .config import (
    DEFAULT_MODEL,
    DEFAULT_LANGUAGE,
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_OUTPUT_DIR,
    OUTPUT_FORMATS,
)
from .utils import is_supported, get_duration, format_timestamp
from .audio_extractor import extract_audio
from .transcriber_whisper import WhisperTranscriber
from .formatter import save_output


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="vtt",
        description="將螢幕錄影或音檔轉成文字稿，支援說話者辨識",
    )

    # 輸入
    p.add_argument(
        "input",
        nargs="+",
        help="輸入的影片或音檔路徑（支援多個檔案或目錄）",
    )

    # 輸出
    p.add_argument(
        "-o", "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help=f"輸出目錄（預設：{DEFAULT_OUTPUT_DIR}）",
    )
    p.add_argument(
        "-f", "--format",
        choices=sorted(OUTPUT_FORMATS),
        default="txt",
        help="輸出格式（預設：txt）",
    )
    p.add_argument(
        "--no-timestamps",
        action="store_true",
        help="輸出不含時間戳",
    )

    # Whisper 模型
    p.add_argument(
        "-m", "--model",
        default=DEFAULT_MODEL,
        help=f"Whisper 模型（預設：{DEFAULT_MODEL}）",
    )
    p.add_argument(
        "-l", "--language",
        default=DEFAULT_LANGUAGE,
        help=f"語言代碼，auto 為自動偵測（預設：{DEFAULT_LANGUAGE}）",
    )
    p.add_argument(
        "--compute-type",
        default=DEFAULT_COMPUTE_TYPE,
        choices=["int8", "float16", "float32"],
        help=f"計算精度（預設：{DEFAULT_COMPUTE_TYPE}）",
    )
    p.add_argument(
        "--device",
        default="cpu",
        choices=["cpu", "cuda"],
        help="裝置（預設：cpu）",
    )

    # 說話者辨識
    p.add_argument(
        "-d", "--diarize",
        action="store_true",
        help="啟用說話者辨識（需要 HF_TOKEN）",
    )
    p.add_argument(
        "--hf-token",
        default=None,
        help="Hugging Face token（也可用 HF_TOKEN 環境變數）",
    )
    p.add_argument(
        "--num-speakers",
        type=int,
        default=None,
        help="指定說話者人數（精確值）",
    )
    p.add_argument(
        "--min-speakers",
        type=int,
        default=None,
        help="最少說話者人數",
    )
    p.add_argument(
        "--max-speakers",
        type=int,
        default=None,
        help="最多說話者人數",
    )

    return p


def collect_files(inputs: list[str]) -> list[Path]:
    """收集所有輸入檔案，支援目錄遞迴"""
    files = []
    for item in inputs:
        p = Path(item)
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and is_supported(f):
                    files.append(f)
        elif p.is_file():
            if not is_supported(p):
                print(f"跳過不支援的格式：{p}")
                continue
            files.append(p)
        else:
            print(f"找不到：{p}")
    return files


def process_file(
    file_path: Path,
    transcriber: WhisperTranscriber,
    output_dir: str,
    fmt: str,
    language: str | None,
    timestamps: bool,
) -> str | None:
    """處理單一檔案，回傳輸出路徑"""
    print(f"\n{'='*60}")
    print(f"處理：{file_path.name}")
    print(f"{'='*60}")

    try:
        duration = get_duration(str(file_path))
        print(f"時長：{format_timestamp(duration)}")
    except Exception:
        print("無法取得時長，繼續處理...")

    # 抽取音訊
    wav_path = None
    try:
        print("抽取/轉換音訊中...")
        wav_path = extract_audio(str(file_path))

        # 轉錄
        lang = language if language != "auto" else None
        result = transcriber.transcribe(wav_path, language=lang)

        # 儲存
        output_name = file_path.stem
        output_path = str(Path(output_dir) / output_name)
        saved = save_output(result, output_path, fmt=fmt, timestamps=timestamps)

        print(f"完成！輸出：{saved}")
        print(f"段落數：{len(result.segments)}")
        if result.has_speakers:
            speakers = {s.speaker for s in result.segments if s.speaker}
            print(f"說話者：{len(speakers)} 人 ({', '.join(sorted(speakers))})")

        return saved

    except Exception as e:
        print(f"處理失敗：{e}", file=sys.stderr)
        return None

    finally:
        if wav_path and Path(wav_path).exists():
            try:
                Path(wav_path).unlink()
            except OSError:
                pass


def main():
    parser = build_parser()
    args = parser.parse_args()

    # 收集檔案
    files = collect_files(args.input)
    if not files:
        print("沒有找到可處理的檔案。")
        sys.exit(1)

    print(f"找到 {len(files)} 個檔案待處理")

    # 建立輸出目錄
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)

    # 初始化轉錄器（只載入一次模型）
    transcriber = WhisperTranscriber(
        model_name=args.model,
        compute_type=args.compute_type,
        device=args.device,
        enable_diarization=args.diarize,
        hf_token=args.hf_token,
        num_speakers=args.num_speakers,
        min_speakers=args.min_speakers,
        max_speakers=args.max_speakers,
    )

    # 逐一處理
    results = []
    for f in files:
        output = process_file(
            f,
            transcriber,
            args.output_dir,
            args.format,
            args.language,
            timestamps=not args.no_timestamps,
        )
        if output:
            results.append(output)

    # 摘要
    print(f"\n{'='*60}")
    print(f"全部完成！成功 {len(results)}/{len(files)} 個檔案")
    for r in results:
        print(f"  → {r}")


if __name__ == "__main__":
    main()
