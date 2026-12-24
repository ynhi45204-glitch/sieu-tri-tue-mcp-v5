"""
Token Core v5 - Maximum Compression Engine
Tối ưu cực đại cho Claude Sonnet (và Grok)
"""

from __future__ import annotations
import hashlib, json, time, os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# ============================================================
# Cấu hình tối ưu cho Sonnet
# ============================================================
# Sonnet context lớn nhưng đắt → nén sớm và mạnh
DEFAULT_MAX_TOKENS = 200_000
WARN_RATIO = 0.55
AGGRESSIVE_RATIO = 0.70
CRITICAL_RATIO = 0.85

CACHE_DIR = Path(os.getenv("STT_CACHE") or Path.home() / ".sieu_tri_tue" / "cache")
MEMORY_DIR = Path(os.getenv("STT_MEMORY") or Path.home() / ".sieu_tri_tue" / "memory")
CHECKPOINT_DIR = Path(os.getenv("STT_CHECKPOINT") or Path.home() / ".sieu_tri_tue" / "checkpoints")

for d in (CACHE_DIR, MEMORY_DIR, CHECKPOINT_DIR):
    d.mkdir(parents=True, exist_ok=True)


def estimate_tokens(text: str) -> int:
    """Ước lượng token đơn giản (tiếng Việt + code)."""
    if not text:
        return 0
    # ~4 ký tự / token cho tiếng Anh, ~2-3 cho tiếng Việt
    return max(1, len(text) // 3)


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def short_ref(h: str) -> str:
    return f"ref:{h}"


def messages_to_text(messages: List[Dict[str, Any]]) -> str:
    parts = []
    for m in messages:
        role = m.get("role", "?")
        content = m.get("content", "")
        if isinstance(content, list):
            content = " ".join(str(c) for c in content)
        parts.append(f"{role}: {content}")
    return "\n".join(parts)


class ContentCache:
    def __init__(self, root: Path = CACHE_DIR):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, text: str, meta: Optional[Dict] = None) -> str:
        h = content_hash(text)
        path = self.root / f"{h}.json"
        data = {"content": text, "hash": h, "ts": time.time(), "meta": meta or {}}
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return h

    def get(self, h: str) -> Optional[str]:
        path = self.root / f"{h}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data.get("content")
        except Exception:
            return None

    def has(self, h: str) -> bool:
        return (self.root / f"{h}.json").exists()


cache = ContentCache()


class ProjectMemory:
    def __init__(self, root: Path = MEMORY_DIR):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.json"
        if not self.index_path.exists():
            self.index_path.write_text("[]", encoding="utf-8")

    def _load(self) -> List[Dict]:
        try:
            return json.loads(self.index_path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save(self, items: List[Dict]):
        self.index_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, category: str, content: str, tags: Optional[List[str]] = None) -> str:
        items = self._load()
        entry = {
            "id": content_hash(content + category + str(time.time())),
            "category": category,
            "content": content,
            "tags": tags or [],
            "ts": time.time(),
        }
        items.append(entry)
        self._save(items)
        return entry["id"]

    def search(self, query: str, limit: int = 5) -> List[Dict]:
        items = self._load()
        q = query.lower()
        scored = []
        for it in items:
            text = (it.get("content", "") + " " + it.get("category", "") + " " + " ".join(it.get("tags", []))).lower()
            score = sum(1 for w in q.split() if w in text)
            if score:
                scored.append((score, it))
        scored.sort(key=lambda x: -x[0])
        return [it for _, it in scored[:limit]]

    def summary(self, max_chars: int = 800) -> str:
        items = self._load()
        if not items:
            return ""
        parts = []
        total = 0
        for it in reversed(items):
            line = f"- [{it.get('category')}] {it.get('content', '')[:200]}"
            if total + len(line) > max_chars:
                break
            parts.append(line)
            total += len(line)
        return "\n".join(reversed(parts))


memory = ProjectMemory()


def ultra_summary(text: str, max_chars: int = 400) -> str:
    """Tóm tắt cực ngắn giữ ý chính."""
    if len(text) <= max_chars:
        return text
    # Lấy đầu + cuối
    head = text[: max_chars // 2]
    tail = text[-(max_chars // 2) :]
    return head.rstrip() + "\n…\n" + tail.lstrip()


def make_token_report(original: int, current: int, max_tokens: int = DEFAULT_MAX_TOKENS, extra: str = "") -> Dict:
    usage = round(100 * current / max_tokens, 1) if max_tokens else 0
    saved = original - current
    saved_pct = round(100 * saved / original, 1) if original else 0
    display = f"[TOKEN] {current}/{max_tokens} ({usage}%) | đã tiết kiệm {saved} token ({saved_pct}%)"
    if extra:
        display += f" | {extra}"
    return {
        "original": original,
        "current": current,
        "max_tokens": max_tokens,
        "usage_percent": usage,
        "saved": saved,
        "saved_percent": saved_pct,
        "display": display,
    }


def aggressive_compress(
    messages: List[Dict[str, Any]],
    mode: str = "aggressive",
    max_tokens: int = DEFAULT_MAX_TOKENS,
    keep_last: int = 4,
) -> Dict:
    """Nén mạnh messages, lưu chi tiết vào cache, trả về bản tóm tắt + ref."""
    original = estimate_tokens(messages_to_text(messages))
    limit = int(max_tokens * 0.75)

    new_msgs = list(messages)
    refs = []
    mem_summary = memory.summary()

    # Nén các message cũ (giữ keep_last tin cuối)
    to_compress = new_msgs[:-keep_last] if len(new_msgs) > keep_last else []
    keep = new_msgs[-keep_last:] if len(new_msgs) > keep_last else new_msgs

    for i, m in enumerate(to_compress):
        content = m.get("content", "")
        if isinstance(content, list):
            content = " ".join(str(c) for c in content)
        if not content or len(content) < 200:
            continue
        h = cache.put(content, meta={"role": m.get("role"), "idx": i})
        refs.append(h)
        if mode == "ultra":
            summary = ultra_summary(content, 180)
        else:
            summary = ultra_summary(content, 350)
        new_msgs[i] = {**m, "content": f"[TIN ĐÃ NÉN – ref={short_ref(h)}]\n{summary}"}

    # Inject memory nếu có
    if mem_summary and mode != "none":
        inject = {"role": "system", "content": f"[PROJECT MEMORY]\n{mem_summary}"}
        # chèn sau system đầu nếu có
        if new_msgs and new_msgs[0].get("role") == "system":
            new_msgs.insert(1, inject)
        else:
            new_msgs.insert(0, inject)

    new_tokens = estimate_tokens(messages_to_text(new_msgs))
    report = make_token_report(original, new_tokens, max_tokens=max_tokens, extra=f"mode={mode}")

    return {
        "messages": new_msgs,
        "refs": refs,
        "original_tokens": original,
        "new_tokens": new_tokens,
        "saved_percent": report["saved_percent"],
        "strategy": f"aggressive-{mode}",
        "memory_injected": bool(mem_summary),
        "over_limit": new_tokens > limit,
        "token_report": report,
        "display": report["display"],
        "note": "Dùng retrieve_content(ref) nếu cần chi tiết cũ. Project Memory đã được ưu tiên.",
    }


def check_and_suggest(messages: List[Dict[str, Any]], max_tokens: int = DEFAULT_MAX_TOKENS) -> Dict:
    """Proactive check – khuyến nghị mạnh + LUÔN báo token."""
    tokens = estimate_tokens(messages_to_text(messages))
    ratio = tokens / max_tokens if max_tokens else 0
    report = make_token_report(original=tokens, current=tokens, max_tokens=max_tokens)

    if ratio >= CRITICAL_RATIO:
        action = "critical"
        tool = "aggressive_compress"
        msg = "Context đang nguy hiểm. Nên gọi aggressive_compress(mode='ultra') ngay."
    elif ratio >= AGGRESSIVE_RATIO:
        action = "aggressive"
        tool = "aggressive_compress"
        msg = "Nên nén ngay với mode='aggressive'."
    elif ratio >= WARN_RATIO:
        action = "warning"
        tool = "aggressive_compress"
        msg = "Nên cân nhắc nén sớm để giữ headroom."
    else:
        action = "ok"
        tool = None
        msg = "Context còn tốt."

    return {
        "tokens": tokens,
        "max_tokens": max_tokens,
        "usage_percent": report["usage_percent"],
        "action": action,
        "recommended_tool": tool,
        "suggestion": msg,
        "token_report": report,
        "display": report["display"],
    }
