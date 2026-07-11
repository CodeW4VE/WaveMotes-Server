#!/bin/bash
# WaveMotes-Server: publish the emote manifest + PNGs to your web root.
#
# The publisher (emote_publisher.py, or your bot's on_guild_emojis_update)
# writes manifest.json + the PNGs into a "publish_dir". This script mirrors that
# directory to the folder your web server serves, so the client mod can fetch
#   https://<your-host>/emotes/manifest.json
#
# If your bot runs in a container that can't write to the web root directly,
# run this on the host from cron (e.g. every minute):
#   * * * * * /path/to/sync_pub_to_web.sh >/dev/null 2>&1
#
# Cloudflare / CDN note: the client requests manifest.json with a ?t= cache-bust
# that rotates every ~5 minutes, so you don't need to purge the CDN by hand.

SRC="/path/to/publish_dir/"          # publish_dir from config.json (trailing slash)
DST="/var/www/your-host/emotes/"     # a folder your web server serves

[ -d "$SRC" ] || exit 0
mkdir -p "$DST"
rsync -a --delete "$SRC" "$DST"
