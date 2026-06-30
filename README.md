# WaveMotes-Server

The **server side** of the [WaveMotes](https://github.com/CodeW4VE/WaveMotes) emote system:
the tooling that makes custom emotes show up for **everyone** on your Minecraft network,
even vanilla players with no mod, and bridge to and from Discord.

[WaveMotes](https://github.com/CodeW4VE/WaveMotes) (the client mod) renders emotes for the
player who has it. This side makes them work for the whole server.

## How the pieces fit

```
Discord guild emojis ──build_pack.py──► resource pack (PUA font)  ──► every client draws the emote
                     └─emote_map.json──► Styled Chat (:name: in-game) ──► everyone sees it, no mod
ChatBridge (Discord bot) ───────────────► :name: <-> <:name:id> across servers and Discord
```

1. **`build_pack.py`** pulls your guild's custom emojis and builds a resource pack whose font
   maps a private-use codepoint to each emote. Set it as the server `resource-pack`; clients
   draw the glyphs. This is what makes vanilla players (no mod) see the emotes.
2. **`inject_emoticons.py`** feeds the same emotes into [Styled Chat](https://modrinth.com/mod/styled-chat)
   so typing `:name:` in-game turns into the emote for *everyone*.
3. **[ChatBridge](https://github.com/CodeW4VE/ChatBridge)** (the Discord bot) carries the emotes
   between Minecraft and Discord, and across servers on the network, rewriting `:name:` to
   `<:name:id>` and back. That is the cross-server / Discord link.

Run the same emote set on every server + the bridge, and a `:tet:` typed anywhere shows up
everywhere, in-game and in Discord.

## Setup

```bash
cp config.example.json config.json     # fill in guild_id + a bot token in that guild
python build_pack.py                   # -> out/MineWaveEmotes.zip + out/SHA1 + out/emote_map.json
```

Host `out/MineWaveEmotes.zip` somewhere your players can download, then in each server's
`server.properties`:

```
resource-pack=https://your.host/MineWaveEmotes.zip
resource-pack-sha1=<contents of out/SHA1>
require-resource-pack=true
```

For in-game `:name:` (Fabric servers with Styled Chat):

```bash
python inject_emoticons.py /path/to/server/config/styled-chat.json out/emote_map.json
# then in-game:  styledchat reload
```

> **Updating emotes:** re-run `build_pack.py`, re-host the zip (change the URL or purge your
> CDN cache, a versioned filename is easiest), update `resource-pack-sha1`, re-run
> `inject_emoticons.py`, reload Styled Chat.

## Requirements & notes

- A **dedicated server or VPS** with file/plugin access. Locked-down shared hosts
  (Shockbyte, Aternos, etc.) can't host the resource pack or run the bridge.
- A Discord **bot token** that is a member of your guild (read emojis).
- In-game `:name:` needs [Styled Chat](https://modrinth.com/mod/styled-chat) (Fabric server-side).
- Discord <-> Minecraft needs [ChatBridge](https://github.com/CodeW4VE/ChatBridge).
- The shipped example values point at MineWave; swap in your own guild and host.

## Questions?

Ask in the [W4VE Discord](https://discord.gg/keyy8As). It's quick, and you're welcome to
dig into the code.

## License

[MIT](LICENSE). Part of [CodeW4VE](https://github.com/CodeW4VE).
