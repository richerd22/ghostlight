# The Ghost Light - source

`build.py` turns `content/` (markdown parts, source tables and JSON data) into the static site at the repo root.

    GHOSTLIGHT_REPORT=src/content GHOSTLIGHT_OUT=. STRICT=1 python3 src/build.py
    GHOSTLIGHT_OUT=. python3 src/og.py <source count>

Footnotes are `[^key]` in the parts; keys map to URLs in `content/frag/*-sources.tsv`.
Datasets (`*-superstitions.json`, `*-fires.json`, `*-ghosts.json`) become /superstitions/, /stage-fires/ and /theater-ghosts/, each also published as JSON.
The stage on the front page is CSS and inline SVG; `app.js` moves the light. `about_note.py` adds the footer note and writes /about/.
Fonts: Big Shoulders Stencil, Courier Prime and Libre Caslon Text, all SIL Open Font License.
