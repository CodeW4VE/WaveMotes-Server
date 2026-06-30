#!/usr/bin/env python3
"""Inject the emotes into a Styled Chat config so `:name:` works in-game.

[Styled Chat](https://modrinth.com/mod/styled-chat) (Fabric, server-side) turns
`:name:` typed in chat into the glyph, so everyone on the server sees the emote,
not just whoever has the WaveMotes client mod. This reads the emote_map.json
produced by build_pack.py and writes every emote as an emoticon (exact Discord
name + a lowercase alias), then turns on emoticon auto-completion.

Usage:
    python inject_emoticons.py <path/to/styled-chat.json> [path/to/emote_map.json]

A .bak copy of the Styled Chat config is made before writing. Reload in-game
with `styledchat reload` (no restart needed).
"""
import json
import shutil
import sys
import time
import os


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cfg_path = sys.argv[1]
    map_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join('out', 'emote_map.json')

    cfg = json.load(open(cfg_path, encoding='utf-8'))
    emap = json.load(open(map_path, encoding='utf-8'))

    em = cfg.setdefault('default', {}).setdefault('emoticons', {})
    added = 0
    for name, v in emap.items():
        ch = v['char']
        em[name] = ch                     # exact Discord name (e.g. Tet, PAIN)
        lc = name.lower()
        if lc not in em:                  # lowercase alias (:tet:, :pain:)
            em[lc] = ch
            added += 1
        added += 1

    cfg.setdefault('auto_completion', {})['emoticons'] = True

    shutil.copy(cfg_path, cfg_path + '.bak-emotes-' + time.strftime('%Y%m%d'))
    json.dump(cfg, open(cfg_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('emoticons keys now:', len(em), '| added entries:', added)


if __name__ == '__main__':
    main()
