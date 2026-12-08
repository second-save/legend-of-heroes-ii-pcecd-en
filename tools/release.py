#!/usr/bin/env python3
"""release.py VERSION [--force]: release/Legend_of_Heroes_II_EN_vVERSION.zip (xdelta3 patch of Track 02 + README.txt).

Packages the build already in build/ (the one the QA tour ran on). Stops at the first failure: tests -> visual-QA gate and README placeholders (the guard hook's own checks)
-> xdelta3 patch -> re-apply to the original and compare -> zip. Writes release/notes.md for `gh release create`.
--force overwrites an existing zip of that version."""
import hashlib
import importlib.util
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = "Dragon Slayer - The Legend of Heroes II (Japan) (Track 02).bin"
ORIG, BUILT = ROOT / "rom" / TRACK, ROOT / "build" / TRACK


def run(*cmd):
    print("==", *cmd, flush=True)
    if subprocess.run(cmd, cwd=ROOT).returncode:
        sys.exit("RELEASE FAILED: " + " ".join(cmd))


def hashes(path):
    d = Path(path).read_bytes()
    return "size %s bytes  CRC32 %08x\n  MD5 %s\n  SHA-1 %s" % (
        format(len(d), ","), zlib.crc32(d), hashlib.md5(d).hexdigest(), hashlib.sha1(d).hexdigest())


def main(argv):
    if not argv or argv[0].startswith("-") or set(argv[1:]) - {"--force"}:
        sys.exit(__doc__)
    version = argv[0]
    out = ROOT / "release"
    name = "Legend_of_Heroes_II_EN_v%s" % version
    if (out / (name + ".zip")).exists() and "--force" not in argv:
        sys.exit("release/%s.zip exists: pass --force to overwrite" % name)
    # no build here: the gate below only passes on the exact build the QA tour ran on (tools/build.py first)
    for t in sorted((ROOT / "tests").glob("test_*.py")):
        run(sys.executable, "-X", "utf8", str(t))
    spec = importlib.util.spec_from_file_location("guard", ROOT / ".claude/hooks/guard_bash.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    for gate in (guard.release_gate, guard.readme_gate):
        if why := gate("gh release create", str(ROOT)):
            sys.exit("RELEASE FAILED: " + why)
    out.mkdir(exist_ok=True)
    patch, back = out / (name + ".xdelta"), out / "reapplied.bin"
    size = str(ORIG.stat().st_size)
    run("xdelta3", "-e", "-9", "-f", "-B", size, "-s", str(ORIG), str(BUILT), str(patch))
    run("xdelta3", "-d", "-f", "-B", size, "-s", str(ORIG), str(patch), str(back))
    same = back.read_bytes() == BUILT.read_bytes()
    back.unlink()
    if not same:
        sys.exit("RELEASE FAILED: the patch does not rebuild the track")
    sums = "Original Track 02 (Redump):\n  %s\n  %s\nPatched Track 02:\n  %s\nPatch:\n  %s\n  %s\n" % (
        TRACK, hashes(ORIG), hashes(BUILT), patch.name, hashes(patch))
    readme = (ROOT / "docs" / "PATCHING.txt").read_text(encoding="utf-8").replace("{version}", version)
    readme = readme.replace("{patch}", patch.name).replace("{size}", size) + "\n" + sums
    with zipfile.ZipFile(out / (name + ".zip"), "w", zipfile.ZIP_STORED) as z:
        z.write(patch, patch.name)
        z.writestr("README.txt", readme)
    notes = (ROOT / "docs" / "release_notes.md").read_text(encoding="utf-8")
    (out / "notes.md").write_text(notes + "\n```\n" + sums + "```\n", encoding="utf-8")
    print("release/%s.zip\n%s" % (name, sums))


if __name__ == "__main__":
    main(sys.argv[1:])
