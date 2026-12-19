"""Refreshes data/stats.json and data/releases.json. Standard library only.

A source that fails keeps its last known value, so the picture never goes blank.
"""
import json, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
API = "https://ff-api.kyeonghoautomation.com/api/v1/tracks"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UC9_B4bV4RCfqFOi0Rk1Im6w"
VISITS = "https://komarev.com/ghpvc/?username=highsoul-studio"
KST = timezone(timedelta(hours=9))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode()


def tracks():
    page = json.loads(get(f"{API}?limit=10")); out = page["tracks"]
    while len(out) < page["total"]:
        more = json.loads(get(f"{API}?limit=10&offset={len(out)}"))["tracks"]
        if not more: raise ValueError("catalog ended early")
        out += more
    return out


def feed_dates(xml):
    """Video id -> release day in Korea, from the channel's public feed."""
    return {i: datetime.fromisoformat(d).astimezone(KST).date().isoformat()
            for i, d in re.findall(r"<entry>.*?<yt:videoId>(.*?)</yt:videoId>.*?<published>(.*?)</published>", xml, re.S)}


def visits(svg):
    return int(re.findall(r">([\d,]+)</text>", svg)[-1].replace(",", ""))


def main(count_visits):
    stats = json.loads((DATA / "stats.json").read_text()) if (DATA / "stats.json").exists() else {"visits": 0}
    releases = json.loads((DATA / "releases.json").read_text())
    try:
        all_tracks = tracks(); ids = {t["id"] for t in all_tracks}
        stats["tracks"] = len(ids); stats["seconds"] = sum(t["duration_seconds"] for t in all_tracks)
        releases.update({i: d for i, d in feed_dates(get(FEED)).items() if i in ids and i not in releases})
        releases = {i: d for i, d in releases.items() if i in ids}
        if ids - releases.keys(): print("no release day yet:", sorted(ids - releases.keys()))
    except Exception as e: print("music numbers kept:", e, file=sys.stderr)
    if count_visits:
        try: stats["visits"] = visits(get(VISITS))
        except Exception as e: print("visits kept:", e, file=sys.stderr)
    stats["day"] = datetime.now(KST).date().isoformat()
    (DATA / "stats.json").write_text(json.dumps(stats, indent=1) + "\n")
    (DATA / "releases.json").write_text(json.dumps(dict(sorted(releases.items(), key=lambda kv: (kv[1], kv[0]))), indent=0) + "\n")
    print(stats, len(releases), "dated")


if __name__ == "__main__":
    assert visits('<text x="1">Profile views</text><text>1,204</text>') == 1204
    assert feed_dates("<entry><yt:videoId>a</yt:videoId><published>2026-12-18T23:00:00+00:00</published></entry>") == {"a": "2026-12-19"}
    main(count_visits="--no-visits" not in sys.argv)
