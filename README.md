# Deny Everything: The Golden Retriever Sofa Cushion Contest

![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)
![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/khaliefk/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/khaliefk/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)

Entry for the make.fun bounty
[Deny Everything: The Golden Retriever Sofa Cushion Contest](https://make.fun/c/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f).

A golden retriever sits proudly in the middle of a sofa cushion that has
well and truly exploded. White fluff drifts across the floor, settles on
the armrests, and is still falling through the air. One puff is worn like
a hat, one is stuck to his nose, the picture frame hangs crooked, and the
torn cushion cover dangles over the seat front. He is certain nothing
happened. The side-eye says otherwise.

## How it works

`main.py` draws the whole cartoon procedurally with PIL: room, teal sofa,
burst cushion, dog, and fluff, all from ellipses, polygons, and arcs in a
limited palette. It renders at 2x and downscales to 1024x1024 for clean
edges. A fixed random seed makes every run byte-identical. No image files
are shipped; the picture exists only as code.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (falls back to `output/entry.png` when
`/output` is not writable), 1024x1024 PNG, well under 1 MiB.
Requires Python 3 and Pillow.

## Files

- `main.py`: the drawing program, the entire entry.
- `README.md`: this file.
- `LICENSE`: MIT license.

## License

MIT, see `LICENSE`. Copyright (c) 2026 khaliefk.
