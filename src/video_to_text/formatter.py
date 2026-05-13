"""輸出格式化模組：將轉錄結果輸出為 txt / srt / pdf"""

from pathlib import Path

from .transcriber_base import TranscriptResult
from .utils import format_timestamp, format_srt_time


def to_txt(result: TranscriptResult, timestamps: bool = True) -> str:
    """
    格式化為純文字。

    有說話者辨識時：
        [00:00:05] SPEAKER_00: 大家好，歡迎收看今天的節目。
        [00:00:12] SPEAKER_01: 謝謝，很高興來到這裡。

    無說話者辨識、有時間戳時：
        [00:00:05] 大家好，歡迎收看今天的節目。

    無時間戳時：
        大家好，歡迎收看今天的節目。
    """
    lines = []
    prev_speaker = None

    for seg in result.segments:
        parts = []

        if timestamps:
            parts.append(f"[{format_timestamp(seg.start)}]")

        if result.has_speakers and seg.speaker:
            if seg.speaker != prev_speaker:
                parts.append(f"{seg.speaker}:")
                prev_speaker = seg.speaker
            else:
                # 同一說話者連續段落，縮排對齊
                if timestamps:
                    parts.append(" " * (len(seg.speaker) + 1))

        parts.append(seg.text.strip())
        lines.append(" ".join(parts))

    return "\n".join(lines) + "\n"


def to_srt(result: TranscriptResult) -> str:
    """格式化為 SRT 字幕格式"""
    lines = []

    for i, seg in enumerate(result.segments, start=1):
        start_ts = format_srt_time(seg.start)
        end_ts = format_srt_time(seg.end)
        text = seg.text.strip()

        if result.has_speakers and seg.speaker:
            text = f"[{seg.speaker}] {text}"

        lines.append(f"{i}")
        lines.append(f"{start_ts} --> {end_ts}")
        lines.append(text)
        lines.append("")

    return "\n".join(lines)


def to_pdf(result: TranscriptResult, output_path: str, timestamps: bool = True) -> None:
    """
    格式化為 PDF，支援中文（使用內建 UniJIS 字型或系統字型）。

    fpdf2 內建支援 CJK 字型，透過 add_font 加入 unifont。
    """
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()

    # 使用 fpdf2 內建的 CJK 支援
    # unifont 涵蓋所有 Unicode 字元，包含繁體中文
    pdf.add_font("unifont", style="", fname="", uni=True)

    # 嘗試使用系統中文字型，否則退回 unifont
    font_name = _find_cjk_font(pdf)

    pdf.set_font(font_name, size=10)

    # 標題
    pdf.set_font(font_name, size=14)
    pdf.cell(text="語音轉錄稿", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(5)

    # 中繼資訊
    pdf.set_font(font_name, size=8)
    if result.language:
        pdf.cell(text=f"語言：{result.language}", new_x="LMARGIN", new_y="NEXT")
    duration_str = format_timestamp(result.duration)
    pdf.cell(text=f"時長：{duration_str}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # 內容
    pdf.set_font(font_name, size=10)
    content = to_txt(result, timestamps=timestamps)
    pdf.multi_cell(w=0, text=content)

    pdf.output(output_path)


def _find_cjk_font(pdf) -> str:
    """嘗試載入系統中文字型，回傳可用的字型名稱"""
    # Windows 常見中文字型路徑
    font_candidates = [
        ("Microsoft JhengHei", "C:/Windows/Fonts/msjh.ttc"),
        ("Microsoft YaHei", "C:/Windows/Fonts/msyh.ttc"),
        ("NotoSansTC", "C:/Windows/Fonts/NotoSansTC-Regular.ttf"),
    ]

    for name, path in font_candidates:
        if Path(path).exists():
            try:
                pdf.add_font(name, style="", fname=path)
                return name
            except Exception:
                continue

    # 退回使用 fpdf2 內建 Helvetica（無中文支援但不會崩）
    return "Helvetica"


def save_output(
    result: TranscriptResult,
    output_path: str,
    fmt: str = "txt",
    timestamps: bool = True,
) -> str:
    """
    將轉錄結果儲存到檔案。

    Args:
        result: 轉錄結果
        output_path: 輸出檔案路徑
        fmt: 格式（txt/srt/pdf）
        timestamps: 是否包含時間戳（txt/pdf）

    Returns:
        實際儲存的檔案路徑
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "txt":
        out = out.with_suffix(".txt")
        out.write_text(to_txt(result, timestamps=timestamps), encoding="utf-8")
    elif fmt == "srt":
        out = out.with_suffix(".srt")
        out.write_text(to_srt(result), encoding="utf-8")
    elif fmt == "pdf":
        out = out.with_suffix(".pdf")
        to_pdf(result, str(out), timestamps=timestamps)
    else:
        raise ValueError(f"不支援的格式：{fmt}")

    return str(out)
