# Pop!_OS OLED Setup Guide

A comprehensive guide for setting up Pop!_OS with NVIDIA GPU and OLED TV/Monitor, including the **critical HDMI audio fix** for PipeWire distortion.

## Hardware This Guide Is For

- **GPU**: NVIDIA RTX 30/40 series (tested on RTX 3070)
- **Display**: LG OLED TV (tested on B3) or any OLED monitor via HDMI
- **Audio**: TV speakers or soundbar via eARC/ARC
- **OS**: Pop!_OS 24.04 LTS with COSMIC desktop

## The Problem This Solves

If you're experiencing **audio distortion/crackling** when using NVIDIA HDMI output on Linux with PipeWire, this guide has the fix. The issue is caused by PipeWire's SPA-ALSA adapter - we bypass it entirely.

## Quick Start

### 1. Clone this repo
```bash
git clone https://github.com/maxh33/pop-os-oled-setup
cd pop-os-oled-setup
```

### 2. Run the installer
```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

### 3. Restart PipeWire
```bash
systemctl --user restart pipewire pipewire-pulse wireplumber
```

### 4. Test audio
```bash
paplay /usr/share/sounds/freedesktop/stereo/complete.oga
```

## Documentation

| Doc | Description |
|-----|-------------|
| [HARDWARE.md](HARDWARE.md) | Full hardware specs and requirements |
| [02-nvidia-hdmi-audio.md](docs/02-nvidia-hdmi-audio.md) | **THE FIX** - HDMI audio distortion solution |
| [05-development-tools.md](docs/05-development-tools.md) | Dev environment setup (Node, Python, Docker, VSCodium, WakaTime) |
| [06-kitty-shortcuts.md](docs/06-kitty-shortcuts.md) | Kitty terminal shortcuts |
| [07-epson-l3150-printer.md](docs/07-epson-l3150-printer.md) | Epson L3150 printer/scanner setup |
| [08-voxtype-setup.md](docs/08-voxtype-setup.md) | VoxType speech-to-text setup |
| [09-gemini-setup.md](docs/09-gemini-setup.md) | Gemini AI CLI setup |
| [10-fzf-history-search.md](docs/10-fzf-history-search.md) | FZF fuzzy history search |
| [11-blesh-setup.md](docs/11-blesh-setup.md) | ble.sh syntax highlighting & auto-suggestions |
| [12-windows-docker-container.md](docs/12-windows-docker-container.md) | Windows Docker container setup |
| [13-openvpn-setup.md](docs/13-openvpn-setup.md) | OpenVPN configuration |
| [14-lg-buddy-setup.md](docs/14-lg-buddy-setup.md) | LG Buddy TV companion app |
| [15-wakatime-setup.md](docs/15-wakatime-setup.md) | WakaTime terminal & REPL tracking |
| [16-certificado-digital-setup.md](docs/16-certificado-digital-setup.md) | Certificado digital A1 (ICP-Brasil) no Brave/Chromium |
| [17-obs-localvocal-transcription.md](docs/17-obs-localvocal-transcription.md) | Transcrição de aulas: whisper.cpp Vulkan na RX 6400 (atual, sem CUDA) e OBS LocalVocal em CUDA (referência) |
| [18-wsl2-vmmem-freeze.md](docs/18-wsl2-vmmem-freeze.md) | WSL2 memory freeze fix and .wslconfig setup |
| [19-joiasmax-repricer-timer.md](docs/19-joiasmax-repricer-timer.md) | JoiasMax repricer systemd timer and service setup |
| [20-steam-gaming-setup.md](docs/20-steam-gaming-setup.md) | Steam/Proton install, GameMode integration, NTFS library reuse, 4K120 DSC limitation |
| [21-battlenet-diablo2-linux-setup.md](docs/21-battlenet-diablo2-linux-setup.md) | Battle.net on Lutris, black-screen/input Wine-build gotchas, NTFS library reuse, D2R + mods, GameMode/voxtype desync troubleshooting |
| [22-netcup-ssh-lockout-recovery.md](docs/22-netcup-ssh-lockout-recovery.md) | NetCup VPS SSH lockout recovery via VNC console |
| [23-wakapi-selfhost-cloudflare-tunnel.md](docs/23-wakapi-selfhost-cloudflare-tunnel.md) | Self-hosted Wakapi on Oracle ARM VPS via Cloudflare Tunnel, cert-based auth (no API token) |
| [24-lgtv-companion-windows-issue.md](docs/24-lgtv-companion-windows-issue.md) | LGTV Companion (Windows dual-boot counterpart to LG Buddy) — idle-blank screen-wake failure, workaround, open investigation |
| [25-antigravity-setup.md](docs/25-antigravity-setup.md) | Google Antigravity (AGY) CLI setup, rules & architecture |
| [28-whatsapp-business-tools-mcp.md](docs/28-whatsapp-business-tools-mcp.md) | Meta WhatsApp Business Tools MCP (oficial): instalação no Claude Code, OAuth, pré-requisitos, fluxo de número novo, cuidados |
| [29-youtube-transcript-skill.md](docs/29-youtube-transcript-skill.md) | Skill global youtube-transcript: legendas via yt-dlp (sem navegador), Chrome como plano B, causa da falha por janela oculta |
| [34-remote-access-ssh-tailscale-rustdesk.md](docs/34-remote-access-ssh-tailscale-rustdesk.md) | Acesso remoto sem supervisão: SSH + Tailscale, RustDesk no Wayland (portal), energia COSMIC |
| [35-nvidia-upgrade-black-screen-recovery.md](docs/35-nvidia-upgrade-black-screen-recovery.md) | Tela preta após `apt full-upgrade` (módulo NVIDIA 595 com userland 580), greeter sem monitor, Tailscale SSH `check` |
| [36-lg-buddy-wake-key-only.md](docs/36-lg-buddy-wake-key-only.md) | LG Buddy: acender a TV só com Shift/Ctrl (não com movimento do mouse), armadilhas do evdev e do systemd de usuário |
| [37-tela-sem-sinal-rx6400-edid.md](docs/37-tela-sem-sinal-rx6400-edid.md) | RX 6400 sem EDID na HDMI: `disconnected`, 640x480, forçar conector e `video=` no kernel |
| [39-cosmic-clipboard-manager.md](docs/39-cosmic-clipboard-manager.md) | COSMIC: histórico da área de transferência (applet), variável de data control e o que ela expõe |
| [40-printscreen-portal-boot.md](docs/40-printscreen-portal-boot.md) | COSMIC: Print Screen sem efeito após o boot (`PortalNotFound`, portal subiu sem tela) |

## Key Fix Summary

The HDMI audio distortion is fixed by adding this to WirePlumber config:

```lua
api.alsa.path = "hw:NVidia,3"
```

This bypasses PipeWire's buggy SPA-ALSA adapter and uses ALSA directly.

See [docs/02-nvidia-hdmi-audio.md](docs/02-nvidia-hdmi-audio.md) for full details.

## System Specs (Reference)

| Component | Version |
|-----------|---------|
| Pop!_OS | 24.04 LTS |
| Kernel | 6.17.9 |
| NVIDIA Driver | 580.119.02 |
| PipeWire | 1.5.84 |
| Desktop | COSMIC (Wayland) |

## Contributing

Found this helpful? Contributions welcome!

- Report issues
- Submit PRs for other OLED displays
- Share your configs

## License

MIT License - Use freely, share widely.

## Acknowledgments

- Pop!_OS / System76 team for COSMIC desktop
- The Linux audio community for PipeWire
- Everyone who helped debug this HDMI audio nightmare
