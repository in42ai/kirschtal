"""Check local game audio or generate missing tracks with ElevenLabs."""
import argparse
import json
from pathlib import Path
import re
import urllib.request
import urllib.error

audio = Path(__file__).resolve().parents[1] / "game/audio"
score = "Instrumental Alpine cherry fair game score, playful catchy 6/8 theme, melodic clarinet, pizzicato strings, folk accordion, wooden percussion, seamless loop with tail matching start. "
clips = {
    "wiese": (24, score + "Gentle village waltz, warm and pastoral, a lazy bulldog enjoying the sun."),
    "welle": (24, score + "Determined, jaunty chase, quick marching feet and cheeky bassoon counterpoint."),
    "finale": (24, score + "Huge comical lumbering boss, tuba and dramatic strings, rhythmic steam puffs."),
    "erde": (0.7, "One garden shovel slicing turf, damp crumbly earth scattering, close perspective."),
    "bau": (0.7, "Quick hollow wooden pop and a bright ceramic plink, toy tower springs upright."),
    "plopp": (0.5, "Single bouncy cherry pit plopping into a wooden spoon, dry and playful."),
    "krach": (1.3, "Comic heavy thump then a quick shower of pebbles landing in dirt."),
    "loeffel": (1.9, "Two metal teaspoons rattling fast against an enamel cup, rising in intensity."),
    "kauen": (1.2, "One friendly low dog grunt followed by two comical juicy chewing sounds."),
    "pfiff": (1.8, "Short whistling steam kettle rising, comic warning sound."),
    "glocke": (1.8, "One cheerful bronze bell ringing in an alpine village, clear short resonance."),
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true", help="Check files without reading a key or calling the API.")
if parser.parse_args().check:
    files = [audio / (name + ".mp3") for name in clips]
    missing = [path.name for path in files if not path.is_file() or not path.stat().st_size]
    if missing:
        raise SystemExit("Missing audio in game/audio/ (see README.md): " + ", ".join(missing))
    raise SystemExit(0)

audio.mkdir(exist_ok=True)
key = re.search(r'(?m)^\s*(?:export\s+)?ELEVENLABS_API_KEY\s*=\s*([^\n]+)', (Path.home() / ".env").read_text())
if not key:
    raise SystemExit("Missing ELEVENLABS_API_KEY in ~/.env")

for name, (duration, prompt) in clips.items():
    music = duration > 10
    target = audio / (name + ".mp3")
    if target.exists():
        continue
    path = "music" if music else "sound-generation"
    params = dict(prompt=prompt, model_id="music_v2_5", music_length_ms=1000 * duration,
                  force_instrumental=True) if music else dict(text=prompt, duration_seconds=duration)
    req = urllib.request.Request("https://api.elevenlabs.io/v1/" + path,
                                 data=json.dumps(params).encode(),
                                 headers={"xi-api-key": key.group(1).strip().strip("\"'"),
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            data = response.read()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{name}: ElevenLabs HTTP {error.code}, {json.load(error)['detail']['status']}")
    target.write_bytes(data)
    print(name, target.stat().st_size, flush=True)
