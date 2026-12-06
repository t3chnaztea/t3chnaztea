## Retro ports and home lab tools

Stuff I build for my own setup: real Sega hardware on a CRT, a retro arcade cabinet, a TrueNAS/Plex media server, a multi-VLAN network, a smart home and a rack that needs to stay quiet. All documented. All things I actually run.

### Apple TV
- **[SpiteTV](https://spitetv.com)**: '90s cable channel guide for your Plex, Jellyfin or Emby library on Apple TV. Flip through your own movies and shows like it's 1998. Free on the App Store (v1.3.3).

### Retro game ports
- **[sonic-cd-saturn](https://github.com/t3chnaztea/sonic-cd-saturn)**: Unofficial native Sega Saturn port of Sonic CD (1993). Game logic rewritten in C for the SH-2, no Sega CD emulation. All seven zones, time travel and both endings. A browser patcher builds it from your own discs. Current release [v0.083](https://github.com/t3chnaztea/sonic-cd-saturn/releases/tag/v0.083).
- **[snatcher-saturn](https://github.com/t3chnaztea/snatcher-saturn)**: The English Sega CD Snatcher as a native Saturn game. English voices, Sega CD soundtrack, Stunner light gun support. Patch your own disc in the [browser](https://t3chnaztea.github.io/snatcher-saturn/). All three acts finished in Beetle Saturn. Console tests pending.
- **[snatcher-uncut-segacd](https://github.com/t3chnaztea/snatcher-uncut-segacd)**: Snatcher Patcher. Pick your own restorations for the English Sega CD release: the PC Engine gore, the Outer Heaven cameos, the Japanese dates. Bring your own disc dump.
- **[port-any-game-anywhere](https://github.com/t3chnaztea/port-any-game-anywhere)**: Agent skill for faithful retro game ports. It grew out of the Sonic CD port: plan the work, guide the agent, check what it builds. Development preview.

### Batocera / retro arcade
- **[batocera-toolbox](https://github.com/t3chnaztea/batocera-toolbox)**: Gamepad-driven utility menu: backup/restore, ROM audit, 1G1R dedup, version-aware BIOS check, shaders, run-ahead, RetroAchievements, crash logs.
- **[batocera-skills](https://github.com/t3chnaztea/batocera-skills)**: Agent skills + Claude Code plugin for running a Batocera cabinet with a coding agent: SSH ops, ROM/gamelist curation, shaders and bezels, performance tuning, maintenance.
- **[batocera-holidays](https://github.com/t3chnaztea/batocera-holidays)**: Config-driven seasonal ROM rotation. Un-hides themed games in season so attract mode shows them, re-hides them after.

### Network
- **[unifi-skills](https://github.com/t3chnaztea/unifi-skills)**: Agent skills + Claude Code plugin for running a UniFi network over its local API: auth lanes and the endpoint map, zone-based firewall, the slow Wi-Fi diagnostic ladder, client/VLAN moves, and building your own site map.

### Home server
- **[arr-stack-skills](https://github.com/t3chnaztea/arr-stack-skills)**: Agent skills + Claude Code plugin for running a Radarr/Sonarr media stack with a coding agent: API doctrine and the container-path trap, quality profiles and the setting that causes endless upgrade storms, monitoring drift and guarded deletes, the search-to-import chain, and the grab decisions that make your player transcode.
- **[home-assistant-skills](https://github.com/t3chnaztea/home-assistant-skills)**: Agent skills + Claude Code plugin for running a Home Assistant smart home with a coding agent: SSH/REST connection doctrine, instance mapping, verified automations, price- and LLM-driven triggers.
- **[dell-ipmi-fan-control](https://github.com/t3chnaztea/dell-ipmi-fan-control)**: Temperature-based IPMI fan control for Dell PowerEdge. Quiet your R-series in a closet.
- **[plex-preroll-roulette](https://github.com/t3chnaztea/plex-preroll-roulette)**: Weighted-random Plex pre-roll bumpers: every so often it arms a surprise movie intro (FBI warning, feature presentation, countdown).

### PlayStation
- **[awesome-psnstats](https://github.com/t3chnaztea/awesome-psnstats)**: Export your PS4/PS5 play history to CSV/JSON and build an LLM-ready taste profile: per-game enjoyment scores, five player traits, a `preferences.json` and starter prompts. Local-first CLI. Your NPSSO never leaves your machine (`pipx install awesome-psnstats`).
- **[awesome-psn-skills](https://github.com/t3chnaztea/awesome-psn-skills)**: Agent skills + Claude Code plugin for reading that export with a coding agent: refresh the export, read your taste profile, triage your backlog (return vs drop), and rank your wishlist by what you'll actually finish.

### Desktop
- **[fastfetch-macos-gradient-hud](https://github.com/t3chnaztea/fastfetch-macos-gradient-hud)**: macOS fastfetch HUD with per-cell gradient usage/temp bars, rainbow volume and now-playing. One cached spawn feeds six live readings.
