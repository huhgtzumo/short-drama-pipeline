"""yt-dlp 下載字幕 + Whisper 轉錄"""

import json
import subprocess
import tempfile
from pathlib import Path

from ..utils.config import load_config, PROJECT_ROOT


def extract_subtitle(video_id: str, method: str = "auto") -> dict:
    """提取 YouTube 視頻字幕

    Args:
        video_id: YouTube video ID
        method: auto | youtube | whisper

    Returns:
        {video_id, text, segments: [{start, end, text}], method_used}
    """
    url = f"https://www.youtube.com/watch?v={video_id}"

    if method == "auto":
        # 先嘗試 YouTube 內建字幕
        result = _try_youtube_subtitle(url, video_id)
        if result:
            return result
        # 沒有的話用 Whisper
        return _whisper_transcribe(url, video_id)
    elif method == "youtube":
        return _try_youtube_subtitle(url, video_id) or {"video_id": video_id, "text": "", "segments": [], "method_used": "none"}
    else:
        return _whisper_transcribe(url, video_id)


def _try_youtube_subtitle(url: str, video_id: str) -> dict | None:
    """用 yt-dlp 下載 YouTube 內建字幕"""
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "sub"
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-auto-sub",
            "--sub-lang", "zh,zh-Hans,zh-Hant,en",
            "--sub-format", "json3",
            "-o", str(out_path),
            url,
        ]
        try:
            subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return None

        # 找生成的字幕檔
        sub_files = list(Path(tmpdir).glob("*.json3"))
        if not sub_files:
            return None

        with open(sub_files[0], "r", encoding="utf-8") as f:
            sub_data = json.load(f)

        segments = []
        full_text = []
        for event in sub_data.get("events", []):
            if "segs" not in event:
                continue
            text = "".join(s.get("utf8", "") for s in event["segs"]).strip()
            if text:
                start_ms = event.get("tStartMs", 0)
                dur_ms = event.get("dDurationMs", 0)
                segments.append({
                    "start": start_ms / 1000,
                    "end": (start_ms + dur_ms) / 1000,
                    "text": text,
                })
                full_text.append(text)

        if not segments:
            return None

        return {
            "video_id": video_id,
            "text": "\n".join(full_text),
            "segments": segments,
            "method_used": "youtube",
        }


def _whisper_transcribe(url: str, video_id: str) -> dict:
    """下載音頻後用 Whisper 轉錄"""
    config = load_config()
    whisper_model = config.get("whisper_model", "base")

    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = Path(tmpdir) / "audio.mp3"

        # 下載音頻
        cmd = [
            "yt-dlp",
            "-x", "--audio-format", "mp3",
            "-o", str(audio_path),
            url,
        ]
        subprocess.run(cmd, capture_output=True, timeout=120, check=True)

        # 找實際下載的檔案（yt-dlp 可能加後綴）
        audio_files = list(Path(tmpdir).glob("audio*"))
        if not audio_files:
            return {"video_id": video_id, "text": "", "segments": [], "method_used": "whisper_failed"}

        actual_audio = audio_files[0]

        # Whisper 轉錄
        import whisper

        model = whisper.load_model(whisper_model)
        result = model.transcribe(str(actual_audio), language="zh")

        segments = [
            {
                "start": s["start"],
                "end": s["end"],
                "text": s["text"].strip(),
            }
            for s in result.get("segments", [])
        ]

        return {
            "video_id": video_id,
            "text": result.get("text", ""),
            "segments": segments,
            "method_used": "whisper",
        }


def batch_extract(video_ids: list[str], method: str = "auto") -> list[dict]:
    """批次提取多個視頻的字幕"""
    results = []
    for vid in video_ids:
        try:
            result = extract_subtitle(vid, method=method)
            results.append(result)
        except Exception as e:
            results.append({
                "video_id": vid,
                "text": "",
                "segments": [],
                "method_used": "error",
                "error": str(e),
            })
    return results
