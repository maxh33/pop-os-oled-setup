import array
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("aula", Path(__file__).with_name("aula-transcrever.py"))
aula = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aula)

loud = array.array("h", [5000] * aula.FRAME).tobytes()
quiet = bytes(aula.FRAME * 2)
frames = [loud] * aula.MAX_FRAMES
frames[250] = quiet
assert aula.cut_point(frames) == 251
assert aula.is_silent(quiet) and not aula.is_silent(loud)
assert aula.srt_time(3_661_005) == "01:01:01,005"
output = "[00:00:01.000 --> 00:00:02.500]   ola\n[00:00:03.000 --> 00:00:04.000]  \n"
assert aula.parse_segments(output, 60_000) == [(61_000, 62_500, "ola")]
print("ok")
