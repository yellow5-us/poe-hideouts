#!/usr/bin/env python3
"""Check hideout templates, or write their .json metadata.

Layout: <game>/<hideout>/<template>/ holding exactly <template>.hideout and
<template>.json, where <game> is poe or poe2 and <hideout> is the base
hideout's name in lowercase with hyphens and without the word "Hideout"
(Felled Hideout -> felled). A README.md may sit in <game>/ and in <game>/<hideout>/.

The .json says whether the template needs decorations that in-game vendors
don't sell (shop items, or earned ones like trophies), worked out from
data/<game>/decorations.json:

    {
      "mtx": true,
      "mtx_decorations": [{"hash": 2051505877, "name": "Celestial Tree"}],
      "data_version": "3.30.0.9.2"
    }

Usage:
  tools/templates.py check                 check every template (exit 1 on problems)
  tools/templates.py write [folder ...]    write the .json for these templates, or all
Standard library only.
"""

import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GAMES = ("poe", "poe2")
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
BOM = b"\xef\xbb\xbf"
IN_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


class Problems:
    def __init__(self):
        self.errors = 0

    def error(self, path, message):
        self.errors += 1
        self._print("error", path, message)

    def warning(self, path, message):
        self._print("warning", path, message)

    @staticmethod
    def _print(level, path, message):
        rel = path.relative_to(ROOT) if path.is_absolute() else path
        if IN_ACTIONS:
            print(f"::{level} file={rel}::{message}")
        else:
            print(f"{level}: {rel}: {message}")


def load_lookup(game):
    data = json.loads((ROOT / "data" / game / "decorations.json").read_text(encoding="utf-8"))
    return data["game_version"], {d["hash"]: d for d in data["decorations"]}


def hideout_slug(hideout_name):
    name = re.sub(r"\s+hideout$", "", hideout_name.strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def read_hideout(path):
    """The parsed file, keeping every doodad: the same name repeats as a key,
    which a plain dict would collapse to the last one."""
    raw = path.read_bytes()
    if not raw.startswith(BOM):
        raise ValueError("must be UTF-8 with a BOM, as the game exports it")
    top = json.loads(raw[len(BOM):].decode("utf-8"), object_pairs_hook=lambda pairs: pairs)
    if not isinstance(top, list):
        raise ValueError("must be a JSON object")
    fields = dict(top)
    if len(fields) != len(top):
        raise ValueError("repeats a top-level field")
    for key, kind in (("version", int), ("hideout_name", str), ("hideout_hash", int), ("doodads", list)):
        if not isinstance(fields.get(key), kind):
            raise ValueError(f"needs a {kind.__name__} '{key}'")
    doodads = []
    for name, value in fields["doodads"]:
        if not isinstance(value, list):
            raise ValueError(f"doodad '{name}' must be an object")
        d = dict(value)
        for key in ("hash", "x", "y", "r", "fv"):
            if not isinstance(d.get(key), int) or isinstance(d.get(key), bool):
                raise ValueError(f"doodad '{name}' needs a whole number '{key}'")
        doodads.append((name, d))
    fields["doodads"] = doodads
    return fields


def metadata(hideout, game):
    """The .json a template should have, and the doodads the lookup doesn't know."""
    version, lookup = load_lookup(game)
    mtx, unknown = {}, {}
    for name, d in hideout["doodads"]:
        entry = lookup.get(d["hash"])
        if entry is None:
            unknown.setdefault(d["hash"], name)
        elif not entry["vendor"]:
            mtx[d["hash"]] = entry["name"]
    meta = {
        "mtx": bool(mtx),
        "mtx_decorations": [{"hash": h, "name": mtx[h]} for h in sorted(mtx)],
        "data_version": version,
    }
    return meta, [(name, h) for h, name in unknown.items()]


def render(meta):
    return json.dumps(meta, indent=2, ensure_ascii=False) + "\n"


def template_dirs():
    for game in GAMES:
        base = ROOT / game
        if base.is_dir():
            for hideout in sorted(p for p in base.iterdir()):
                if hideout.is_dir():
                    yield from sorted(p for p in hideout.iterdir())


def check():
    problems = Problems()
    count = 0
    for game in GAMES:
        base = ROOT / game
        if not base.exists():
            continue
        lookup_names = load_lookup(game)[1]
        for path in sorted(base.rglob("*")):
            depth = len(path.relative_to(base).parts)
            if path.is_file() and depth in (1, 2) and path.name == "README.md":
                continue
            if path.is_file() and depth != 3:
                problems.error(path, f"files go in {game}/<hideout>/<template>/")
            elif path.is_dir() and depth <= 2 and not NAME.match(path.name):
                problems.error(path, "folder names are lowercase letters, digits and hyphens")
        hideout_hashes = {}
        for tdir in (p for p in sorted(base.glob("*/*")) if p.is_dir()):
            count += 1
            hpath, jpath = tdir / f"{tdir.name}.hideout", tdir / f"{tdir.name}.json"
            extra = sorted(p.name for p in tdir.iterdir() if p not in (hpath, jpath))
            if extra:
                problems.error(tdir, f"only {hpath.name} and {jpath.name} belong here, found {', '.join(extra)}")
            if not hpath.is_file():
                problems.error(tdir, f"missing {hpath.name}")
                continue
            try:
                hideout = read_hideout(hpath)
            except (ValueError, UnicodeDecodeError) as e:
                problems.error(hpath, str(e))
                continue
            if hideout["version"] != 1:
                problems.error(hpath, f"version {hideout['version']} is unknown, expected 1")
            slug = hideout_slug(hideout["hideout_name"])
            if tdir.parent.name != slug:
                problems.error(hpath, f"'{hideout['hideout_name']}' belongs in {game}/{slug}/")
            hideout_hashes.setdefault(tdir.parent, set()).add(hideout["hideout_hash"])
            meta, unknown = metadata(hideout, game)
            for name, h in unknown:
                problems.error(hpath, f"doodad '{name}' has hash {h}, which isn't a {game} decoration")
            renamed = {}
            for name, d in hideout["doodads"]:
                entry = lookup_names.get(d["hash"])
                if entry and entry["name"] != name:
                    renamed[(d["hash"], name)] = entry["name"]
            for (h, name), current in renamed.items():
                problems.warning(hpath, f"hash {h} is '{current}', the file calls it '{name}'")
            if not jpath.is_file():
                problems.error(tdir, f"missing {jpath.name} (tools/templates.py write {tdir.relative_to(ROOT)})")
            elif jpath.read_text(encoding="utf-8") != render(meta):
                problems.error(jpath, f"out of date (tools/templates.py write {tdir.relative_to(ROOT)})")
        for hdir, hashes in hideout_hashes.items():
            if len(hashes) > 1:
                problems.error(hdir, f"templates here are for different hideouts (hideout_hash {sorted(hashes)})")
    print(f"{count} templates checked, {problems.errors} problems")
    return 1 if problems.errors else 0


def write(folders):
    dirs = [pathlib.Path(f).resolve() for f in folders] if folders else list(template_dirs())
    for tdir in dirs:
        game = tdir.relative_to(ROOT).parts[0]
        hideout = read_hideout(tdir / f"{tdir.name}.hideout")
        meta, unknown = metadata(hideout, game)
        for name, h in unknown:
            print(f"warning: {tdir.relative_to(ROOT)}: '{name}' (hash {h}) isn't a {game} decoration")
        jpath = tdir / f"{tdir.name}.json"
        text = render(meta)
        if not jpath.exists() or jpath.read_text(encoding="utf-8") != text:
            jpath.write_text(text, encoding="utf-8")
            print(f"wrote {jpath.relative_to(ROOT)}")
    return 0


def main():
    args = sys.argv[1:]
    if args[:1] == ["check"] and len(args) == 1:
        return check()
    if args[:1] == ["write"]:
        return write(args[1:])
    print(__doc__.split("Usage:")[1].split("Standard")[0].rstrip())
    return 2


if __name__ == "__main__":
    sys.exit(main())
