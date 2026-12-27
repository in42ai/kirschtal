"""Check that every recording exists in game/audio/. The texts describe what each file should sound like."""
from pathlib import Path

score = "Instrumental loop for an alpine cherry fair, playful 6/8 theme with clarinet, pizzicato strings, accordion and wooden percussion. "
clips = {
    "wiese": score + "Gentle village waltz, warm and pastoral, a lazy bulldog enjoying the sun.",
    "welle": score + "Determined, jaunty chase, quick marching feet and cheeky bassoon counterpoint.",
    "finale": score + "Huge comical lumbering boss, tuba and dramatic strings, rhythmic steam puffs.",
    "erde": "One garden shovel slicing turf, damp crumbly earth scattering, close perspective.",
    "bau": "Quick hollow wooden pop and a bright ceramic plink, toy tower springs upright.",
    "plopp": "Single bouncy cherry pit plopping into a wooden spoon, dry and playful.",
    "krach": "Comic heavy thump then a quick shower of pebbles landing in dirt.",
    "loeffel": "Two metal teaspoons rattling fast against an enamel cup, rising in intensity.",
    "kauen": "One friendly low dog grunt followed by two comical juicy chewing sounds.",
    "pfiff": "Short whistling steam kettle rising, comic warning sound.",
    "glocke": "One cheerful bronze bell ringing in an alpine village, clear short resonance.",
    "kern": "Wooden toy pistol shooting a cherry pit, one soft round pop, gone after 0.07 seconds for rapid fire.",
    "treffer": "Two soft marimba notes for a hit, the second one higher.",
    "bellen": "An old, good-natured bulldog barking twice, deep and throaty.",
    "regen": "Seamless loop of gentle summer rain on grass and leaves, no thunder.",
    "donner": "One distant clap of thunder, deep and rumbling, no rain.",
}
audio = Path(__file__).resolve().parents[1] / "game/audio"
files = [audio / (name + ".mp3") for name in clips]
missing = [path.name for path in files if not path.is_file() or not path.stat().st_size]
if missing:
    raise SystemExit("Missing audio in game/audio/ (see README.md): " + ", ".join(missing))
