# Doodle QR

A Claude plugin that draws QR codes as messy doodles. The strokes are the data: there is no
grid of dots, and no logo pasted over the middle.

![A doodle of a steaming coffee cup, a cloud and some lettering that scans as a QR code](skills/doodle-qr/examples/husniadil/qr.png)

This one opens [husniadil.com](https://husniadil.com).

## Install

Claude Code:

```text
/plugin marketplace add husniadil/doodle-qr
/plugin install doodle-qr@doodle-qr
```

Other agents that read `SKILL.md`: copy the `skills/doodle-qr/` folder into the agent's
skills folder.

## Try it

- Make a doodle QR for https://example.com with a cat and a potted plant.
- Draw a scribble QR code that opens my portfolio, in dark green on cream, with the word "hi".
- Make a hand-drawn QR for our cafe menu link with a coffee cup and a croissant.

You get a PNG and an SVG.

## What it runs

Claude writes a small Python file with the link, the colours and the strokes, then runs
`skills/doodle-qr/scripts/doodle_qr.py` on it. The script works offline and sends nothing
anywhere. It needs Python 3 and six packages, which Claude installs from PyPI:

```bash
python3 -m pip install numpy opencv-python-headless reedsolo segno cairosvg zxing-cpp
```

To run it by hand:

```bash
python3 skills/doodle-qr/scripts/doodle_qr.py skills/doodle-qr/examples/husniadil/art.py out
```

The script reads its own code back at three sizes and in 100 simulated photos, and prints
the result.

## How it works

- A scanner samples only the centre of each cell, so a line can go anywhere between centres.
- A short link fills a small part of the code. Scanners do not check the padding, so the
  script picks those bits to put dark cells under the drawing.
- Strokes are bent onto dark centres and away from light ones. The dark cells left over
  become small hearts, stars and dashes.

## Limits

- Short links work best. A long one leaves less room for the drawing.
- Some strict readers fail on the hand-drawn corner squares. Try the code on a real phone
  before you print it.

## License

MIT
