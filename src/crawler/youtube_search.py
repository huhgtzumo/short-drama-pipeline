"""YouTube Data API 搜尋爆款短劇"""

import json
from pathlib import Path

from googleapiclient.discovery import build

from ..utils.config import load_config, PROJECT_ROOT


def search_trending_dramas(
    query: str = "短劇 完整版",
    max_results: int = 20,
    min_views: int = 100000,
) -> list[dict]:
    """搜尋 YouTube 上的爆款短劇

    Returns:
        list of {video_id, title, channel, views, duration, published_at, description}
    """
    config = load_config()
    youtube = build("youtube", "v3", developerKey=config["youtube_api_key"])

    # 搜尋短劇
    search_resp = youtube.search().list(
        q=query,
        part="snippet",
        type="video",
        videoDuration="short",  # < 4 min
        order="viewCount",
        maxResults=min(max_results, 50),
        relevanceLanguage="zh",
    ).execute()

    video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])]
    if not video_ids:
        return []

    # 取得詳細資訊（播放量、時長）
    videos_resp = youtube.videos().list(
        id=",".join(video_ids),
        part="snippet,statistics,contentDetails",
    ).execute()

    results = []
    for item in videos_resp.get("items", []):
        views = int(item["statistics"].get("viewCount", 0))
        if views < min_views:
            continue

        results.append({
            "video_id": item["id"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "views": views,
            "duration": item["contentDetails"]["duration"],
            "published_at": item["snippet"]["publishedAt"],
            "description": item["snippet"]["description"][:500],
        })

    results.sort(key=lambda x: x["views"], reverse=True)
    return results


def batch_search(queries: list[str] | None = None, **kwargs) -> list[dict]:
    """用多個關鍵字搜尋並去重"""
    config = load_config()
    queries = queries or config["crawler"]["search_queries"]

    seen_ids = set()
    all_results = []

    for q in queries:
        results = search_trending_dramas(query=q, **kwargs)
        for r in results:
            if r["video_id"] not in seen_ids:
                seen_ids.add(r["video_id"])
                all_results.append(r)

    all_results.sort(key=lambda x: x["views"], reverse=True)
    return all_results


def save_results(results: list[dict], filename: str = "trending.json"):
    """存搜尋結果到 data/scripts/"""
    out_path = PROJECT_ROOT / "data" / "scripts" / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    return out_path
