"""用 Claude 分析爆款短劇模式"""

import json

from ..utils import llm_client


ANALYSIS_SYSTEM = """你是一個短劇市場分析師。分析提供的短劇資料，找出爆款模式。"""

ANALYSIS_PROMPT = """分析以下爆款短劇資料，找出共同模式：

{scripts_data}

請分析並回傳 JSON：
{{
  "common_themes": ["主題1", "主題2", ...],
  "story_structures": ["結構模式1", ...],
  "hook_patterns": ["開場鉤子模式1", ...],
  "emotional_arcs": ["情感曲線1", ...],
  "character_archetypes": ["角色原型1", ...],
  "recommended_elements": ["建議元素1", ...],
  "avg_scene_count": 數字,
  "summary": "一段話總結爆款規律"
}}"""


def analyze_trending(scripts: list[dict]) -> dict:
    """分析多部爆款短劇的共同模式

    Args:
        scripts: list of {video_id, title, text, views, ...}

    Returns:
        分析結果 dict
    """
    # 只取前 10 部，避免 prompt 太長
    top_scripts = sorted(scripts, key=lambda x: x.get("views", 0), reverse=True)[:10]

    scripts_text = ""
    for i, s in enumerate(top_scripts, 1):
        scripts_text += f"\n--- 短劇 {i} ---\n"
        scripts_text += f"標題: {s.get('title', 'N/A')}\n"
        scripts_text += f"播放量: {s.get('views', 'N/A')}\n"
        scripts_text += f"字幕/劇本:\n{s.get('text', '(無)')[:2000]}\n"

    prompt = ANALYSIS_PROMPT.format(scripts_data=scripts_text)
    resp = llm_client.chat_json(prompt, system=ANALYSIS_SYSTEM)

    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        return {"raw_analysis": resp, "error": "JSON parse failed"}
