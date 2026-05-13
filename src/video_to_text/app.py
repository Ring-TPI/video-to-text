"""Gradio 網頁介面：影音轉文字工具"""

import os
import queue
import re
import tempfile
import threading
from pathlib import Path

import gradio as gr

from .audio_extractor import extract_audio
from .config import DEFAULT_COMPUTE_TYPE
from .formatter import save_output
from .transcriber_whisper import WhisperTranscriber
from .utils import format_timestamp, is_supported

LANGUAGE_MAP = {
    "繁體中文": "zh",
    "簡體中文": "zh",
    "English": "en",
    "日本語": "ja",
    "한국어": "ko",
    "自動偵測": None,
}

OUTPUT_DIR = Path("output")
YOUTUBE_RE = re.compile(r"(https?://)?(www\.)?(youtube\.com|youtu\.be)\S+")


def _is_youtube_url(text: str) -> bool:
    return bool(YOUTUBE_RE.match(text.strip()))


def _download_youtube(url: str, log_q: queue.Queue) -> tuple[str, str]:
    """下載 YouTube 音訊（只抓音軌），回傳 (檔案路徑, 影片標題)"""
    import yt_dlp

    tmpdir = tempfile.mkdtemp()
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(tmpdir, "%(id)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [
            lambda d: log_q.put(
                f"   下載中：{d.get('_percent_str', '').strip()} "
                f"({d.get('_speed_str', '').strip()})\n"
            ) if d["status"] == "downloading" else None
        ],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url.strip(), download=True)
        title = info.get("title", "youtube")
        filename = ydl.prepare_filename(info)
        return filename, title


def _worker(sources, language_code, fmt, timestamps, model_name, log_q):
    """
    sources: list of (file_path_or_url, display_name)
    """
    output_files = []
    try:
        log_q.put(f"載入 Whisper 模型：{model_name}（首次執行需下載，約 1.6 GB）...\n")
        transcriber = WhisperTranscriber(
            model_name=model_name,
            compute_type=DEFAULT_COMPUTE_TYPE,
            device="cpu",
        )
        log_q.put("✓ 模型載入完成\n")

        for src, display_name in sources:
            log_q.put(f"\n{'─' * 45}\n▶ 處理：{display_name}\n{'─' * 45}\n")

            raw_path = None
            wav_path = None
            youtube_tmp = None

            try:
                # YouTube 網址：先下載音訊
                if _is_youtube_url(src):
                    log_q.put("① 下載 YouTube 音訊（只抓音軌）...\n")
                    raw_path, _ = _download_youtube(src, log_q)
                    youtube_tmp = raw_path
                    log_q.put("① 下載完成\n")
                else:
                    raw_path = src

                log_q.put("② 轉換音訊格式...\n")
                wav_path = extract_audio(raw_path)
                log_q.put("② 完成\n")

                log_q.put("③ 轉錄中（請耐心等候）...\n")

                def on_progress(count, end_sec):
                    log_q.put(f"   Whisper: {count} 段 | 已處理至 {format_timestamp(end_sec)}\n")

                result = transcriber.transcribe(
                    wav_path,
                    language=language_code,
                    progress_cb=on_progress,
                )
                log_q.put(f"③ 完成，共 {len(result.segments)} 段\n")

                log_q.put("④ 儲存輸出...\n")
                OUTPUT_DIR.mkdir(exist_ok=True)
                safe_name = re.sub(r'[\\/:*?"<>|]', "_", display_name)[:80]
                out_path = str(OUTPUT_DIR / safe_name)
                saved = save_output(result, out_path, fmt=fmt, timestamps=timestamps)
                output_files.append(saved)
                log_q.put(f"④ 完成 → {Path(saved).name}\n")

            except Exception as e:
                log_q.put(f"✗ 處理失敗：{e}\n")
            finally:
                if wav_path:
                    Path(wav_path).unlink(missing_ok=True)
                if youtube_tmp and Path(youtube_tmp).exists():
                    Path(youtube_tmp).unlink(missing_ok=True)

        log_q.put(f"\n✅ 全部完成！共輸出 {len(output_files)} 個檔案\n")

    except Exception as e:
        log_q.put(f"\n❌ 嚴重錯誤：{e}\n")

    log_q.put(("__DONE__", output_files))


def transcribe(files, yt_url, language_label, fmt, timestamps, model_name):
    sources = []

    # 整理上傳的檔案
    if files:
        for f in files:
            p = Path(f if isinstance(f, str) else f.name)
            if is_supported(p):
                sources.append((str(p), p.name))
            else:
                yield f"⚠ 跳過不支援的格式：{p.name}\n", []

    # 整理 YouTube 網址（支援多行貼上）
    if yt_url and yt_url.strip():
        for line in yt_url.strip().splitlines():
            line = line.strip()
            if not line:
                continue
            if _is_youtube_url(line):
                sources.append((line, line))
            else:
                yield f"⚠ 不是有效的 YouTube 網址：{line}\n", []
                return

    if not sources:
        yield "⚠ 請選擇影音檔案或貼上 YouTube 網址。", []
        return

    log_q: queue.Queue = queue.Queue()
    threading.Thread(
        target=_worker,
        args=(sources, LANGUAGE_MAP.get(language_label), fmt, timestamps, model_name, log_q),
        daemon=True,
    ).start()

    log = ""
    while True:
        try:
            msg = log_q.get(timeout=0.5)
        except queue.Empty:
            yield log, []
            continue

        if isinstance(msg, tuple) and msg[0] == "__DONE__":
            yield log, msg[1]
            break

        log += msg
        yield log, []


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="影音轉文字", theme=gr.themes.Soft()) as demo:
        gr.Markdown(
            "# 🎬 影音轉文字工具\n"
            "上傳影音檔案，或直接貼上 YouTube 網址，自動轉錄為文字稿。"
        )

        with gr.Row():
            with gr.Column(scale=3):
                files_input = gr.File(
                    label="拖曳或選擇影音檔案（可多選）",
                    file_count="multiple",
                    file_types=[
                        ".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".wmv",
                        ".mp3", ".wav", ".m4a", ".flac", ".ogg", ".opus", ".aac",
                    ],
                )
                yt_input = gr.Textbox(
                    label="或貼上 YouTube 網址（可多行，每行一個）",
                    placeholder="https://www.youtube.com/watch?v=...",
                    lines=3,
                )

            with gr.Column(scale=1):
                language_input = gr.Dropdown(
                    label="語言",
                    choices=list(LANGUAGE_MAP.keys()),
                    value="繁體中文",
                )
                fmt_input = gr.Radio(
                    label="輸出格式",
                    choices=["txt", "srt", "pdf"],
                    value="txt",
                )
                timestamps_input = gr.Checkbox(label="包含時間戳", value=True)
                model_input = gr.Dropdown(
                    label="Whisper 模型",
                    choices=["small", "medium", "large-v3-turbo", "large-v3"],
                    value="large-v3-turbo",
                    info="large-v3-turbo：速度與品質兼顧（推薦）；small：最快；large-v3：最準",
                )
                start_btn = gr.Button("🚀 開始轉錄", variant="primary", size="lg")

        log_output = gr.Textbox(
            label="即時進度",
            placeholder="點擊「開始轉錄」後，進度會顯示在這裡...",
            lines=18,
            max_lines=50,
            autoscroll=True,
            interactive=False,
        )
        files_output = gr.File(
            label="📥 下載轉錄結果",
            file_count="multiple",
            interactive=False,
        )

        start_btn.click(
            fn=transcribe,
            inputs=[files_input, yt_input, language_input, fmt_input, timestamps_input, model_input],
            outputs=[log_output, files_output],
        )

    return demo


def main():
    demo = build_ui()
    is_cloud = os.getenv("SPACE_ID") is not None
    demo.launch(
        inbrowser=not is_cloud,
        server_name="0.0.0.0" if is_cloud else "127.0.0.1",
    )


if __name__ == "__main__":
    main()
