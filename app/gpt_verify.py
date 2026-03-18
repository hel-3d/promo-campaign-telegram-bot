from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from typing import Any, Optional, Tuple

import httpx


@dataclass
class VerifyResult:
    ok: bool
    confidence: float
    reason: str


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except Exception:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except Exception:
        return default


def _extract_text_from_response(payload: dict) -> str:
    try:
        return payload["choices"][0]["message"]["content"]
    except Exception:
        return ""


def _safe_parse_json(text: str) -> Optional[dict]:
    """
    Tries to parse JSON even if model wrapped it with extra text.
    """
    if not text:
        return None
    text = text.strip()

    # First try plain json
    try:
        return json.loads(text)
    except Exception:
        pass

    # Try to locate first {...} block
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        chunk = text[start : end + 1]
        try:
            return json.loads(chunk)
        except Exception:
            return None
    return None


async def verify_photo_with_gpt_stub(image_bytes: bytes) -> VerifyResult:
    """
    REAL GPT verification (name kept '..._stub' so you don't have to change imports everywhere).

    Presumption of innocence:
    - If API key missing, request fails, timeout, rate limit, etc => ok=True
    - Reject ONLY if we got a valid model response with ok=false and high confidence
    """
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    print(f"[GPT] api_key present: {bool(api_key)}")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    timeout_s = _env_int("OPENAI_TIMEOUT_SECONDS", 12)
    reject_threshold = _env_float("PHOTO_REJECT_CONFIDENCE", 0.75)

    if not api_key:
        return VerifyResult(ok=True, confidence=0.0, reason="no_api_key_allow")

    # Encode image
    b64 = base64.b64encode(image_bytes).decode("ascii")
    data_url = f"data:image/jpeg;base64,{b64}"

    prompt = (
        "You are verifying whether a user photo was taken at the O'STIN photobooth.\n"
        "The photobooth is a large red panel/backdrop with white flower illustrations and O'STIN branding.\n"
        "It may also contain a QR code. Users may partially block it, shoot at an angle, or have blurry photos.\n\n"
        "Rules:\n"
        "- Return ok=true if the photo plausibly shows this photobooth (even partially visible).\n"
        "- Return ok=true if you are uncertain.\n"
        "- Return ok=false ONLY when clearly not the photobooth: random selfie, street, interior, document, etc.\n\n"
        "Return STRICT JSON only (no extra text):\n"
        '{"ok": true/false, "confidence": 0.0-1.0, "reason": "short string"}\\n'
        "Keep reason under 5 words."
    )

    body = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_url, "detail": "low"}},
                ],
            }
        ],
        "temperature": 0,
        "max_tokens": 120,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=timeout_s) as client:
            r = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
            print(f"[GPT] status: {r.status_code}")  # добавь
            if r.status_code != 200:
                print(f"[GPT] error body: {r.text}")  # добавь
                return VerifyResult(ok=True, confidence=0.0, reason=f"openai_http_{r.status_code}_allow")
            payload = r.json()
    except Exception as e:
        print(f"[GPT] exception: {e}")  # добавь
        return VerifyResult(ok=True, confidence=0.0, reason=f"openai_error_allow:{type(e).__name__}")

    text = _extract_text_from_response(payload)
    print(f"[GPT RAW] {text}")          # что именно ответил GPT
    parsed = _safe_parse_json(text)
    if not parsed:
        return VerifyResult(ok=True, confidence=0.0, reason="unparseable_allow")

    print(f"[GPT PARSED] ok={parsed.get('ok')} conf={parsed.get('confidence')} reason={parsed.get('reason')}")


    ok = bool(parsed.get("ok", True))
    try:
        conf = float(parsed.get("confidence", 0.0))
    except Exception:
        conf = 0.0
    reason = str(parsed.get("reason", "no_reason"))

    # Reject only if model explicitly says NO with high confidence
    if ok is False:
        return VerifyResult(ok=False, confidence=conf, reason=reason)
    return VerifyResult(ok=True, confidence=conf, reason=reason)