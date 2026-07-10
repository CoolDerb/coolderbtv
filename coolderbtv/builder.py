from __future__ import annotations
import json, re
from collections import Counter, defaultdict
from pathlib import Path
from coolderbtv.classifier import classify, removal_reason
from coolderbtv.config import load_config, project_root
from coolderbtv.models import Channel
from coolderbtv.playlists import assign_numbers, write_playlist
from coolderbtv.providers.m3u import fetch_url, parse_m3u
from coolderbtv.reports.html_report import write_html
from coolderbtv.scoring import score
from coolderbtv.intelligence.duplicate_ranker import choose_best
from coolderbtv.intelligence.provider_scores import calculate_provider_scores

def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "", value)

def _split_collection(channels, output_dir, collection_name, size):
    stem = f"CoolDerb_{_safe_name(collection_name)}"
    for old in output_dir.glob(f"{stem}_Part*.m3u"):
        old.unlink()
    outputs = []
    if len(channels) <= size:
        path = output_dir / f"{stem}.m3u"
        write_playlist(path, channels, f"CoolDerbTV {collection_name}")
        return [path]
    single = output_dir / f"{stem}.m3u"
    if single.exists():
        single.unlink()
    for part, start in enumerate(range(0, len(channels), size), start=1):
        chunk = channels[start:start+size]
        path = output_dir / f"{stem}_Part{part}.m3u"
        write_playlist(path, chunk, f"CoolDerbTV {collection_name} Part {part}")
        outputs.append(path)
    return outputs

def build(config_path: str | None = None) -> dict:
    cfg = load_config(config_path)
    output_dir = project_root() / cfg.get("output_dir", "output")
    output_dir.mkdir(parents=True, exist_ok=True)

    imported = []
    fetch_errors = []
    for source in cfg.get("sources", []):
        if not source.get("enabled", True):
            continue
        try:
            imported.extend(parse_m3u(fetch_url(source["url"]), source["name"]))
        except Exception as exc:
            fetch_errors.append({"provider": source["name"], "error": str(exc)})

    disabled = {x.lower() for x in cfg.get("collections", {}).get("disabled_categories", ["Government"])}
    removed = Counter()
    filtered = []
    favorites = cfg.get("favorites", [])

    for channel in imported:
        classify(channel)
        if channel.category.lower() in disabled:
            removed[f"category:{channel.category}"] += 1
            continue
        reason = removal_reason(channel, cfg)
        if reason:
            removed[reason] += 1
            continue
        channel.score = score(channel, favorites)
        filtered.append(channel)

    groups = defaultdict(list)
    for channel in filtered:
        if channel.logical_key:
            groups[channel.logical_key].append(channel)

    try:
        provider_results = calculate_provider_scores()
        provider_scores = {
            result.provider: result.score
            for result in provider_results
        }
    except FileNotFoundError:
        provider_scores = {}

    winners = []
    duplicate_groups = 0
    intelligence_selections = 0

    for candidates in groups.values():
        if len(candidates) > 1:
            duplicate_groups += 1

            known_provider_scores = {
                channel.provider: provider_scores[channel.provider]
                for channel in candidates
                if channel.provider in provider_scores
            }

            if known_provider_scores:
                winner = choose_best(candidates, provider_scores)
                intelligence_selections += 1
            else:
                candidates.sort(
                    key=lambda channel: (
                        -channel.score,
                        channel.name.lower(),
                        channel.provider.lower(),
                    )
                )
                winner = candidates[0]
        else:
            winner = candidates[0]

        winners.append(winner)

    adult_separate = cfg.get("filters", {}).get("adult_separate_playlist", True)
    after_dark = [c for c in winners if c.adult]
    normal = [c for c in winners if not (adult_separate and c.adult)]
    assign_numbers(normal)
    assign_numbers(after_dark)

    default_groups = {
        "News": ["News"],
        "Sports": ["Sports"],
        "Movies": ["Movies"],
        "ClassicTV": ["Classic TV"],
        "Entertainment": ["Entertainment","Comedy","Reality","Crime","Game Shows","Anime","Seasonal"],
        "Lifestyle": ["Food","Travel","Home & DIY","Auto"],
        "Kids": ["Kids"],
        "Music": ["Music"],
        "Science": ["Science"],
    }
    collection_map = cfg.get("collections", {}).get("groups", default_groups)
    size = int(cfg.get("limits", {}).get("max_per_playlist", 500))
    outputs = []
    counts = {}

    for name, categories in collection_map.items():
        subset = [c for c in normal if c.category in set(categories)]
        subset.sort(key=lambda c: (-c.score, c.name.lower()))
        if subset:
            counts[name] = len(subset)
            outputs.extend(_split_collection(subset, output_dir, name, size))

    if after_dark:
        after_dark.sort(key=lambda c: (-c.score, c.name.lower()))
        counts["AfterDark"] = len(after_dark)
        outputs.extend(_split_collection(after_dark, output_dir, "AfterDark", size))

    for obsolete in output_dir.glob("CoolDerb_Master*.m3u"):
        obsolete.unlink()

    report = {
        "version": "0.9.1",
        "mode": "collections",
        "input_channels": len(imported),
        "after_filtering": len(filtered),
        "logical_channel_groups": len(groups),
        "duplicate_groups": duplicate_groups,
        "intelligence_selections": intelligence_selections,
        "total_collection_channels": sum(counts.values()),
        "after_dark_channels": len(after_dark),
        "categories": dict(Counter(c.category for c in normal)),
        "collections": counts,
        "removed": dict(removed),
        "fetch_errors": fetch_errors,
        "playlist_parts": [p.name for p in outputs],
    }
    (output_dir / "build_report.json").write_text(json.dumps(report, indent=2))
    write_html(output_dir / "build_report.html", report)
    return report
