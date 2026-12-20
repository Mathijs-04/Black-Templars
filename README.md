# Black Templars

A dark shrine around John Blanche's Black Templars painting. One candle burns. Press it to pick it up, carry its flame to
the other thirty wicks, and the shrine wakes when the last one is lit. Let go and the candle falls.

With the keyboard: Tab to the candle, Enter to take or drop it, arrow keys to carry it.

## The page
Plain files, no build step: `index.html`, `shrine.js`, `layout.js` and `img/`. All paths are relative, so it works in a
subfolder. Every push to `main` publishes those files to https://mathijs-04.github.io/Black-Templars/ through
`.github/workflows/pages.yml`. This needs Settings, Pages, Source set to "GitHub Actions" once.

- Locally: `python -I tools/serve.py 8790`, then open http://localhost:8790
- `python build.py` puts everything in one file, `black-templars.html`, that opens with a double-click
- `?lit` at the end of the address starts with every candle burning

## How it stays light
One painted colour picture, times one small grey picture per group of candles. Small screens load them at half size. A slow
machine first loses the candle's cast shadows, then some sharpness; at rest the page draws 30 pictures a second. Without
WebGL2 it shows `img/still.webp`, the finished shrine.

## Changing the art
`render/scene.py` models the shrine and renders each light on its own (Blender's `bpy`, with a graphics card), and
`render/pack.py` paints it: pigment, ink, edges, carving and hatching. Run `scene.py --out DIR`, then `pack.py DIR`.
It needs the painting as `Black-Templars.webp` in the project root; that file isn't in the repository.
