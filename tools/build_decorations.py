#!/usr/bin/env python3
"""Build data/<game>/decorations.json from the game's own tables.

The tables come from repoe-fork/dat-export, which publishes the game's data
files as CSV after each patch. For every hideout decoration this keeps:

- hash:   the number a .hideout file uses for the decoration
- name:   its English name (names can change between patches, hashes don't)
- vendor: true if an in-game vendor sells it, false if it has to be owned
          some other way (bought in the shop, or earned, like a trophy)

Pets are included too: a hideout can hold them. A pet that isn't also in the
decoration table is a shop item.

Usage: tools/build_decorations.py [dat-export commit or branch, default HEAD]
Standard library only.
"""

import csv
import io
import json
import pathlib
import re
import sys
import urllib.request

REPO = "repoe-fork/dat-export"
GAMES = {"poe": "version.txt", "poe2": "version2.txt"}
PET = re.compile(r"^Metadata/Items/Pets?/")
ROOT = pathlib.Path(__file__).resolve().parent.parent

csv.field_size_limit(1 << 30)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "poe-hideouts-build"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8")


def resolve(ref):
    """The full commit id for ref, so the output names exactly what it was built from."""
    data = json.loads(fetch(f"https://api.github.com/repos/{REPO}/commits/{ref}"))
    return data["sha"]


def table(commit, game, name):
    url = f"https://raw.githubusercontent.com/{REPO}/{commit}/current/{game}/heuristics/csv/{name}.csv"
    return list(csv.DictReader(io.StringIO(fetch(url))))


def build(commit, game, version_file):
    mtx_types = table(commit, game, "MtxTypes")
    game_specific = table(commit, game, "MtxTypeGameSpecific")
    doodads = table(commit, game, "HideoutDoodads")

    decorations = []
    for d in doodads:
        mtx = mtx_types[int(game_specific[int(d["MtxTypeGameSpecific"])]["Type"])]
        decorations.append({
            "hash": int(mtx["HASH32"]),
            "name": mtx["Name"],
            "vendor": d["IsNonMasterDoodad"] != "1",
        })
    known = {x["hash"] for x in decorations}
    for mtx in mtx_types:
        if PET.match(mtx["Id"]) and int(mtx["HASH32"]) not in known:
            decorations.append({"hash": int(mtx["HASH32"]), "name": mtx["Name"], "vendor": False})
    decorations.sort(key=lambda x: x["hash"])

    hashes = [x["hash"] for x in decorations]
    if len(hashes) != len(set(hashes)):
        sys.exit(f"{game}: duplicate decoration hashes in the source data")

    header = {
        "game_version": fetch(f"https://raw.githubusercontent.com/{REPO}/{commit}/{version_file}").strip(),
        "source": f"https://github.com/{REPO}/tree/{commit}",
    }
    # One decoration per line, so a patch's changes show as changed lines.
    lines = [json.dumps(x, ensure_ascii=False) for x in decorations]
    body = ",\n".join("    " + line for line in lines)
    head = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in header.items())
    text = "{\n" + head + ',\n  "decorations": [\n' + body + "\n  ]\n}\n"
    json.loads(text)  # the output must stay valid JSON

    out = ROOT / "data" / game / "decorations.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    vendor = sum(x["vendor"] for x in decorations)
    print(f"{game} {header['game_version']}: {len(decorations)} decorations, "
          f"{len(decorations) - vendor} not sold by vendors -> {out.relative_to(ROOT)}")


def main():
    commit = resolve(sys.argv[1] if len(sys.argv) > 1 else "HEAD")
    for game, version_file in GAMES.items():
        build(commit, game, version_file)


if __name__ == "__main__":
    main()
