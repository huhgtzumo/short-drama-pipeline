"""短劇自動化 Pipeline — 主入口

用法：
    python -m src.main --mode full      # 完整 pipeline
    python -m src.main --mode crawl     # 只跑爬蟲
    python -m src.main --mode script    # 只跑劇本生成（需要先有爬蟲結果）
    python -m src.main --mode storyboard # 只跑分鏡
    python -m src.main --mode assemble  # 只跑後製
    python -m src.main --mode publish   # 只跑上傳
"""

import argparse
import json
import sys
import uuid
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from .utils.config import load_config, PROJECT_ROOT

console = Console()


def stage_crawl(config: dict) -> list[dict]:
    """Stage 1: 爬蟲 — 搜尋爆款短劇 + 提取字幕"""
    from .crawler.youtube_search import batch_search, save_results
    from .crawler.subtitle_extractor import batch_extract

    console.print(Panel("🔍 Stage 1: 爬蟲 — 搜尋爆款短劇", style="bold cyan"))

    # 搜尋爆款
    results = batch_search()
    console.print(f"  找到 {len(results)} 部爆款短劇")

    if not results:
        console.print("  [red]沒有找到符合條件的短劇[/red]")
        return []

    # 提取字幕
    console.print("  提取字幕中...")
    video_ids = [r["video_id"] for r in results[:10]]  # 先取前 10 部
    subtitles = batch_extract(video_ids)

    # 合併資料
    for r in results:
        for s in subtitles:
            if s["video_id"] == r["video_id"]:
                r["text"] = s["text"]
                r["segments"] = s["segments"]
                r["subtitle_method"] = s["method_used"]
                break

    save_results(results)
    console.print(f"  [green]✓ 爬蟲完成，{len(results)} 部短劇已儲存[/green]")
    return results


def stage_script(config: dict, crawl_data: list[dict] | None = None) -> dict:
    """Stage 2-4: 分析 + 生成劇本 + 角色卡"""
    from .crawler.trending_analyzer import analyze_trending
    from .scriptwriter.generator import generate_script

    console.print(Panel("✍️ Stage 2-4: 劇本生成", style="bold cyan"))

    # 載入爬蟲資料
    if not crawl_data:
        trending_path = PROJECT_ROOT / "data" / "scripts" / "trending.json"
        if trending_path.exists():
            with open(trending_path, "r", encoding="utf-8") as f:
                crawl_data = json.load(f)
        else:
            crawl_data = []

    # 分析爆款模式
    analysis = {}
    if crawl_data:
        console.print("  分析爆款模式...")
        analysis = analyze_trending(crawl_data)
        console.print(f"  [green]✓ 分析完成[/green]")

    # 生成新劇本
    console.print("  生成新劇本...")
    script = generate_script(trending_analysis=analysis)
    console.print(f"  [green]✓ 劇本生成完成: {script.get('title', '?')}[/green]")

    # 存劇本
    drama_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    script["drama_id"] = drama_id
    script_dir = PROJECT_ROOT / "data" / "scripts" / drama_id
    script_dir.mkdir(parents=True, exist_ok=True)
    with open(script_dir / "script.json", "w", encoding="utf-8") as f:
        json.dump(script, f, ensure_ascii=False, indent=2)

    return script


def stage_storyboard(config: dict, script: dict | None = None) -> list[dict]:
    """Stage 4.5: 分鏡拆解"""
    from .scriptwriter.storyboard import generate_storyboard, setup_characters, save_storyboard
    from dataclasses import asdict

    console.print(Panel("🎬 Stage 4.5: 分鏡拆解", style="bold cyan"))

    # 載入劇本
    if not script:
        scripts_dir = PROJECT_ROOT / "data" / "scripts"
        latest = sorted(scripts_dir.iterdir())[-1] if scripts_dir.exists() else None
        if latest and (latest / "script.json").exists():
            with open(latest / "script.json", "r", encoding="utf-8") as f:
                script = json.load(f)
        else:
            console.print("  [red]找不到劇本，請先跑 script 階段[/red]")
            return []

    drama_id = script.get("drama_id", "unknown")

    # 建立角色卡
    console.print("  建立角色卡...")
    char_manager = setup_characters(script, drama_id)
    console.print(f"  角色: {', '.join(c.name for c in char_manager.all_cards())}")

    # 生成分鏡
    console.print("  拆解分鏡...")
    frames = generate_storyboard(script, char_manager)
    console.print(f"  [green]✓ 分鏡完成: {len(frames)} 個畫面[/green]")

    # 儲存
    save_storyboard(frames, drama_id)
    return [asdict(f) for f in frames]


def stage_image(config: dict, frames: list[dict] | None = None, drama_id: str = "") -> list[dict]:
    """Stage 5: 生圖（目前尚未實作自動化）"""
    from .image_gen.gemini_client import batch_generate

    console.print(Panel("🖼️ Stage 5: 生成分鏡圖", style="bold cyan"))
    console.print("  [yellow]⚠ 生圖功能尚未完全自動化（免費方案限制）[/yellow]")
    console.print("  [yellow]  請手動在 Google AI Studio 用 nano banana 生圖[/yellow]")

    if frames:
        results = batch_generate(frames, drama_id or "unknown")
        return results
    return []


def stage_video(config: dict, frames: list[dict] | None = None, drama_id: str = "") -> list[dict]:
    """Stage 6: 生視頻（目前尚未實作自動化）"""
    from .video_gen.veo_client import batch_generate

    console.print(Panel("🎥 Stage 6: 生成視頻", style="bold cyan"))
    console.print("  [yellow]⚠ 視頻生成尚未完全自動化（免費方案限制）[/yellow]")
    console.print("  [yellow]  請手動在 Flow (labs.google/flow) 生成視頻[/yellow]")

    if frames:
        results = batch_generate(frames, drama_id or "unknown")
        return results
    return []


def stage_assemble(config: dict, drama_id: str = "") -> Path | None:
    """Stage 7: 後製（拼接 + 字幕）"""
    from .postprod.assembler import concat_clips
    from .postprod.subtitle_burner import burn_subtitles

    console.print(Panel("🎞️ Stage 7: 後製", style="bold cyan"))

    # 找視頻片段
    video_dir = PROJECT_ROOT / "data" / "videos" / drama_id if drama_id else None
    if not video_dir or not video_dir.exists():
        # 找最新的
        videos_root = PROJECT_ROOT / "data" / "videos"
        if videos_root.exists():
            dirs = sorted(videos_root.iterdir())
            video_dir = dirs[-1] if dirs else None

    if not video_dir or not video_dir.exists():
        console.print("  [red]找不到視頻片段[/red]")
        return None

    clips = sorted(video_dir.glob("clip_*.mp4"))
    if not clips:
        console.print("  [red]沒有視頻片段可以拼接[/red]")
        return None

    # 拼接
    output_dir = PROJECT_ROOT / "data" / "output" / (drama_id or "latest")
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = output_dir / "raw.mp4"

    console.print(f"  拼接 {len(clips)} 個片段...")
    concat_clips(clips, raw_path, transition="fade")

    # 燒字幕
    storyboard_dir = PROJECT_ROOT / "data" / "storyboards" / (drama_id or "")
    subtitles = []
    if storyboard_dir.exists():
        sb_path = storyboard_dir / "storyboard.json"
        if sb_path.exists():
            with open(sb_path, "r", encoding="utf-8") as f:
                frames = json.load(f)
            cumulative = 0
            for frame in frames:
                dur = frame.get("duration_sec", 6)
                subtitles.append({
                    "start": cumulative,
                    "end": cumulative + dur,
                    "text_zh": frame.get("subtitle_zh", ""),
                    "text_en": frame.get("subtitle_en", ""),
                })
                cumulative += dur

    final_path = output_dir / "final.mp4"
    if subtitles:
        console.print("  燒字幕...")
        burn_subtitles(raw_path, subtitles, final_path)
    else:
        import shutil
        shutil.copy2(raw_path, final_path)

    console.print(f"  [green]✓ 後製完成: {final_path}[/green]")
    return final_path


def stage_publish(config: dict, video_path: str | Path | None = None, script: dict | None = None) -> dict | None:
    """Stage 8: 上傳 YouTube"""
    from .publisher.youtube_uploader import upload_video

    console.print(Panel("📤 Stage 8: 上傳 YouTube", style="bold cyan"))

    # 找最終視頻
    if not video_path:
        output_root = PROJECT_ROOT / "data" / "output"
        if output_root.exists():
            finals = sorted(output_root.rglob("final.mp4"))
            video_path = finals[-1] if finals else None

    if not video_path or not Path(video_path).exists():
        console.print("  [red]找不到最終視頻[/red]")
        return None

    title = script.get("title", "短劇") if script else "短劇"
    description = script.get("logline", "") if script else ""

    console.print(f"  上傳: {title}")
    result = upload_video(video_path, title=title, description=description)
    console.print(f"  [green]✓ 上傳完成: {result.get('url')}[/green]")
    return result


def run_pipeline(mode: str = "full"):
    """執行 Pipeline"""
    config = load_config()

    console.print(Panel(
        f"🎬 短劇自動化 Pipeline — {mode} mode",
        style="bold magenta",
    ))

    if mode == "crawl":
        stage_crawl(config)
    elif mode == "script":
        stage_script(config)
    elif mode == "storyboard":
        stage_storyboard(config)
    elif mode == "assemble":
        stage_assemble(config)
    elif mode == "publish":
        stage_publish(config)
    elif mode == "full":
        crawl_data = stage_crawl(config)
        script = stage_script(config, crawl_data)
        frames = stage_storyboard(config, script)
        drama_id = script.get("drama_id", "")

        # 圖片和視頻目前需要半手動
        stage_image(config, frames, drama_id)
        stage_video(config, frames, drama_id)

        console.print("\n[yellow]⏸ 圖片和視頻需要手動生成。完成後再跑：[/yellow]")
        console.print(f"[yellow]  python -m src.main --mode assemble --drama-id {drama_id}[/yellow]")
    else:
        console.print(f"[red]未知模式: {mode}[/red]")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="短劇自動化 Pipeline")
    parser.add_argument("--mode", default="full", choices=["full", "crawl", "script", "storyboard", "assemble", "publish"])
    parser.add_argument("--drama-id", default="", help="指定 drama ID（用於 assemble/publish）")
    args = parser.parse_args()

    run_pipeline(args.mode)


if __name__ == "__main__":
    main()
