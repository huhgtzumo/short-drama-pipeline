"""Claude API client — 走 localhost:3456 proxy（OpenAI 兼容格式）"""

from openai import OpenAI

from .config import load_config

_client = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        config = load_config()
        _client = OpenAI(
            base_url=config["proxy"]["base_url"],
            api_key=config["proxy"]["api_key"],
        )
    return _client


def chat(prompt: str, system: str = "", temperature: float = 0.7, max_tokens: int = 4096) -> str:
    """簡單的 chat completion 包裝"""
    client = get_client()
    config = load_config()

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    resp = client.chat.completions.create(
        model=config["proxy"]["model"],
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content


def chat_json(prompt: str, system: str = "", temperature: float = 0.3) -> str:
    """要求回傳 JSON 格式"""
    if system:
        system += "\n\n請用純 JSON 格式回覆，不要包含 markdown code block。"
    else:
        system = "請用純 JSON 格式回覆，不要包含 markdown code block。"
    return chat(prompt, system=system, temperature=temperature)
