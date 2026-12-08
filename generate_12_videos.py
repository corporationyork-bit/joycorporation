def parse_key_list(env_name: str) -> list[str]:
    raw = os.getenv(env_name) or ""
    return [k.strip() for k in re.split(r"[,\n;]+", raw) if k.strip()]


def build_api_candidates() -> list[dict]:
    """
    Urutan prioritas sesuai kegunaan:
    1) Gemini -> naskah & deskripsi psikologi utama berkualitas tinggi
    2) Anthropic Claude -> variasi narasi reflektif & empatik
    3) Groq -> fallback cepat saat kuota/limit harian tercapai
    """
    candidates = []
    for idx, key in enumerate(parse_key_list("GEMINI_API_KEYS") or parse_key_list("GEMINI_API_KEY")):
        candidates.append({"provider": "gemini", "label": f"gemini#{idx + 1}", "key": key, "role": "primary_story"})
    for idx, key in enumerate(parse_key_list("ANTHROPIC_API_KEYS") or parse_key_list("CLAUDE_API_KEY")):
        candidates.append({"provider": "claude", "label": f"claude#{idx + 1}", "key": key, "role": "empathetic_story"})
    for idx, key in enumerate(parse_key_list("GROQ_API_KEYS") or parse_key_list("GROQ_API_KEY")):
        candidates.append({"provider": "groq", "label": f"groq#{idx + 1}", "key": key, "role": "fast_fallback"})
    return candidates


def is_valid_quality_payload(title: str, desc: str, scenes: list) -> bool:
    if len(title) < 12 or len(desc) < 60:
        return False
    if not isinstance(scenes, list) or len(scenes) < 3:
        return False
    for cap, nar, _, _ in scenes[:3]:
        if len(cap.strip()) < 4 or len(nar.strip()) < 20:
            return False
    return True


def call_provider_once(candidate: dict, prompt: str) -> dict | None:
    provider = candidate["provider"]
    key = candidate["key"]

    if provider == "gemini":
        resp = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=18,
        )
        if resp.status_code == 429 or "quota" in resp.text.lower() or "resource_exhausted" in resp.text.lower():
            raise RuntimeError("QUOTA_EXHAUSTED")
        if not resp.ok:
            return None
        raw_txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    elif provider == "claude":
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json={
                "model": "claude-3-5-haiku-latest",
                "max_tokens": 700,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=18,
        )
        if resp.status_code == 429 or "credit" in resp.text.lower() or "rate_limit" in resp.text.lower():
            raise RuntimeError("QUOTA_EXHAUSTED")
        if not resp.ok:
            return None
        parts = resp.json().get("content") or []
        raw_txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict))

    elif provider == "groq":
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.65,
            },
            timeout=18,
        )
        if resp.status_code == 429 or "rate_limit" in resp.text.lower() or "tokens per day" in resp.text.lower():
            raise RuntimeError("QUOTA_EXHAUSTED")
        if not resp.ok:
            return None
        raw_txt = resp.json()["choices"][0]["message"]["content"]
    else:
        return None

    clean = raw_txt.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(clean)


EXHAUSTED_KEYS: set[str] = set()


def enhance_with_api(slot_index: int, fallback_title: str, fallback_desc: str, fallback_scenes: list, request_prompt: str = ""):
    safe_req = sanitize_text(request_prompt, max_len=140)
    prompt = (
        f"Buat konten video pendek psikologi slot #{slot_index + 1} dalam bahasa Indonesia yang hangat, jernih, dan relate. "
        f"Fokus tambahan: {safe_req or 'tidak ada'}. "
        "Kembalikan HANYA JSON valid: "
        '{"title": "...", "description": "...", "scenes": [{"cap": "...", "narration": "..."}, {"cap": "...", "narration": "..."}, {"cap": "...", "narration": "..."}]}. '
        "Judul memancing rasa ingin tahu tanpa clickbait murahan; deskripsi memakai sudut pandang 'kamu' seolah pembaca mengalaminya."
    )

    for cand in build_api_candidates():
        token_id = f"{cand['provider']}:{cand['key'][-6:]}"
        if token_id in EXHAUSTED_KEYS:
            continue
        try:
            parsed = call_provider_once(cand, prompt)
            if not isinstance(parsed, dict):
                continue
            t = sanitize_text(parsed.get("title", ""), 120)
            d = sanitize_text(parsed.get("description", ""), 450)
            sc_raw = parsed.get("scenes") or []
            merged = []
            for i, (_, _, mood, vis) in enumerate(fallback_scenes):
                item = sc_raw[i] if i < len(sc_raw) and isinstance(sc_raw[i], dict) else {}
                cap = sanitize_text(item.get("cap") or fallback_scenes[i][0], 70)
                nar = sanitize_text(item.get("narration") or fallback_scenes[i][1], 190)
                merged.append((cap, nar, mood, vis))

            if is_valid_quality_payload(t, d, merged):
                return t, d, merged
        except RuntimeError as err:
            if "QUOTA_EXHAUSTED" in str(err):
                EXHAUSTED_KEYS.add(token_id)
                print(f"[AUTO-SWITCH] {cand['label']} kuota/token harian habis -> pindah ke key/provider berikutnya")
        except Exception:
            continue

    # Jika semua key habis/gagal, tetap pakai naskah terkurasi agar kualitas tidak turun
    return fallback_title, fallback_desc, fallback_scenes
