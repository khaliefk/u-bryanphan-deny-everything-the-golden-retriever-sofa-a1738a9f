# Deny Everything: The Golden Retriever Sofa Cushion Contest

![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)
![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/khaliefk/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/khaliefk/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)

Entry for the make.fun bounty
[Deny Everything: The Golden Retriever Sofa Cushion Contest](https://make.fun/c/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f).

A golden retriever sits chest-out on the sofa in the wreckage of the seat
cushion, stuffing on his head, on his nose and round his collar, a torn
hole gaping under his front paws and a trail of fluffy paw prints leading
straight to him. His eyelids are heavy, his pupils have slid as far from
the evidence as they can go, and his tongue is out. Nothing happened.

## How it works

`main.py` draws the whole editorial cartoon procedurally with the Python
standard library only: a scanline rasteriser (polygons, rotated ellipses,
thick bezier strokes) renders the room, teal sofa, burst cushion and dog
at 2x, then box-downscales to 1024x1024 for clean edges and encodes the
PNG by hand with `zlib`. A fixed seed makes every run byte-identical.
No image files are shipped; the picture exists only as code.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (falls back to `output/entry.png` when
`/output` is not writable), 1024x1024 PNG, well under 1 MiB.
Requires Python 3 only, no third-party packages.

## Files

- `main.py`: the drawing program, the entire entry.
- `README.md`: this file.
- `LICENSE`: MIT license.
