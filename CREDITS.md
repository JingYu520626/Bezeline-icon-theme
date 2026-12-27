# Credits and trademark notice

Bezeline is an unofficial icon theme. Application names, logos and brand
artwork remain trademarks or copyrights of their respective owners; their use
here does not imply endorsement or affiliation.

## Artwork sources

Each icon's original source is recorded verbatim in the `原版来源` column of
[`processing/processing.csv`](processing/processing.csv). The extraction and
rendering steps that turn that source into the committed SVG are recorded in
the `图案处理记录` column. Most artwork comes from the corresponding
application's installed icon files; several icons were redrawn or extracted
with the pipeline in [`tools/`](tools/). Original artwork, intermediate files
and the working copy live in the separate `Bezeline-work` directory outside
this repository.

Design conventions were studied with reference to the Colloid icon theme
(GPL-3.0), Dux Icons (MIT), Lisse (MIT), figma-squircle (MIT), Haru
(artwork CC BY-SA 4.0, code GPL-3.0) and Numix Square (GPL-3.0).  The
squircle container is adapted from Dux Icons (MIT; license included below);
apart from that template, no code or artwork from those projects is included
in this repository.  Earlier drafts that referenced Colloid artwork were
replaced: the Clash cat is traced from the official Clash.Meta 512px logo,
the Xmind ribbons are extracted from the application's own icon and
recoloured with our own gradient, and the BakaXL/Koodo background colours
are sampled from their own source icons.  Design references remain in the
working directory, not in this repository.

## Container template

The squircle container is based on Dux Icons
(`https://github.com/duxlabs-dev/dux-icons`), MIT licensed. Its copyright and
permission notice is included verbatim in
[`licenses/Dux-MIT.txt`](licenses/Dux-MIT.txt). The reusable SVG template is
[`tools/container.svg`](tools/container.svg).

## Tooling

Build and maintenance scripts use Python with Pillow and NumPy, and the
system `gi`/`Rsvg` bindings for SVG rendering. They live in [`tools/`](tools/)
and are part of this repository; original artwork and intermediate PNG/SVG
files stay in `Bezeline-work`.

## License of this repository

The original theme structure, documentation and scripts authored for
Bezeline are provided under the MIT License in [LICENSE](LICENSE). That
licence does not grant rights to third-party application artwork or brands.
