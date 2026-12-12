#!/usr/bin/env python3
"""Find a YouTube link for every song in setlist.md.

Needs yt-dlp:  pip install -U yt-dlp
Run:           python3 find_youtube_links.py

Writes, next to this script:
  youtube-links.md  - song, matched video title, channel, length, link (check this)
  youtube-urls.txt  - one link per line (feed to: yt-dlp -a youtube-urls.txt)

Re-running only searches for songs that have no link yet.
Links in overrides.json (same shape as .youtube-links.json) replace search results.
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIN_SECONDS, MAX_SECONDS = 100, 480  # skip shorts/teasers and hour-long mixes


def parse_setlist(path):
    """Yield (section, song) for every '- [ ] song' line."""
    section = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        m = re.match(r"\s*-\s*\[.\]\s*(.+)", line)
        if m:
            yield section, m.group(1).strip()


def to_query(song, suffix):
    if song.lower().startswith("an attan track"):
        return "Afghan attan studio recording"
    q = re.sub(r"\(from (.+?)\)", r"\1", song)   # "(from Queen)" -> "Queen"
    q = re.sub(r"[()–]", " ", q)
    q = re.sub(r"\bft\.", " ", q)
    q = re.sub(r"\s+", " ", q).strip()
    return f"{q} {suffix}".strip()


def search(query, candidates):
    """Return the best of the top results as a dict, or None."""
    out = subprocess.run(
        ["yt-dlp", f"ytsearch{candidates}:{query}", "--flat-playlist",
         "--dump-json", "--no-warnings"],
        capture_output=True, text=True)
    results = [json.loads(l) for l in out.stdout.splitlines() if l.strip()]
    if not results:
        if out.stderr.strip():
            print(f"  ! {query}: {out.stderr.strip().splitlines()[-1]}", file=sys.stderr)
        return None
    for r in results:  # first result with a song-like length
        if MIN_SECONDS <= (r.get("duration") or 0) <= MAX_SECONDS:
            return r
    return results[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--setlist", type=Path, default=HERE / "setlist.md")
    ap.add_argument("--suffix", default="audio",
                    help='added to every search (default "audio": avoids music-video '
                         'intros and skits; use "" for plain search)')
    ap.add_argument("--candidates", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--fresh", action="store_true", help="ignore earlier results")
    args = ap.parse_args()

    cache_path = HERE / ".youtube-links.json"
    cache = {} if args.fresh or not cache_path.exists() else json.loads(cache_path.read_text("utf-8"))
    songs = list(parse_setlist(args.setlist))
    picked = json.loads((HERE / "overrides.json").read_text("utf-8")) if (HERE / "overrides.json").exists() else {}
    todo = [s for _, s in songs if s not in cache and s not in picked]
    print(f"{len(songs)} songs, {len(todo)} to search")

    def work(song):
        r = search(to_query(song, args.suffix), args.candidates)
        print(("  ok   " if r else "  MISS ") + song)
        return song, r

    with ThreadPoolExecutor(args.jobs) as pool:
        for song, r in pool.map(work, todo):
            if r:
                cache[song] = {
                    "url": f"https://www.youtube.com/watch?v={r['id']}",
                    "title": r.get("title") or "",
                    "channel": r.get("channel") or r.get("uploader") or "",
                    "duration": int(r.get("duration") or 0),
                }
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), "utf-8")
    overrides_path = HERE / "overrides.json"  # hand-picked links win over search
    if overrides_path.exists():
        cache.update(json.loads(overrides_path.read_text("utf-8")))

    md, urls, missing, section = ["# Party set list: YouTube links", ""], [], [], None
    for sec, song in songs:
        if sec != section:
            section = sec
            md += ["", f"## {sec}", "", "| Song | Matched video | Channel | Length | Link |",
                   "|---|---|---|---|---|"]
        hit = cache.get(song)
        if not hit:
            missing.append(song)
            md.append(f"| {song} | NOT FOUND | | | |")
            continue
        d = hit["duration"]
        cell = lambda s: s.replace("|", "/")
        md.append(f"| {cell(song)} | {cell(hit['title'])} | {cell(hit['channel'])} "
                  f"| {d // 60}:{d % 60:02d} | {hit['url']} |")
        urls.append(hit["url"])
    (HERE / "youtube-links.md").write_text("\n".join(md) + "\n", "utf-8")
    (HERE / "youtube-urls.txt").write_text("\n".join(urls) + "\n", "utf-8")
    print(f"\nWrote youtube-links.md and youtube-urls.txt ({len(urls)} links)")
    if missing:
        print("No result for:\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    main()
