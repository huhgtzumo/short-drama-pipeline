"""劇本生成 — 基於爆款分析結果，用 Claude 生成新劇本"""

import json

from ..utils import llm_client


SYSTEM = """你是一個爆款短劇編劇。你的劇本要：
- 開頭 3 秒內抓住觀眾（強鉤子）
- 節奏快，每 5-8 秒一個情節點
- 角色鮮明，衝突強烈
- 結尾有反轉或情感高潮
- 總時長控制在 60 秒內"""

GENERATE_PROMPT = """根據以下爆款分析和風格要求，生成一個新的短劇劇本。

## 爆款分析
{trending_analysis}

## 要求
- 類型: {genre}
- 目標時長: 60 秒
- 語言: 中文
- 場景數: 8-10 個
- 風格: {style}

請回傳 JSON：
{{
  "title": "劇名",
  "title_en": "英文劇名",
  "genre": "類型",
  "logline": "一句話劇情",
  "characters": [
    {{
      "name": "角色名",
      "name_en": "英文名",
      "gender": "male/female",
      "age_range": "25-30",
      "hair": "髮型描述（中英）",
      "skin_tone": "膚色",
      "outfit": "服裝描述（中英）",
      "body_type": "體型",
      "personality": "性格描述",
      "role": "protagonist/antagonist/supporting"
    }}
  ],
  "scenes": [
    {{
      "scene_number": 1,
      "duration_sec": 6,
      "location": "場景地點",
      "location_en": "Location in English",
      "characters_present": ["角色名"],
      "action_zh": "動作描述（中文）",
      "action_en": "Action description (English)",
      "dialogue_zh": "台詞（中文）",
      "dialogue_en": "Dialogue (English)",
      "emotion": "情緒",
      "camera_angle": "鏡頭角度（close-up/medium/wide/over-shoulder）",
      "lighting": "光線（warm/cold/dramatic/natural）"
    }}
  ],
  "subtitle_zh": ["完整中文字幕（按場景）"],
  "subtitle_en": ["完整英文字幕（按場景）"]
}}"""


def generate_script(
    trending_analysis: dict | str = "",
    genre: str = "都市甜寵",
    style: str = "dramatic",
) -> dict:
    """生成一個新的短劇劇本"""
    if isinstance(trending_analysis, dict):
        trending_analysis = json.dumps(trending_analysis, ensure_ascii=False, indent=2)

    prompt = GENERATE_PROMPT.format(
        trending_analysis=trending_analysis or "（無分析資料，自由發揮）",
        genre=genre,
        style=style,
    )
    resp = llm_client.chat_json(prompt, system=SYSTEM)

    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        return {"raw": resp, "error": "JSON parse failed"}
