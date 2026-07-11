#!/usr/bin/env python3
"""WaveMotes-Server: live emote publisher (v2.0).

Fetches a Discord guild's custom emojis, keeps an append-only registry with
stable codepoints, and writes a ``manifest.json`` + the emote PNGs that the
WaveMotes client mod downloads to render new emotes **without a mod update**.
It also (re)writes ``emote_map.json`` for the Discord<->Minecraft chat bridge.

Design notes
------------
* **Append-only, keyed by Discord emoji id.** Each emoji gets a Private-Use-Area
  codepoint (U+E000+) the first time it is seen and *never* loses it. Renames
  keep the codepoint (the id is stable); removed emojis are marked inactive and
  their codepoint is retired, never reused. This keeps old chat messages and any
  client that embedded an older set consistent.
* **Animated emojis render as their first frame** (bitmap fonts in Minecraft
  can't animate); they are still published so names/bridge work.
* The client mod fetches ``manifest.json`` and only pulls textures for
  codepoints it does not already embed, so the payload stays small.

Run it one-shot from cron, or call :func:`publish` from your bot's
``on_guild_emojis_update`` handler (pass the already-fetched emoji list to skip
the REST call). Nothing here is MineWave-specific: point ``config.json`` at your
own guild.
"""

import hashlib
import json
import os
import urllib.request

PUA_START = 0xE000
USER_AGENT = "WaveMotes-Server (https://github.com/CodeW4VE/WaveMotes, 2.0)"


def load_config(path="config.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fetch_guild_emojis(guild_id, token):
    """GET the guild's custom emojis via the Discord REST API.

    The ``User-Agent`` header is mandatory or Discord replies 403.
    """
    url = "https://discord.com/api/v10/guilds/{}/emojis".format(guild_id)
    req = urllib.request.Request(
        url, headers={"Authorization": "Bot " + token, "User-Agent": USER_AGENT}
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def _load_registry(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(tmp, path)


def _next_codepoint(reg):
    used = set()
    for v in reg.values():
        cp = v.get("codepoint", "")
        if isinstance(cp, str) and cp.startswith("U+"):
            try:
                used.add(int(cp[2:], 16))
            except ValueError:
                pass
    cp = PUA_START
    while cp in used:
        cp += 1
    return cp


def _download_png(emoji_id, dest):
    """Download an emoji as a static PNG (first frame, even for animated ones)."""
    url = "https://cdn.discordapp.com/emojis/{}.png?size=64".format(emoji_id)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read()
    tmp = dest + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, dest)


def _write_outputs(reg, cfg):
    """Write emote_map.json (bridge) + manifest.json and PNGs (client mod)."""
    active = [(eid, v) for eid, v in reg.items() if v.get("active", True)]

    # emote_map.json: name -> {char, codepoint, id, animated, file}
    emap = {}
    for eid, v in active:
        cp = int(v["codepoint"][2:], 16)
        emap[v["name"]] = {
            "char": chr(cp),
            "codepoint": v["codepoint"],
            "id": eid,
            "animated": v.get("animated", False),
            "file": v["name"].lower() + ".png",
        }
    _atomic_json(cfg["emote_map_path"], emap)

    # manifest.json + PNGs
    pub = cfg["publish_dir"]
    os.makedirs(pub, exist_ok=True)
    emotes = []
    for eid, v in active:
        fname = v["name"].lower() + ".png"
        emotes.append({
            "name": v["name"],
            "codepoint": v["codepoint"],
            "animated": v.get("animated", False),
            "file": fname,
        })
        dest = os.path.join(pub, fname)
        if not os.path.exists(dest):
            try:
                _download_png(eid, dest)
            except Exception as ex:  # noqa: BLE001 - keep publishing the rest
                print("[emotes] png download failed for", eid, ex)
    emotes.sort(key=lambda e: e["codepoint"])
    payload = json.dumps(emotes, ensure_ascii=False, sort_keys=True)
    version = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:12]
    _atomic_json(os.path.join(pub, "manifest.json"),
                 {"version": version, "count": len(emotes), "emotes": emotes})
    return version


def publish(cfg, emojis=None):
    """Update the registry from the guild and (re)write all outputs.

    :param cfg: parsed config dict.
    :param emojis: optional pre-fetched emoji list (e.g. from a bot event); if
        ``None`` the emojis are fetched via the REST API using the token.
    :returns: ``(changed, version)`` - whether the set changed and the manifest
        version hash.
    """
    if emojis is None:
        emojis = fetch_guild_emojis(cfg["guild_id"], cfg["bot_token"])

    reg = _load_registry(cfg["registry_path"])
    seen = set()
    changed = False
    for e in emojis:
        eid = str(e["id"] if isinstance(e, dict) else e.id)
        name = e["name"] if isinstance(e, dict) else e.name
        animated = bool(e["animated"] if isinstance(e, dict) else e.animated)
        seen.add(eid)
        entry = reg.get(eid)
        if entry is None:
            cp = _next_codepoint(reg)
            reg[eid] = {"name": name, "codepoint": "U+{:04X}".format(cp),
                        "animated": animated, "active": True}
            changed = True
        elif (entry.get("name") != name or entry.get("animated") != animated
              or not entry.get("active", True)):
            entry.update(name=name, animated=animated, active=True)
            changed = True
    for eid, entry in reg.items():
        if eid not in seen and entry.get("active", True):
            entry["active"] = False
            changed = True

    if changed:
        _atomic_json(cfg["registry_path"], reg)
    version = _write_outputs(reg, cfg)
    return changed, version


if __name__ == "__main__":
    config = load_config()
    did_change, ver = publish(config)
    print("published manifest {} ({})".format(
        ver, "changed" if did_change else "no change"))
