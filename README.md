---
title: 影音轉文字工具
emoji: 🎬
colorFrom: blue
colorTo: purple
sdk: gradio
sdk_version: "5.29.0"
app_file: app.py
pinned: false
---

# video-to-text 影片/音檔轉文字稿工具

將螢幕錄影或純音檔轉成文字稿，支援說話者辨識，輸出可直接匯入 Google NotebookLM。

## 功能

- 支援影片（mp4, mkv, webm, avi, mov...）與音檔（mp3, wav, m4a, flac, ogg...）
- 使用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)（大幅快於原版 Whisper）
- 說話者辨識（[pyannote-audio](https://github.com/pyannote/pyannote-audio)），標記誰在何時說了什麼
- 輸出格式：`.txt`（純文字）、`.srt`（字幕）、`.pdf`
- 批次處理：可一次處理整個目錄
- 繁體中文優化：預設使用 `large-v3-turbo` 模型 + INT8 量化

---

## 環境需求

| 項目 | 需求 |
|------|------|
| 作業系統 | Windows 10/11（64 位元） |
| Python | 3.10 ~ 3.12 |
| RAM | 至少 8 GB（建議 16 GB 以上） |
| 磁碟空間 | 約 3-4 GB（模型 + 依賴套件） |
| FFmpeg | 必須安裝並加入 PATH |

---

## 安裝步驟（Windows）

### 第一步：安裝 FFmpeg

開啟 PowerShell（系統管理員），擇一執行：

```powershell
# 方法 1：winget（Windows 11 內建）
winget install Gyan.FFmpeg

# 方法 2：Chocolatey
choco install ffmpeg

# 方法 3：Scoop
scoop install ffmpeg
```

安裝後驗證：

```powershell
ffmpeg -version
```

> 如果顯示版本資訊就代表安裝成功。若出現「不是內部或外部命令」，需手動將 FFmpeg 路徑加入系統 PATH。

### 第二步：建立 Python 虛擬環境

```powershell
cd video_to_text

# 建立虛擬環境
python -m venv .venv

# 啟用虛擬環境
.\.venv\Scripts\Activate.ps1
```

> 如果 PowerShell 出現執行原則錯誤，先執行：
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

### 第三步：安裝 Python 依賴套件

```powershell
# 升級 pip
python -m pip install --upgrade pip

# 安裝所有依賴
pip install faster-whisper pyannote.audio ffmpeg-python fpdf2 tqdm

# 以可編輯模式安裝本專案
pip install -e .
```

**套件說明：**

| 套件 | 用途 | 預估大小 |
|------|------|---------|
| `faster-whisper` | 語音轉文字（基於 CTranslate2，CPU 快 4-8 倍） | ~200 MB（含 CTranslate2） |
| `pyannote.audio` | 說話者辨識（誰在什麼時候說話） | ~500 MB（含 PyTorch） |
| `ffmpeg-python` | Python 呼叫 FFmpeg 的 wrapper | ~50 KB |
| `fpdf2` | 產生 PDF 檔案 | ~2 MB |
| `tqdm` | 進度條顯示 | ~300 KB |

> **注意**：`pyannote.audio` 會自動安裝 PyTorch。在無 NVIDIA GPU 的環境下會安裝 CPU 版本，約 ~800 MB。
> 首次執行時，faster-whisper 會自動下載 `large-v3-turbo` 模型（~1.6 GB），需要等待。

### 第四步：設定 Hugging Face Token（說話者辨識用）

如果要使用說話者辨識功能（`-d` 參數），需要 Hugging Face token：

1. 前往 [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) 建立 Access Token
2. 前往以下兩個模型頁面，點擊「Agree and access repository」接受使用條款：
   - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
   - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
3. 設定環境變數：

```powershell
# 方法 1：複製 .env.example 為 .env，填入 token
copy .env.example .env
# 用編輯器打開 .env，將 hf_your_token_here 替換成你的 token

# 方法 2：直接設定環境變數（當次有效）
$env:HF_TOKEN = "hf_your_actual_token"

# 方法 3：執行時用參數傳入
vtt --diarize --hf-token "hf_your_actual_token" input.mp4
```

---

## 使用方式

### 基本用法：轉錄單一檔案

```powershell
# 影片轉文字（繁體中文，預設 large-v3-turbo 模型）
vtt recording.mp4

# 音檔轉文字
vtt meeting.mp3
```

### 啟用說話者辨識

```powershell
# 自動偵測說話者人數
vtt -d recording.mp4

# 指定有 3 位說話者（更準確）
vtt -d --num-speakers 3 recording.mp4

# 指定範圍
vtt -d --min-speakers 2 --max-speakers 5 recording.mp4
```

### 輸出格式

```powershell
# 輸出 SRT 字幕
vtt -f srt recording.mp4

# 輸出 PDF
vtt -f pdf recording.mp4

# 輸出不含時間戳的純文字（適合直接丟 NotebookLM）
vtt --no-timestamps recording.mp4
```

### 指定輸出目錄

```powershell
vtt -o ./transcripts recording.mp4
```

### 批次處理

```powershell
# 處理多個檔案
vtt file1.mp4 file2.mp3 file3.wav

# 處理整個目錄（自動找出所有影片和音檔）
vtt ./recordings/
```

### 切換模型

```powershell
# 快速但品質較低（適合快速預覽）
vtt -m small recording.mp4

# 最高品質（但慢 3-4 倍）
vtt -m large-v3 recording.mp4

# 自動偵測語言（不指定中文）
vtt -l auto recording.mp4
```

### 有 NVIDIA GPU 時

```powershell
vtt --device cuda --compute-type float16 recording.mp4
```

---

## 輸出範例

### txt（含說話者辨識 + 時間戳）

```
[00:00:05] SPEAKER_00: 大家好，歡迎收看今天的技術分享。
[00:00:12] SPEAKER_01: 謝謝，今天我要跟大家介紹的是微服務架構。
[00:00:20] SPEAKER_01: 首先我們來看一下整體的系統設計。
[00:00:35] SPEAKER_00: 這邊有個問題想請教。
```

### txt（不含說話者辨識、不含時間戳，適合 NotebookLM）

```
大家好，歡迎收看今天的技術分享。
謝謝，今天我要跟大家介紹的是微服務架構。
首先我們來看一下整體的系統設計。
這邊有個問題想請教。
```

### srt

```
1
00:00:05,000 --> 00:00:11,500
[SPEAKER_00] 大家好，歡迎收看今天的技術分享。

2
00:00:12,000 --> 00:00:19,800
[SPEAKER_01] 謝謝，今天我要跟大家介紹的是微服務架構。
```

---

## 匯入 NotebookLM

1. 執行轉錄（建議用 `--no-timestamps` 產生乾淨文字）：
   ```powershell
   vtt --no-timestamps -o ./for_notebook recording.mp4
   ```
2. 前往 [NotebookLM](https://notebooklm.google.com/)
3. 建立新筆記本 → 點擊「Add sources」→「Upload」
4. 上傳 `./for_notebook/recording.txt`

> **提示**：NotebookLM 對純文字的處理效果最好。如果轉錄稿很長，可考慮拆成多個檔案分別上傳。

---

## 常見問題

### Q: 第一次執行很慢？
A: 首次執行會下載 Whisper 模型（~1.6 GB），之後就不需要了。模型儲存在 `~/.cache/huggingface/` 目錄。

### Q: 轉錄結果有錯字？
A: 可嘗試：
- 換用更大的模型：`vtt -m large-v3 input.mp4`
- 明確指定語言：`vtt -l zh input.mp4`

### Q: 說話者辨識不準確？
A: 可嘗試：
- 指定精確的說話者人數：`--num-speakers 2`
- 確保音訊品質良好（少雜訊、說話者不重疊）

### Q: 記憶體不足？
A: 使用較小的模型：`vtt -m small input.mp4`（需 ~852 MB RAM）

### Q: 處理很慢？
A: 預估速度（1 小時音訊）：
| 模型 | CPU (Core Ultra 7 155H) |
|------|------------------------|
| small | ~8-10 分鐘 |
| large-v3-turbo | ~12-18 分鐘 |
| large-v3 | ~40-55 分鐘 |

**提升速度的方法**：
- Windows 電源設定切換為「高效能」
- 關閉其他佔用 CPU 的程式
- 使用較小的模型（`-m small`）

### Q: PowerShell 無法執行 `vtt` 指令？
A: 確認虛擬環境已啟用（命令列前方應顯示 `(.venv)`）。若仍無法使用，改用：
```powershell
python -m video_to_text.main recording.mp4
```

---

## 完整參數一覽

```
usage: vtt [-h] [-o OUTPUT_DIR] [-f {pdf,srt,txt}] [--no-timestamps]
           [-m MODEL] [-l LANGUAGE] [--compute-type {int8,float16,float32}]
           [--device {cpu,cuda}] [-d] [--hf-token HF_TOKEN]
           [--num-speakers NUM_SPEAKERS] [--min-speakers MIN_SPEAKERS]
           [--max-speakers MAX_SPEAKERS]
           input [input ...]

positional arguments:
  input                 輸入的影片或音檔路徑

options:
  -o, --output-dir      輸出目錄（預設：output）
  -f, --format          輸出格式：txt / srt / pdf（預設：txt）
  --no-timestamps       輸出不含時間戳
  -m, --model           Whisper 模型（預設：large-v3-turbo）
  -l, --language        語言代碼，auto=自動偵測（預設：zh）
  --compute-type        計算精度（預設：int8）
  --device              裝置 cpu/cuda（預設：cpu）
  -d, --diarize         啟用說話者辨識
  --hf-token            Hugging Face token
  --num-speakers        指定說話者人數
  --min-speakers        最少說話者人數
  --max-speakers        最多說話者人數
```
