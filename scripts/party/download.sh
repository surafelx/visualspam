#!/usr/bin/env bash
# Download every link in youtube-urls.txt as a 320 kbps MP3 into ./songs
# Needs yt-dlp and ffmpeg. Re-running skips songs already downloaded.
set -euo pipefail
cd "$(dirname "$0")"
yt-dlp -a youtube-urls.txt \
  --no-playlist \
  -f bestaudio \
  -x --audio-format mp3 --audio-quality 320K \
  --embed-metadata \
  --download-archive songs/.downloaded.txt \
  --ignore-errors \
  -o "songs/%(title)s.%(ext)s"
