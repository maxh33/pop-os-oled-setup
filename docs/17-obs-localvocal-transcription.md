# OBS LocalVocal — Classroom Transcription Setup

## Overview

Real-time Portuguese transcription of university lectures using OBS Studio + LocalVocal plugin (Whisper-based). Saves `.srt` / `.vtt` files per class session for post-processing into study notes.

**Model in use:** Whisper Large V3 Portuguese Fsicoli (Marksdo variant, ~2.9 GB VRAM)
**GPU backend:** CUDA (flash attention enabled)
**Language:** Portuguese (`pt`)

---

## Alternativa sem CUDA: RX 6400 + whisper.cpp Vulkan (28/11/2026)

**Status: funcionando.** É o caminho em uso enquanto a A2000 estiver fora. O restante deste documento (OBS +
LocalVocal em CUDA) fica como referência para quando houver GPU NVIDIA estável.

### Por que mudou

O PC reiniciava a seco sempre que o LocalVocal abria um contexto CUDA na A2000; sem a placa, só com a RX 6400,
ficou estável por mais de 8 h ([doc 35](35-nvidia-upgrade-black-screen-recovery.md)). O plugin instalado é o build
NVIDIA, então a transcrição saiu do OBS: o `whisper.cpp` com backend Vulkan roda em contêiner e usa a RX 6400.

| Item | Antes | Agora |
|---|---|---|
| Motor | obs-localvocal (Whisper em CUDA) | whisper.cpp (Vulkan, driver RADV do Mesa) |
| GPU | RTX A2000 | RX 6400 4 GB (RDNA2, sem ROCm) |
| Modelo | Large V3 Portuguese Fsicoli, ~2,9 GB | `large-v3-turbo` quantizado q5_0, ~550 MB |
| Captura | fonte de áudio no OBS | `parec` no monitor do sink `lecture_capture` |
| Saída | SRT/VTT do plugin | SRT + WAV do `aula-transcrever.py` |

Não precisa do OBS.

Preparo (uma vez, sem `sudo`):

```bash
mkdir -p ~/whisper-vulkan/models && cd ~/whisper-vulkan
docker build -t whisper-vulkan - < <repo>/configs/obs/whisper-vulkan.Dockerfile
curl -fL -o models/ggml-large-v3-turbo-q5_0.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin
install -m 755 <repo>/configs/obs/aula-transcrever.py ~/.local/bin/
```

Na aula, em dois terminais, e depois dar play no vídeo:

```bash
lecture-capture.sh
aula-transcrever.py <repo-das-aulas>/<disciplina>/aulas/NOME-DATA
```

`Ctrl+C` no segundo encerra a captura e transcreve o resto. Saída: `NOME-DATA.srt` (gravado a cada bloco de até
29 s) e `NOME-DATA.wav` (cerca de 115 MB por hora, apagar depois de conferir). Os horários contam o tempo de
captura, não o do vídeo.

Para reprocessar uma gravação (WAV 16 kHz, mono, 16 bits), gerando outro nome de saída:

```bash
aula-transcrever.py <repo-das-aulas>/<disciplina>/aulas/NOME-DATA-v2 --wav NOME-DATA.wav
```

### Como o script funciona

- Corta o áudio no ponto mais silencioso entre 20 e 29 s, para o bloco caber na janela de 30 s do Whisper.
- Pula blocos mudos (vídeo pausado), evitando alucinação em silêncio.
- Um bloco que falha é reportado e a captura continua; o trecho pode ser refeito a partir do WAV.
- Recusa sobrescrever SRT ou WAV existentes.
- `Ctrl+C` encerra só a captura; o que já foi gravado ainda é transcrito.
- Cada bloco roda em `docker run --rm --network none`, com modelo e áudio montados somente leitura.

### Depois da aula: SRT para texto limpo

Com os scripts do repositório `VTT-to-Insights`:

```bash
python3 <VTT-to-Insights>/scripts/srt_to_vtt.py NOME-DATA.srt --output aula-NN-DDmes.vtt
python3 <VTT-to-Insights>/scripts/vtt_clean.py aula-NN-DDmes.vtt --output aula-NN-DDmes_clean.txt
```

### Resultados (28/11/2026)

| Teste | Resultado |
|---|---|
| Benchmark, 30 min de áudio em português | 152 s de processamento (cerca de 12x o tempo real), 0 fallbacks |
| Ao vivo | 2,6 a 2,9 s por bloco, sem fila |
| Aula de 07/11 (WAV de 2 h 38 min) | SRT com 1766 legendas, convertido em `_clean.txt` |
| Aula de 14/11 (WAV de 3 h 30 min) | SRT com 1997 legendas, convertido em `_clean.txt` |

A qualidade do texto não foi comparada formalmente (sem WER) com o modelo usado no CUDA.

Versões testadas, para reproduzir (o Dockerfile clona o `master`, sem fixar versão):

- whisper.cpp: commit `79b11911d9d38c4be2fc7dc8b4efeff3324c090f` (26/11/2026)
- modelo `ggml-large-v3-turbo-q5_0.bin`, SHA-256
  `394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2`

Teste do script (sem GPU nem Docker): `python3 configs/obs/test_aula_transcrever.py`.

### Problemas

| Sintoma | Verificar |
|---|---|
| `saída já existe` | usar outro nome; o script não sobrescreve |
| Só blocos mudos, SRT vazio | `lecture-capture.sh` rodando e o Brave tocando em `lecture_capture` |
| `BLOCO FALHOU` | `docker images whisper-vulkan`, modelo em `~/whisper-vulkan/models/` e acesso a `/dev/dri` |
| Confirmar a GPU usada | o log do `whisper-cli` (sem `-np`) deve citar `AMD Radeon RX 6400 (RADV NAVI24)` |

---

## Prerequisites

- Pop!_OS 24.04 with NVIDIA drivers installed (see [HARDWARE.md](../HARDWARE.md))
- CUDA toolkit available (`nvidia-smi` working)
- OBS Studio installed via apt (see below)
- ~3 GB free disk space for model
- `pavucontrol` installed for audio routing

---

## 1. Install OBS Studio

```bash
sudo apt install obs-studio
```

> Use the **apt version** — Flatpak sandboxing prevents CUDA library access.

---

## 2. Install Dependencies

```bash
sudo apt install pavucontrol libopenblas0 libopenblas0-pthread
```

If you get unmet dependency errors, run:
```bash
sudo apt --fix-broken install
```

---

## 3. Install obs-localvocal Plugin

Download the **NVIDIA `.deb`** (not generic) from the GitHub releases page.
Latest tested: v0.6.1

```bash
# Download NVIDIA build
wget "https://github.com/royshil/obs-localvocal/releases/download/0.6.1/obs-localvocal-0.6.1-x86_64-linux-gnu-nvidia.deb" \
     -O ~/Downloads/obs-localvocal-nvidia.deb
```

### Driver version mismatch workaround (driver 580 + dep requires 570)

Pop!_OS ships `libnvidia-compute-580` but the `.deb` hardcodes a dep on `libnvidia-compute-570`. Force-install — they are binary-compatible:

```bash
sudo dpkg -i --ignore-depends=libnvidia-compute-570 ~/Downloads/obs-localvocal-nvidia.deb
```

If it fails with missing `libopenblas0`:
```bash
sudo apt --fix-broken install
# then re-run the dpkg command above
```

Verify install:
```bash
dpkg -l obs-localvocal          # should show "ii"
ls /usr/lib/x86_64-linux-gnu/obs-plugins/ | grep localvocal
ldd /usr/lib/x86_64-linux-gnu/obs-plugins/obs-localvocal.so | grep cuda
```

Restart OBS — **Tools → obs-localvocal** should appear.

---

## 4. Virtual Audio Sink (PipeWire)

A persistent virtual sink (`lecture_capture`) is created on login via systemd.
This is the equivalent of Windows' Application Audio Capture (WASAPI).

The service file is at `configs/systemd/pipewire-lecture-sink.service` and is deployed by `install.sh`.

Verify the sink exists:
```bash
pactl list sinks short | grep lecture_capture
```

---

## 5. Lecture Capture Script

`lecture-capture.sh` (deployed to `~/.local/bin/`) manages audio routing during class:

- Sets a `lecture-mode` flag so the HDMI watchdog skips stream routing
- Keeps Brave's audio routed to `lecture_capture` every 5 seconds
- Cleans up on Ctrl+C, restoring normal HDMI routing

**Before class:**
```bash
lecture-capture.sh
```

**After class:** press `Ctrl+C` — Brave returns to HDMI automatically.

### Why the flag is needed

`hdmi-audio-watchdog.sh` runs every 30 seconds and moves all audio streams back to HDMI (TV power-cycle recovery). Without the lecture-mode flag, it would pull Brave back from `lecture_capture` every 30 seconds. The flag makes the watchdog skip stream routing entirely during class, without changing any default audio device behavior.

---

## 6. Audio Routing per Session

1. Start playing audio in Brave (Teams/class video)
2. Run `lecture-capture.sh` in a terminal
3. Open `pavucontrol` → **Playback** tab
4. Find the Brave entry → set output to **Lecture Capture**
   (the script will keep it there automatically)
5. In OBS, the `Lecture Audio` source should show audio activity

---

## 7. OBS Setup

### Profile
**Profile → New → `class_recording_transcriptions`**

### Audio source
Sources `+` → **Audio Output Capture** → name: `Lecture Audio` → device: `lecture_capture.monitor`

### LocalVocal filter
Right-click `Lecture Audio` → Filters → `+` → **LocalVocal Transcription**

#### Basic settings

| Setting | Value |
|---------|-------|
| Model | Whisper Large V3 Portuguese Fsicoli (Marksdo) → Download (~2.9 GB) |
| Language | `pt` |
| Buffered output | ✅ enabled |
| Partial latency | `3000` ms |
| Buffer lines | `2` |
| Characters per line | `30` |
| Subtitle source | `LocalVocal Subtitles` |

#### Advanced settings

| Setting | Value |
|---------|-------|
| Flash attention | ✅ enabled |
| No context | ✅ enabled |
| Temperature | `0.05` |
| Entropy threshold | `1.0` |
| Logprob threshold | `0.0` |
| No-speech threshold | `0.4` |
| Greedy best_of | `3` |
| Beam search size | `1` |
| Backend device | `0` (GPU 0) |
| Suppress regex | `(décadas\s*,?\s*){3,}` |
| Initial prompt | `Aula sobre assuntos relacionados ao curso de ciencia da computacao` |

> **suppress regex** prevents Whisper from looping "décadas" during silence.
> Adjust **initial prompt** per subject for better accuracy.

#### Initial prompt by subject
```
Engenharia de Prompt:  "Aula sobre engenharia de prompt e aplicações em inteligência artificial."
Prototipagem:          "Aula sobre prototipagem de sistemas computacionais."
Generic CS:            "Aula sobre assuntos relacionados ao curso de ciencia da computacao."
```

#### Output settings

| Setting | Value |
|---------|-------|
| Save SRT subtitles | ✅ enabled |
| WebVTT captions | ✅ enabled, language `pt` |
| Caption to recording | ✅ enabled |
| Output file path | `/path/to/cs-cruzeiro-do-sul/01-semestre/<disciplina>/aulas/<NOME-DATA>` |

Output path naming convention: `DISCIPLINA-DIA-DD-MM-HH`
Example: `PROTOTIPAGEM-SABADO-11-04-8H`

OBS writes `<path>.srt` and `<path>.vtt` during recording.

> **Linux gotcha:** If the output path has no extension, OBS writes the SRT
> **without** a `.srt` extension. The filename may also contain double-encoded
> characters (e.g. `SÃ\x81BADO`). Use `python3 -c "import os; print(os.listdir('aulas/'))"` 
> to get the exact filename, then pass it to `srt_to_vtt.py` via subprocess.

### Subtitle text source
Sources `+` → **Text (FreeType 2)** → name: `LocalVocal Subtitles`

| Setting | Value |
|---------|-------|
| Font | Liberation Sans (or Arial), 72pt, Regular |
| Outline | ✅ enabled, 7px, black |
| Word wrap | ✅ enabled |
| Bounds type | Fixed size |
| Bounds width | `1500` |
| Bounds height | `230` |

---

## 8. Verify GPU Acceleration

```bash
# While OBS is transcribing:
nvidia-smi
# Should show obs process using ~3 GB VRAM

# Check CUDA linkage:
ldd /usr/lib/x86_64-linux-gnu/obs-plugins/obs-localvocal.so | grep -E "cuda|cublas"
```

---

## Troubleshooting

### Plugin doesn't appear in OBS filters
```bash
# Check OBS loaded it
cat ~/.config/obs-studio/logs/$(ls -t ~/.config/obs-studio/logs/ | head -1) | grep -i localvocal

# Check all deps resolved
ldd /usr/lib/x86_64-linux-gnu/obs-plugins/obs-localvocal.so | grep "not found"
```

### Brave audio keeps switching back to HDMI
The HDMI watchdog runs every 30 seconds. Make sure `lecture-capture.sh` is running — it sets the lecture-mode flag that pauses the watchdog's stream routing.

```bash
cat ~/.local/state/lecture-mode    # should print "on" during class
```

### Virtual sink missing after reboot
```bash
systemctl --user status pipewire-lecture-sink.service
systemctl --user restart pipewire-lecture-sink.service
```

### No transcription output
```bash
pactl list sources short | grep lecture_capture   # monitor source should exist
```

### Model fails to load / OOM
Large V3 requires ~3 GB VRAM:
```bash
nvidia-smi --query-gpu=memory.free --format=csv
```
Close other GPU-intensive apps, or fall back to `ggml-large-v3.bin`.

### Hallucination loops ("décadas décadas...")
Suppress regex `(décadas\s*,?\s*){3,}` handles this. Add other repeated words:
```
(décadas|palavra\s*){3,}
```

---

## Key Files

| File | Location |
|------|----------|
| Plugin binary | `/usr/lib/x86_64-linux-gnu/obs-plugins/obs-localvocal.so` |
| Plugin data | `/usr/lib/x86_64-linux-gnu/obs-plugins/obs-localvocal/` |
| Models | `~/.config/obs-studio/plugin_config/obs-localvocal/models/` |
| Active model | `models/ggml-large-v3-fsicoli.pt/ggml-large-v3-fsicoli.pt.bin` (~2.9 GB) |
| Lecture capture script | `~/.local/bin/lecture-capture.sh` |
| Virtual sink service | `~/.config/systemd/user/pipewire-lecture-sink.service` |
| Lecture mode flag | `~/.local/state/lecture-mode` |
| OBS logs | `~/.config/obs-studio/logs/` |
| Scene collection | `~/.config/obs-studio/basic/scenes/` |
| Profile | `~/.config/obs-studio/basic/profiles/class_recording_transcriptions/` |

---

## Windows Config Reference

Original working setup from Windows — used as reference for this Linux port.
All settings from these screenshots are reproduced in the tables above.

**Basic / Output tab:**
![LocalVocal basic settings — Windows reference](localvocal-windows-config-basic.png)

**Advanced tab:**
![LocalVocal advanced settings — Windows reference](localvocal-windows-config-advanced.png)
