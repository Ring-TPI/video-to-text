import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from video_to_text.app import build_ui

demo = build_ui()

if __name__ == "__main__":
    demo.launch()
