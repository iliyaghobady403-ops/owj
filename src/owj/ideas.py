"""Turn ranked trends into concrete content ideas for creators."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable

from owj.models import ContentIdea, Momentum, Platform, TrendItem

_WORD = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)

FA_STOP = {
    "و", "در", "به", "از", "که", "این", "را", "با", "برای", "یک", "تا", "هم",
    "یا", "بر", "آن", "می", "ها", "های", "چی", "چه", "چطور", "چگونه", "چرا",
}
EN_STOP = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "with", "is",
    "are", "was", "be", "this", "that", "it", "your", "my", "our", "you", "i",
    "we", "how", "why", "what", "when", "who",
}


def _has_persian(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06FF" for ch in text)


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in _WORD.findall(text or "")]


def _cluster_key(item: TrendItem) -> str:
    tags = [t.lower().lstrip("#") for t in item.raw.hashtags if t]
    if tags:
        return tags[0]
    words = [w for w in _tokens(item.raw.title) if w not in FA_STOP and w not in EN_STOP and len(w) > 2]
    return words[0] if words else (item.raw.platform.value + "-general")


def _format_for(platform: Platform, persian: bool) -> tuple[str, str]:
    if platform is Platform.YOUTUBE:
        return ("YouTube Short" if True else "YouTube video", "30–60s Short or 8–12 min long-form")
    if platform is Platform.TIKTOK:
        return ("TikTok", "21–34s vertical")
    return ("Instagram Reel", "15–30s vertical")


def generate_ideas(
    items: Iterable[TrendItem],
    *,
    query: str = "",
    language: str = "auto",
    max_ideas: int = 8,
) -> list[ContentIdea]:
    buckets: dict[str, list[TrendItem]] = defaultdict(list)
    for it in items:
        buckets[_cluster_key(it)].append(it)

    # Prefer rising / peaking clusters, then by average score.
    ranked_clusters = sorted(
        buckets.items(),
        key=lambda kv: (
            sum(1 for x in kv[1] if x.momentum in {Momentum.RISING, Momentum.PEAKING}),
            sum(x.score for x in kv[1]) / max(len(kv[1]), 1),
        ),
        reverse=True,
    )

    ideas: list[ContentIdea] = []
    for cluster, rows in ranked_clusters:
        if len(ideas) >= max_ideas:
            break
        top = sorted(rows, key=lambda x: x.score, reverse=True)[:4]
        platform = Counter(r.raw.platform for r in top).most_common(1)[0][0]
        persian = language == "fa" or (language == "auto" and any(_has_persian(r.raw.title) for r in top))
        fmt, length = _format_for(platform, persian)

        tags = []
        for r in top:
            tags.extend(t.lstrip("#") for t in r.raw.hashtags)
        tag_counts = Counter(t for t in tags if t)
        top_tags = [t for t, _ in tag_counts.most_common(6)]
        sounds = [r.raw.sound for r in top if r.raw.sound][:3]
        evidence = [r.raw.url for r in top if r.raw.url][:4]
        avg_score = sum(r.score for r in top) / max(len(top), 1)
        rising_n = sum(1 for r in top if r.momentum is Momentum.RISING)

        if persian:
            title_angles = [
                f"۳ اشتباه رایج دربارهٔ {cluster} که هنوز تکرار می‌شه",
                f"قبل و بعد: {cluster} در کمتر از ۳۰ ثانیه",
                f"من {cluster} رو این‌جوری می‌سازم — قدم‌به‌قدم",
            ]
            hooks = [
                f"اگه {cluster} برات کار نمی‌کنه، اینو ببین…",
                f"کسی بهت نگفته دربارهٔ {cluster}:",
                f"کات اول رو این‌جوری بزن تا سیو بخوره — {cluster}",
            ]
            why = (
                f"میانگین امتیاز ترند {avg_score:.0f}/100 روی {platform.label}؛ "
                f"{rising_n} مورد در حالت rising. خوشهٔ «{cluster}»."
            )
            if query:
                why += f" فیلتر کوئری: «{query}»."
        else:
            title_angles = [
                f"3 mistakes creators still make with {cluster}",
                f"Before / after: {cluster} in under 30 seconds",
                f"How I build {cluster} — step by step",
            ]
            hooks = [
                f"If {cluster} isn't working for you, watch this…",
                f"Nobody tells you this about {cluster}:",
                f"Cut your first frame like this — {cluster}",
            ]
            why = (
                f"Average trend score {avg_score:.0f}/100 on {platform.label}; "
                f"{rising_n} rising. Cluster «{cluster}»."
            )
            if query:
                why += f" Query filter: «{query}»."

        ideas.append(
            ContentIdea(
                cluster=cluster,
                platform=platform,
                format=fmt,
                length_hint=length,
                title_angles=title_angles,
                hook_ideas=hooks,
                hashtags=top_tags,
                sounds=sounds,
                why=why,
                evidence_urls=evidence,
            )
        )
    return ideas
