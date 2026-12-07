# LG Buddy Setup

LG Buddy automatically controls an LG WebOS TV used as a computer monitor. It turns the TV on/off in response to system events (startup, shutdown, sleep, wake, screen idle/resume).

> Windows dual-boot side uses a different app (**LGTV Companion**) for the same job — see [24-lgtv-companion-windows-issue.md](24-lgtv-companion-windows-issue.md) for its idle-blank screen-wake failure and current status.

**Repository:** https://github.com/maxh33/LG_Buddy

## Features

- **Screen idle/resume:** Turns TV off after idle timeout, turns back on when user returns
- **Sleep/wake:** Turns TV off on suspend, restores on wake
- **Startup/shutdown:** Turns TV on at boot, off at shutdown
- **HDMI input gating:** Only acts when TV is on the configured HDMI input (e.g., HDMI_4). Leaves TV alone when watching other sources (console, streaming stick, etc.)

## Prerequisites

```bash
sudo apt-get install -y python3-venv python3-pip wakeonlan swayidle
```

## Installation

```bash
cd ~/LG_Buddy
./install.sh    # Interactive - prompts for TV IP, MAC, HDMI input
```

Or manual setup:

```bash
# 1. Create Python venv and install bscpylgtv
sudo python3 -m venv /usr/bin/LG_Buddy_PIP
sudo /usr/bin/LG_Buddy_PIP/bin/pip install bscpylgtv

# 2. Copy scripts
sudo cp bin/LG_Buddy_* /usr/bin/
sudo chmod +x /usr/bin/LG_Buddy_*
sudo cp bin/LG_Buddy_sleep /etc/NetworkManager/dispatcher.d/pre-down.d/
sudo chmod +x /etc/NetworkManager/dispatcher.d/pre-down.d/LG_Buddy_sleep

# 3. Enable systemd services
sudo cp systemd/LG_Buddy.service systemd/LG_Buddy_wake.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable LG_Buddy.service LG_Buddy_wake.service

# 4. Enable user screen monitor service
mkdir -p ~/.config/systemd/user/
cp systemd/LG_Buddy_screen.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now LG_Buddy_screen.service
```

## Configuration

Edit the variables at the top of each script in `bin/` (or use `configure.sh`):

| Variable | Example | Used In |
|----------|---------|---------|
| `tv_ip` | `<TV_IP>` | All scripts |
| `tv_mac` | `84:90:0A:64:10:68` | Screen_On, Startup |
| `input` | `HDMI_4` | All scripts |

Set `IDLE_TIMEOUT` in `LG_Buddy_Screen_Monitor` to match your desktop screen blank timeout.

## TV Requirements

- **TV Settings > General > Devices > External Devices > Turn on via Wi-Fi** must be **ON**
- **Quick Start+** recommended for faster wake times
- Static IP or DHCP reservation recommended

## HDMI Input Gating

Scripts only act when the TV is on the configured HDMI input. This prevents disrupting content on other inputs.

### How it works

1. **Screen_Off / sleep / Shutdown** call `bscpylgtvcommand get_input` before acting
   - Returns `com.webos.app.hdmi4` when on HDMI 4
   - If TV is on a different input → skip
   - If `get_input` fails (TV off/unreachable) → proceed anyway (safe default, `power_off` is idempotent)

2. **Screen_On / Startup** use a state file instead of querying (TV may be off):
   - State file: `/run/user/1000/lg_buddy/screen_off_by_us` (tmpfs, auto-cleaned on reboot)
   - Screen_Off/sleep create the file when they turn TV off
   - Screen_On/Startup check for the file — only act if it exists, then remove it

### State file protocol

```
Writers:    Screen_Off, sleep (create when they turn TV off)
Readers:    Screen_On, Startup (consume and remove)
Cleanup:    Automatic on reboot (tmpfs), Screen_Off "other input" branch
```

## Updating Scripts

After editing scripts in the repo:

```bash
sudo cp bin/LG_Buddy_Screen_Off bin/LG_Buddy_Screen_On bin/LG_Buddy_Startup bin/LG_Buddy_Shutdown /usr/bin/
sudo cp bin/LG_Buddy_sleep /etc/NetworkManager/dispatcher.d/pre-down.d/
sudo chmod +x /usr/bin/LG_Buddy_Screen_Off /usr/bin/LG_Buddy_Screen_On /usr/bin/LG_Buddy_Startup /usr/bin/LG_Buddy_Shutdown /etc/NetworkManager/dispatcher.d/pre-down.d/LG_Buddy_sleep
systemctl --user restart LG_Buddy_screen.service
```

## Troubleshooting

```bash
# Check current TV input
/usr/bin/LG_Buddy_PIP/bin/bscpylgtvcommand <tv_ip> get_input

# Check state file
ls -la /run/user/1000/lg_buddy/

# View screen monitor logs
journalctl --user -u LG_Buddy_screen.service -f

# Test idle detection
swayidle -w timeout 10 'echo IDLE' resume 'echo RESUMED'
```

## Known Issues & Firmware Compatibility

### LG webOS Firmware Update (Blacklisted Certificate / 401 & 403 Errors)

In mid-2026, LG pushed firmware updates to webOS TVs that blacklisted the legacy RSA test certificate and signed manifest (`com.lge.test`) embedded by default in older versions of `bscpylgtv` (e.g. 0.5.0).

#### Symptoms
- The TV rejects pairing or authentication during the WebSocket handshake:
  ```json
  {"type":"error","id":"register_0","error":"403 Pairing rejected: blacklisted certificate detected"}
  ```
- All subsequent commands fail with:
  ```text
  bscpylgtv.exceptions.PyLGTVCmdError: {'type': 'error', 'id': 0, 'error': '401 insufficient permissions (not registered)'}
  ```
- **Real-world consequence:** `LG_Buddy_Screen_Off` fails silently on idle. The PC suspends video output (DPMS off), but the TV stays powered on without signal and eventually triggers its native OLED screensaver (fireworks / gallery / clock).

#### Solution (Unsigned / Compatibility Manifest)
1. Use `bscpylgtv` >= 0.5.4.
2. Strip the `signatures` and `signed` blocks from the registration manifest (or use `-m manifest-comp.json`), keeping standard unprivileged permissions (`CONTROL_POWER`, `CONTROL_TV_SCREEN`, `READ_RUNNING_APPS`, `READ_INPUT_DEVICE_LIST`, etc.).
3. The TV accepts the existing client pairing key immediately without prompts, restoring full control of `power_off`, `get_input`, and `set_input`.

#### User-Space Architecture (Rootless Screen Monitor)
To avoid modifying `/usr/bin/` and keep the desktop screen monitor self-contained:
1. Virtual environment in `~/.local/share/lg-buddy-venv`:
   ```bash
   uv venv ~/.local/share/lg-buddy-venv
   uv pip install --python ~/.local/share/lg-buddy-venv/bin/python bscpylgtv==0.5.4
   ```
2. Strip signatures in `~/.local/share/lg-buddy-venv/lib/python3.12/site-packages/bscpylgtv/manifest.py`.
3. User scripts in `~/.local/bin/` (`LG_Buddy_Screen_Monitor`, `LG_Buddy_Screen_Off`, `LG_Buddy_Screen_On`).
4. User systemd service in `~/.config/systemd/user/LG_Buddy_screen.service` pointing to `~/.local/bin/LG_Buddy_Screen_Monitor`.

### Dynamic Idle Timeout on COSMIC Desktop

Rather than hardcoding `IDLE_TIMEOUT=300`, `LG_Buddy_Screen_Monitor` can detect the configured screen blank time dynamically from:
`~/.config/cosmic/com.system76.CosmicIdle/v1/screen_off_time` (value in ms, e.g. `Some(600000)` = 600s). This keeps TV power-off in exact sync with the desktop display sleep.

### TV Warm-Boot Wake Resilience (WOL Burst & Retry Loop)

When waking from standby, the TV's network card wakes quickly but its embedded web server (EWS) requires 6–12 seconds to fully initialize the WebSocket listener. Connecting too early results in:
```text
websockets.exceptions.ConnectionClosedError: received 1008 (policy violation) Try Again Later (EWS)
```
To ensure 100% reliable wake-up:
1. **WOL Burst on Subnet Broadcast:** Send a burst of 3 magic packets (0.3s apart) targeted to the subnet broadcast (e.g. `192.168.X.255`) to prevent packet loss across local network switches or virtual interfaces.
2. **Adaptive Retry Loop:** After an initial 4s settling delay, attempt `set_input` in a loop (up to 7 attempts with 2s intervals). As soon as EWS is ready, the input switches immediately and the loop terminates cleanly.

### Hardening: desligamento a prova de falhas (07/12/2026)

Contexto: a B3 e OLED e nao pode ficar ligada sem uso. Em 06/12 o desligamento nao funcionou e nao havia como saber o motivo,
porque o journal do usuario rotaciona em poucas horas e o `Screen_Off` original nao tinha timeout, verificacao nem aviso.

Achados:

- `LG_Buddy.service` e `LG_Buddy_wake.service` (sistema) estavam **desativados**: o `ExecStop` do shutdown nunca rodava.
  Correcao (sudo, o `--now` e necessario, senao so vale depois do proximo boot): `sudo systemctl enable --now LG_Buddy.service LG_Buddy_wake.service`.
- `Screen_Off` disparava uma vez so; se o websocket falhasse naquele instante, a TV ficava ligada ate nova ociosidade.

Mudancas (scripts em `configs/lg-buddy/bin/`, deploy em `~/.local/bin/`):

- `LG_Buddy_Screen_Off`: `timeout -k 3 15` em cada chamada a TV, ate 5 tentativas, confere `get_power_state` depois de cada `power_off`,
  distingue "TV inalcancavel" (so aviso no log) de "TV continua Active" (falha), grava em `~/.local/state/lg-buddy/events.log`.
  Na falha final: marca o arquivo de estado (Shift/Ctrl passa a fechar o fallback), abre uma **janela preta em tela cheia**
  (kitty, classe `lg-buddy-black`, cobre painel e dock; pixel preto no OLED nao gasta) e envia notificacao que expira em 30 s
  (nunca persistente na tela). `lg-buddy-wake.sh` fecha a janela no Shift/Ctrl.
- `LG_Buddy_Screen_Monitor`: `swayidle` com reforcos em +5, +20 e +50 min alem do timeout principal (o `Screen_Off` e idempotente),
  sem `-w` e com `flock -o` para a janela preta nao herdar o lock.
- Por que nao cortar o sinal de video: a TV mostraria a tela fixa de "Sem sinal" e nao ha garantia de desligar sozinha.

Limites conhecidos: app segurando o inibidor de ociosidade do Wayland impede o disparo; entrada diferente de HDMI_4 faz o script
pular por design; TV inalcancavel nao distingue "ja desligada" de "sem rede".

Revisao: auditado pelo agy (`gemini-4-hydrogen-xhigh`, o Opus nao esta mais listado). Achados aplicados: falso "ok" quando `power_off` e
`get_power_state` falham juntos, estado gravado na falha, urgencia da notificacao, `-k` no timeout e leitura do timeout do COSMIC.
Descartados por conferencia: corrida com `Screen_On` (o `lg-buddy-wake.sh` ja usa o mesmo lock) e DPMS do COSMIC (`screen_off_time` esta em `None`).

Pendencia: `tv-wake-recover.sh` assume a saida `DP-3`; hoje o COSMIC lista `HDMI-A-1` (LG TV SSCR2), entao ele nao faz nada.

### KVM: nao desligar a TV enquanto o notebook a usa (07/12/2026)

A B3 fica na HDMI_4 de um KVM que alterna entre este desktop e um notebook. O `get_input` da TV nao distingue os dois (ambos
aparecem como HDMI_4), entao o Linux ocioso desligava a TV que o notebook estava usando.

Sinal medido ao trocar o KVM para o notebook, no mesmo instante: `amdgpu: Failed to read EDID` na HDMI-A-1, o hub USB do KVM
(porta `5-3.1.3`: receptor Logitech `046d:c539`, Keychron Link `3434:d030`, webcam `046d:0825`) desconecta, e
`/sys/class/drm/card0-HDMI-A-1/edid` passa a 0 bytes (o `status` continua `connected`, nao serve como sinal).

`LG_Buddy_Screen_Off` so pula o desligamento quando as DUAS evidencias indicam Linux inativo no KVM (EDID ilegivel e nenhum desses
IDs no sysfs USB); qualquer duvida (conector ausente, sysfs ilegivel) segue para o desligamento normal. A checagem repete antes de
cada `power_off`. O `swayidle` ganhou disparos a cada 15 min ate +4 h para a TV desligar se o KVM voltar ao Linux sem ninguem
tocar no teclado. Auditado pelo agy; limite conhecido: dongle trocado por outro modelo exige atualizar `LG_BUDDY_KVM_USB_IDS`.

## Reference Configs

Configs saved in `configs/lg-buddy/` use placeholder values (`192.168.X.X`, `XX:XX:XX:XX:XX:XX`). Run `configure.sh` or manually edit after copying.



### TV Signal Recovery After Wake (tv-wake-recover)

Even with the WOL burst and retry loop, the LG B3 sometimes stays on "no signal" after the PC wakes: the NVIDIA DisplayPort-to-HDMI link does not renegotiate and the DRM connector (`DP-3`) comes back late or not at all. `tv-wake-recover` covers that case.

- `configs/lg-buddy/bin/tv-wake-recover.sh` waits 6 s (so `LG_Buddy_Screen_On` finishes first), then waits up to 20 s for `/sys/class/drm/card0-DP-3/status` to read `connected`.
  - Still disconnected: sends WOL if the TV does not ping, then bounces the TV input (`HDMI_2` then back to the PC input) through `bscpylgtvcommand`.
  - Came back late (or `--force`): `cosmic-randr disable/enable DP-3`, then the input bounce.
  - Connected normally: does nothing.
- `configs/lg-buddy/systemd/tv-wake-recover.service` runs `swayidle -w timeout 280 true resume tv-wake-recover.sh`. `resume` only fires after an idle period, so 280 s sits before the 300 s Screen Monitor timeout.
- Log: `~/.local/state/tv-wake-recover.log`. `DRY_RUN=1 tv-wake-recover.sh` only prints what it would do.
- Edit `TV_IP`, `TV_MAC`, `PC_INPUT`, `OTHER_INPUT` and `OUTPUT` at the top of the script after copying; the repo copy has placeholders.

#### Surviving reboots

The unit uses `WantedBy=default.target`, `After=graphical-session.target`, `Restart=always` and `RestartSec=10`, the same wiring as `LG_Buddy_screen.service`, which is known to start on every login. An earlier draft used `WantedBy=graphical-session.target` with `PartOf`; it was never enabled and did not run. Install:

```bash
cp configs/lg-buddy/bin/tv-wake-recover.sh ~/.local/bin/ && chmod +x ~/.local/bin/tv-wake-recover.sh
cp configs/lg-buddy/systemd/tv-wake-recover.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now tv-wake-recover.service
```

Check after every reboot: `systemctl --user is-enabled tv-wake-recover.service` must print `enabled` and `is-active` must print `active`.
