# Solmara Cutest Dog

Entry for the make.fun bounty **"Cutest Dog Picture Showdown"** ($2).

A happy golden puppy with big floppy ears sits in a woven basket in a
sunny garden — butterflies, flowers, floating hearts, a bone toy, and a
wagging tail. The puppy wears a red collar with a gold heart tag. Drawn entirely in code: pure Python 3 standard library
only (no Pillow, no numpy, no third-party packages), deterministic, no
network. The PNG is generated pixel-by-pixel with a hand-written encoder
(`zlib` + `struct`).

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png`
(default `/output/entry.png`).
