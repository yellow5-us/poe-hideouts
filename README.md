# Path of Exile hideouts

Hideout templates for Path of Exile and Path of Exile 2.

## Use a template

1. Open `poe` (Path of Exile) or `poe2` (Path of Exile 2).
2. Open the folder for your hideout, then a template.
3. Download its `.hideout` file.
4. In game, go to your hideout, open the decoration editor and choose **Import**.

Each template only imports into the hideout its folder is named after.

## Paid decorations

Each template has a `.json` file next to it.
If `mtx` is `true`, the template uses decorations that in-game vendors don't sell.
`mtx_decorations` lists them. Most are shop items; a few are earned, like trophies.
The game leaves out any decoration you don't own.

## Layout

```
poe2/felled/cozy-library/cozy-library.hideout
poe2/felled/cozy-library/cozy-library.json
```

- `tools/templates.py write <folder>` writes a template's `.json`.
- `tools/templates.py check` checks every template. Pull requests run it too.
- `poe2/README.md` holds notes for building PoE 2 templates.
- `data/` lists every decoration and whether vendors sell it.
  It's rebuilt weekly from the game's files by `tools/build_decorations.py`.
