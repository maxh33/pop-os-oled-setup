#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""Transcreve a aula em blocos, ao vivo, com whisper.cpp Vulkan (container `whisper-vulkan`).

Ao vivo: aula-transcrever.py caminho/NOME   (Ctrl+C encerra e processa o resto)
Teste:   aula-transcrever.py caminho/NOME --wav audio.wav
Gera NOME.wav (áudio capturado, permite reprocessar) e NOME.srt (gravado a cada bloco).
"""
import argparse
import array
import queue
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

RATE = 16000
FRAME = RATE // 10  # 100 ms
MIN_FRAMES = 200  # 20 s
MAX_FRAMES = 290  # 29 s: cabe em uma janela de 30 s do Whisper
SILENCE_PEAK = 200  # amplitude int16; abaixo disso o bloco é mudo (vídeo pausado)
MODELS = Path.home() / "whisper-vulkan" / "models"
SEGMENT = re.compile(r"\[(\d+):(\d+):(\d+)\.(\d+) --> (\d+):(\d+):(\d+)\.(\d+)\]\s*(.*)")


class TranscriptionError(RuntimeError):
    pass


def loudness(frame: bytes) -> int:
    return sum(map(abs, array.array("h", frame)))


def cut_point(frames: list[bytes]) -> int:
    """Quantos frames entram no bloco: corta no trecho mais silencioso entre 20 e 29 s."""
    quietest = min(range(MIN_FRAMES, MAX_FRAMES), key=lambda index: loudness(frames[index]))
    return quietest + 1


def is_silent(pcm: bytes) -> bool:
    return max(map(abs, array.array("h", pcm)), default=0) < SILENCE_PEAK


def srt_time(milliseconds: int) -> str:
    seconds, millis = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def parse_segments(output: str, offset_ms: int) -> list[tuple[int, int, str]]:
    segments = []
    for match in SEGMENT.finditer(output):
        *clock, text = match.groups()
        values = [int(value) for value in clock]
        start, end = (((h * 60 + m) * 60 + s) * 1000 + ms for h, m, s, ms in (values[:4], values[4:]))
        if text.strip():
            segments.append((start + offset_ms, end + offset_ms, text.strip()))
    return segments


def open_wav(path: Path) -> wave.Wave_write:
    wav_file = wave.open(str(path), "wb")
    wav_file.setnchannels(1)
    wav_file.setsampwidth(2)
    wav_file.setframerate(RATE)
    return wav_file


def transcribe(pcm: bytes, workdir: Path, model: str) -> str:
    with open_wav(workdir / "block.wav") as block:
        block.writeframes(pcm)
    command = [
        "docker", "run", "--rm", "--network", "none", "--device", "/dev/dri",
        "-v", f"{MODELS}:/models:ro", "-v", f"{workdir}:/work:ro", "whisper-vulkan",
        "/w/build/bin/whisper-cli", "-m", f"/models/{model}", "-f", "/work/block.wav",
        "-l", "pt", "-bs", "1", "-bo", "1", "-sns", "-np",
    ]
    # start_new_session: o Ctrl+C no terminal não mata o bloco em andamento
    result = subprocess.run(command, capture_output=True, text=True, timeout=300, start_new_session=True)
    if result.returncode != 0:
        raise TranscriptionError(f"whisper-cli saiu com {result.returncode}: {result.stderr[-500:]}")
    return result.stdout


def read_audio(source, frames: queue.Queue, recording: wave.Wave_write | None) -> None:
    while frame := source.read(FRAME * 2):
        frame = frame[: len(frame) // 2 * 2]
        if recording:
            recording.writeframes(frame)
        frames.put(frame)
    frames.put(None)


def blocks(frames: queue.Queue):
    buffer: list[bytes] = []
    while (frame := frames.get()) is not None:
        buffer.append(frame)
        if len(buffer) >= MAX_FRAMES:
            size = cut_point(buffer)
            yield buffer[:size], frames.qsize()
            buffer = buffer[size:]
    if buffer:
        yield buffer, 0


def run(args: argparse.Namespace) -> None:
    srt_path = Path(f"{args.output}.srt")
    wav_path = Path(f"{args.output}.wav")
    if srt_path.exists() or (not args.wav and wav_path.exists()):
        sys.exit(f"{args.output}: saída já existe, escolha outro nome")
    if args.wav:
        capture = None
        source_file = wave.open(args.wav, "rb")
        if (source_file.getframerate(), source_file.getnchannels(), source_file.getsampwidth()) != (RATE, 1, 2):
            sys.exit("--wav precisa ser 16 kHz, mono, 16 bits")
        source = type("Source", (), {"read": lambda self, size: source_file.readframes(size // 2)})()
        recording = None
    else:
        capture = subprocess.Popen(
            ["parec", f"--device={args.device}", "--format=s16le", f"--rate={RATE}", "--channels=1", "--raw"],
            stdout=subprocess.PIPE, start_new_session=True,
        )
        source = capture.stdout
        recording = open_wav(wav_path)
    frames: queue.Queue = queue.Queue()
    reader = threading.Thread(target=read_audio, args=(source, frames, recording), daemon=True)
    reader.start()
    if capture:
        # Ctrl+C encerra só a captura; o que já foi gravado ainda é transcrito
        for number in (signal.SIGINT, signal.SIGTERM):
            signal.signal(number, lambda *_: capture.terminate())
    try:
        consume(frames, srt_path, args.model)
    finally:
        if capture:
            capture.terminate()
            reader.join(timeout=5)
            recording.close()


def consume(frames: queue.Queue, srt_path: Path, model: str) -> None:
    offset_ms = 0
    number = 0
    with tempfile.TemporaryDirectory() as workdir, srt_path.open("w", encoding="utf-8") as srt_file:
        for block, backlog in blocks(frames):
            pcm = b"".join(block)
            started = time.perf_counter()
            output = ""
            try:
                if not is_silent(pcm):
                    output = transcribe(pcm, Path(workdir), model)
            except (TranscriptionError, subprocess.TimeoutExpired) as error:
                # segue capturando; o trecho pode ser refeito a partir do WAV
                print(f"BLOCO FALHOU em {srt_time(offset_ms)}: {error}", file=sys.stderr)
            for start, end, text in parse_segments(output, offset_ms):
                number += 1
                srt_file.write(f"{number}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n\n")
                print(f"[{srt_time(start)[:8]}] {text}", flush=True)
            srt_file.flush()
            offset_ms += len(pcm) // 2 * 1000 // RATE
            print(f"-- bloco em {time.perf_counter() - started:.1f}s, fila {backlog // 10}s", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", help="caminho de saída sem extensão")
    parser.add_argument("--device", default="lecture_capture.monitor")
    parser.add_argument("--model", default="ggml-large-v3-turbo-q5_0.bin", help=f"arquivo em {MODELS}")
    parser.add_argument("--wav", help="transcreve um WAV em vez de capturar")
    run(parser.parse_args())


if __name__ == "__main__":
    main()
