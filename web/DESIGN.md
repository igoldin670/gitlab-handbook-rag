# Design system

The page has one job: let someone see where an answer came from. Everything below serves that.

The values live in [tokens.css](tokens.css). The page's styles are in [page.css](page.css), and the map is drawn by [map.js](map.js) with [three.js](https://threejs.org) 0.180.0, which is included in [vendor](vendor) so nothing loads from the internet.

## Three rules

1. **Orange means evidence.** It marks the pieces a search found and the sources an answer cites. An outlined number means found, a solid one means cited, both on the map and in the list. No region on the map is orange. The one exception is the outline around whatever the keyboard is on.
2. **The model and the handbook never look alike.** The model's words are sans-serif on charcoal. The handbook's own words are serif on white paper. A reader can always tell a quote from a summary.
3. **Everything that looks like data is data.** Each ball is a real chunk. Each thin line joins a chunk to its nearest neighbor by full embedding. Balls fade when the country filter drops them.

## The map

Each of the 951 chunks has an embedding of 384 numbers. t-SNE squeezes those into 3, keeping similar chunks close. It is a simplified view:

| Way of flattening | True nearest neighbors kept (10 per chunk) |
|---|---|
| PCA | 15% |
| t-SNE (used) | 56% |

The search itself always uses all 384 numbers, never the map. Your question has no exact place on the map, so it is drawn in the middle of the 5 pieces it found. When those 5 are far apart, the search found pieces about different things.

## Color

The colors are GitLab's own, from its [brand color page](https://design.gitlab.com/brand-design/color/), plus the pink used on its website. The dot grid, square corners and gradient follow its website too. This is a personal project and not a GitLab product.

| Token | Use |
|---|---|
| `--stage` | Page background |
| `--raised` | Closed source cards |
| `--ink`, `--ink-soft` | Text, and quieter text, on charcoal |
| `--evidence`, `--on-evidence` | Found and cited pieces, and text on them |
| `--path-*` | The purple, pink and orange gradient from a question to its evidence |
| `--paper`, `--on-paper`, `--on-paper-soft` | Handbook text and the question box |
| `--region-*` | The four region colors on the map |

All text has a contrast of at least 4.5:1. Region colors have a key, and pointing at a piece shows its title. GitLab keeps its pink for gradients, and the map also uses it for the Americas, so the regions are easy to tell apart.

## Logo

[logo.svg](logo.svg) is this project's own mark: a white question joined to the piece that answers it (solid) and to one it only found (outlined). GitLab's logo is not used, because its [trademark guidelines](https://handbook.gitlab.com/handbook/marketing/brand-experience/trademark-guidelines/) don't allow it without permission.

## Type

GitLab Sans or Inter for the page if the computer has them, and otherwise Ubuntu or a similar font. Charter or Noto Serif for handbook text. No fonts are downloaded, so the page can look slightly different on another computer.

## Motion

| Token | Use |
|---|---|
| `--fast` (110 ms) | Hover |
| `--moderate` (240 ms) | Something arriving or changing |

Motion shows the steps of RAG: pieces fly from page order to their place by meaning, the filter dims the rest, lines reach the 5 pieces found, then dots travel back from the cited ones.

Clicking a source does three things at once: its card unfolds, the map flies to its ball, and rings spread from it. Closing the card flies back out. Pointing at a source makes its ball swell. While the model is reading, the found balls breathe and the gradient runs around the question box. The answer then appears word by word.

There is a pause button, and the system's "reduce motion" setting turns the movement off. In a browser without 3D graphics there is no map, and everything else still works.

## Where the ideas came from

Found through [awesome-design-systems](https://github.com/alexpate/awesome-design-systems):

- [GitLab Pajamas](https://design.gitlab.com/product-foundations/design-tokens/): its colors, and three layers of tokens, from raw value to meaning to part of the page
- [IBM Carbon](https://carbondesignsystem.com/elements/motion/overview/): motion times and curves
