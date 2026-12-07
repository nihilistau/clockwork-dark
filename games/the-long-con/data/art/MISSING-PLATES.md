# Missing plates — THE LONG CON

27 subject(s) are authored in `subjects.yaml` and have no image in
`plates/`, so each falls through the resolution chain to the procedural
silhouette.
One of them is `the_office`, the entry location, which is why a new run
opens on a placeholder.

**Generated, not written.** Every prompt below is the output of
`engine.media.art.render_prose` / `render_tags` against the shipped
`subjects.yaml`, so it is exactly what the live pipeline would send — not a
fourth copy of the art voice free to drift from the three that ship. After
editing a subject, re-run the generator rather than editing the prompts here:

```powershell
.\.venv\Scripts\python.exe scripts\art_missing.py --game the-long-con
```

## Order to work in

1. **`the_office`** — the entry location, so this is the first screen of
   every new run.
2. The rest, in any order. Each one only shows up if the player goes there.

## Sizes

| Kind | Size | Directory |
| --- | --- | --- |
| location | 1344x768 | `scenes/` under `paths.art_root` |
| portrait | 768x1024 | `portraits/` under `paths.art_root` |
| item | 256x256 | `items/` under `paths.art_root` |

Read from `subjects.yaml`'s `formats:` block, which is also what the live Grok
and ComfyUI providers size their requests from — so generating by hand and
generating through the pipeline land the same shape. `tests/test_story_art.py`
holds that block to the plates actually on disk. JPEG, same as the rest.

## After the files land

`scripts/generate_art.py --game the-long-con --promote` writes each plate the
generator made into `manifest.yaml` itself. For a plate made by hand, add it
under its kind: a location's plates go under `times: {<daypart>: ...}` (or
`base:` for a location whose subject declares no `times:` -- note that a
`base:` then answers every daypart); portraits and items take a bare path.
Paths are relative to `paths.art_root`. The ready-to-paste block is at the
bottom.

---

## Locations (8)

### `the_office`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/the-office-dawn.jpg`

**Grok Imagine** (prose)

```text
Two rooms of a private detective's office over a laundry. Visible detail: a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain. The office empty, the cot slept in, a coat over the chair, grey first light through a rain-streaked window. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Two rooms of a private detective's office over a laundry, a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain, the office empty, the cot slept in, a coat over the chair, grey first light through a rain-streaked window, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/the-office-day.jpg`)</summary>

- **File:** `scenes/the-office-day.jpg`

**Grok Imagine** (prose)

```text
Two rooms of a private detective's office over a laundry. Visible detail: a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain. A woman in good gloves in the client chair, a photograph on the desk, flat rain light and the green shade of a desk lamp. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Two rooms of a private detective's office over a laundry, a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain, a woman in good gloves in the client chair, a photograph on the desk, flat rain light and the green shade of a desk lamp, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/the-office-dusk.jpg`)</summary>

- **File:** `scenes/the-office-dusk.jpg`

**Grok Imagine** (prose)

```text
Two rooms of a private detective's office over a laundry. Visible detail: a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain. The desk lamp on, papers squared, steam rising past the window from the laundry below, the green-shaded desk lamp, everything else going blue. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Two rooms of a private detective's office over a laundry, a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain, the desk lamp on, papers squared, steam rising past the window from the laundry below, the green-shaded desk lamp, everything else going blue, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/the-office-night.jpg`)</summary>

- **File:** `scenes/the-office-night.jpg`

**Grok Imagine** (prose)

```text
Two rooms of a private detective's office over a laundry. Visible detail: a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain. A glass and a bottle on the desk, the street lamp outside, one desk lamp, the window a black mirror. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Two rooms of a private detective's office over a laundry, a frosted glass door with a name painted on it seen from inside as pale shapes, a scarred desk, a client chair, a radiator under the window, a cot behind a half-drawn curtain, a glass and a bottle on the desk, the street lamp outside, one desk lamp, the window a black mirror, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `cadenza_bar`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/cadenza-bar-dawn.jpg`

**Grok Imagine** (prose)

```text
A low-ceilinged jazz bar with an untuned upright piano. Visible detail: a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling. Stools turned up on the bar, a till drawer open, one bulb over the till. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A low-ceilinged jazz bar with an untuned upright piano, a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling, stools turned up on the bar, a till drawer open, one bulb over the till, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/cadenza-bar-day.jpg`)</summary>

- **File:** `scenes/cadenza-bar-day.jpg`

**Grok Imagine** (prose)

```text
A low-ceilinged jazz bar with an untuned upright piano. Visible detail: a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling. Shut, chairs on tables, a mop bucket by the piano, rain light through a single high window. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A low-ceilinged jazz bar with an untuned upright piano, a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling, shut, chairs on tables, a mop bucket by the piano, rain light through a single high window, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/cadenza-bar-dusk.jpg`)</summary>

- **File:** `scenes/cadenza-bar-dusk.jpg`

**Grok Imagine** (prose)

```text
A low-ceilinged jazz bar with an untuned upright piano. Visible detail: a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling. The first drinkers in, the piano lid up, warm back-bar glow. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A low-ceilinged jazz bar with an untuned upright piano, a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling, the first drinkers in, the piano lid up, warm back-bar glow, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/cadenza-bar-night.jpg`)</summary>

- **File:** `scenes/cadenza-bar-night.jpg`

**Grok Imagine** (prose)

```text
A low-ceilinged jazz bar with an untuned upright piano. Visible detail: a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling. Full, every booth taken, a trio playing, amber back-bar light, faces half in shadow. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A low-ceilinged jazz bar with an untuned upright piano, a long bar with bottles lit from behind, a barmaid polishing a glass, booths in shadow, cigarette smoke under the ceiling, full, every booth taken, a trio playing, amber back-bar light, faces half in shadow, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `the_ledger_offices`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/the-ledger-offices-dawn.jpg`

**Grok Imagine** (prose)

```text
A city newspaper's newsroom and its basement morgue of files. Visible detail: rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers. The first edition bundles stacked by the loading door, grey light and one hanging lamp. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A city newspaper's newsroom and its basement morgue of files, rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers, the first edition bundles stacked by the loading door, grey light and one hanging lamp, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/the-ledger-offices-day.jpg`)</summary>

- **File:** `scenes/the-ledger-offices-day.jpg`

**Grok Imagine** (prose)

```text
A city newspaper's newsroom and its basement morgue of files. Visible detail: rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers. Every desk working, copy boys running, tall windows of rain light. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A city newspaper's newsroom and its basement morgue of files, rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers, every desk working, copy boys running, tall windows of rain light, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/the-ledger-offices-dusk.jpg`)</summary>

- **File:** `scenes/the-ledger-offices-dusk.jpg`

**Grok Imagine** (prose)

```text
A city newspaper's newsroom and its basement morgue of files. Visible detail: rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers. The night desk coming on, the basement morgue open, green-shaded lamps over the desks. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A city newspaper's newsroom and its basement morgue of files, rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers, the night desk coming on, the basement morgue open, green-shaded lamps over the desks, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/the-ledger-offices-night.jpg`)</summary>

- **File:** `scenes/the-ledger-offices-night.jpg`

**Grok Imagine** (prose)

```text
A city newspaper's newsroom and its basement morgue of files. Visible detail: rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers. The basement morgue, one drawer pulled out, a folder open on a table, a single bare bulb over the files. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A city newspaper's newsroom and its basement morgue of files, rows of typewriters, a caged lift, steel filing cabinets in the basement, bound volumes of old papers, the basement morgue, one drawer pulled out, a folder open on a table, a single bare bulb over the files, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `precinct_steps`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/precinct-steps-dawn.jpg`

**Grok Imagine** (prose)

```text
Worn granite steps up to a city police precinct house. Visible detail: steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside. A patrol car parked at the kerb, its engine ticking, grey dawn and the globe lamps either side of the door. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Worn granite steps up to a city police precinct house, steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside, a patrol car parked at the kerb, its engine ticking, grey dawn and the globe lamps either side of the door, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/precinct-steps-day.jpg`)</summary>

- **File:** `scenes/precinct-steps-day.jpg`

**Grok Imagine** (prose)

```text
Worn granite steps up to a city police precinct house. Visible detail: steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside. People coming and going, a reporter waiting on the steps, flat rain light on wet granite. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Worn granite steps up to a city police precinct house, steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside, people coming and going, a reporter waiting on the steps, flat rain light on wet granite, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/precinct-steps-dusk.jpg`)</summary>

- **File:** `scenes/precinct-steps-dusk.jpg`

**Grok Imagine** (prose)

```text
Worn granite steps up to a city police precinct house. Visible detail: steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside. The shift changing, uniforms on the steps, the globe lamps lit, the sky going dark. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Worn granite steps up to a city police precinct house, steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside, the shift changing, uniforms on the steps, the globe lamps lit, the sky going dark, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/precinct-steps-night.jpg`)</summary>

- **File:** `scenes/precinct-steps-night.jpg`

**Grok Imagine** (prose)

```text
Worn granite steps up to a city police precinct house. Visible detail: steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside. The steps empty, one lit window high up, the two globe lamps and the rain in them. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
Worn granite steps up to a city police precinct house, steps worn into shallow bowls, a brass rail gone green, double doors with frosted panes, a desk sergeant's lamp inside, the steps empty, one lit window high up, the two globe lamps and the rain in them, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `club_mirado`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/club-mirado-dawn.jpg`

**Grok Imagine** (prose)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door. Visible detail: gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs. The last table cleared, the doorman counting a roll of bills, one table lamp in a dark room. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door, gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs, the last table cleared, the doorman counting a roll of bills, one table lamp in a dark room, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/club-mirado-day.jpg`)</summary>

- **File:** `scenes/club-mirado-day.jpg`

**Grok Imagine** (prose)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door. Visible detail: gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs. Shut, cloths on the tables, a cleaner on the stairs, work lights, the gold dull. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door, gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs, shut, cloths on the tables, a cleaner on the stairs, work lights, the gold dull, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/club-mirado-dusk.jpg`)</summary>

- **File:** `scenes/club-mirado-dusk.jpg`

**Grok Imagine** (prose)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door. Visible detail: gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs. The band setting up, the first cars outside, table lamps lighting one by one. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door, gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs, the band setting up, the first cars outside, table lamps lighting one by one, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/club-mirado-night.jpg`)</summary>

- **File:** `scenes/club-mirado-night.jpg`

**Grok Imagine** (prose)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door. Visible detail: gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs. Full, money on the tables, the upstairs door shut, gold lamplight and black between the tables. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A nightclub of gold leaf and black lacquer, a doorman at its door, gold leaf walls turning green at the edges, a dance floor, tables with small lamps, a staircase to a room upstairs, full, money on the tables, the upstairs door shut, gold lamplight and black between the tables, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `hillcrest`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/hillcrest-dawn.jpg`

**Grok Imagine** (prose)

```text
A rich hillside street of gated houses above a port city. Visible detail: lawns like pressed felt, iron gates, a long drive up to a great house with one window lit. A parked car that has not moved all night, dew on its roof, grey mist and the lit window. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A rich hillside street of gated houses above a port city, lawns like pressed felt, iron gates, a long drive up to a great house with one window lit, a parked car that has not moved all night, dew on its roof, grey mist and the lit window, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/hillcrest-day.jpg`)</summary>

- **File:** `scenes/hillcrest-day.jpg`

**Grok Imagine** (prose)

```text
A rich hillside street of gated houses above a port city. Visible detail: lawns like pressed felt, iron gates, a long drive up to a great house with one window lit. A gardener at a hedge, the gates shut, flat overcast light, the city below in haze. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A rich hillside street of gated houses above a port city, lawns like pressed felt, iron gates, a long drive up to a great house with one window lit, a gardener at a hedge, the gates shut, flat overcast light, the city below in haze, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/hillcrest-dusk.jpg`)</summary>

- **File:** `scenes/hillcrest-dusk.jpg`

**Grok Imagine** (prose)

```text
A rich hillside street of gated houses above a port city. Visible detail: lawns like pressed felt, iron gates, a long drive up to a great house with one window lit. Cars coming up the hill to the great house, headlamps on the drive, the sky going violet. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A rich hillside street of gated houses above a port city, lawns like pressed felt, iron gates, a long drive up to a great house with one window lit, cars coming up the hill to the great house, headlamps on the drive, the sky going violet, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/hillcrest-night.jpg`)</summary>

- **File:** `scenes/hillcrest-night.jpg`

**Grok Imagine** (prose)

```text
A rich hillside street of gated houses above a port city. Visible detail: lawns like pressed felt, iron gates, a long drive up to a great house with one window lit. The street empty, rain on the hedges, one lit window at the top of the hill. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A rich hillside street of gated houses above a port city, lawns like pressed felt, iron gates, a long drive up to a great house with one window lit, the street empty, rain on the hedges, one lit window at the top of the hill, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `harbour_road`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/harbour-road-dawn.jpg`

**Grok Imagine** (prose)

```text
A wet harbour road between warehouses and the docks. Visible detail: cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit. A boat unloading, men carrying crates to a truck, grey dawn over the water, a lamp still burning. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A wet harbour road between warehouses and the docks, cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit, a boat unloading, men carrying crates to a truck, grey dawn over the water, a lamp still burning, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/harbour-road-day.jpg`)</summary>

- **File:** `scenes/harbour-road-day.jpg`

**Grok Imagine** (prose)

```text
A wet harbour road between warehouses and the docks. Visible detail: cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit. The weighbridge queue, a clerk at his window, flat rain light, wet steel. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A wet harbour road between warehouses and the docks, cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit, the weighbridge queue, a clerk at his window, flat rain light, wet steel, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/harbour-road-dusk.jpg`)</summary>

- **File:** `scenes/harbour-road-dusk.jpg`

**Grok Imagine** (prose)

```text
A wet harbour road between warehouses and the docks. Visible detail: cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit. A man in a raincoat under the third lamp, waiting, the third street lamp coming on. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A wet harbour road between warehouses and the docks, cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit, a man in a raincoat under the third lamp, waiting, the third street lamp coming on, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/harbour-road-night.jpg`)</summary>

- **File:** `scenes/harbour-road-night.jpg`

**Grok Imagine** (prose)

```text
A wet harbour road between warehouses and the docks. Visible detail: cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit. A car idling with its lights off, the road empty, one street lamp, the rest of the road in darkness. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A wet harbour road between warehouses and the docks, cobbles shining with rain, a weighbridge hut, trucks under tarpaulins, cranes over the water, every third street lamp lit, a car idling with its lights off, the road empty, one street lamp, the rest of the road in darkness, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

### `the_drying_room`

- **Size:** 1344x768

#### dawn

- **File:** `scenes/the-drying-room-dawn.jpg`

**Grok Imagine** (prose)

```text
A tiled cold room under a bonded warehouse. Visible detail: white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door. The room empty, water standing in the drains, a hand lamp held low, its beam on the tiles. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A tiled cold room under a bonded warehouse, white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door, the room empty, water standing in the drains, a hand lamp held low, its beam on the tiles, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

<details><summary>day (`scenes/the-drying-room-day.jpg`)</summary>

- **File:** `scenes/the-drying-room-day.jpg`

**Grok Imagine** (prose)

```text
A tiled cold room under a bonded warehouse. Visible detail: white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door. A coat hung on a rack, drying, a hand lamp's beam and the dark beyond it. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A tiled cold room under a bonded warehouse, white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door, a coat hung on a rack, drying, a hand lamp's beam and the dark beyond it, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>dusk (`scenes/the-drying-room-dusk.jpg`)</summary>

- **File:** `scenes/the-drying-room-dusk.jpg`

**Grok Imagine** (prose)

```text
A tiled cold room under a bonded warehouse. Visible detail: white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door. Footprints on the wet tiles leading to the racks, a hand lamp's narrow beam. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A tiled cold room under a bonded warehouse, white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door, footprints on the wet tiles leading to the racks, a hand lamp's narrow beam, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

<details><summary>night (`scenes/the-drying-room-night.jpg`)</summary>

- **File:** `scenes/the-drying-room-night.jpg`

**Grok Imagine** (prose)

```text
A tiled cold room under a bonded warehouse. Visible detail: white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door. The steel door ajar, the stairs beyond it black, a hand lamp set on the floor, its light thrown upward. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A tiled cold room under a bonded warehouse, white tiles stained with damp, drains in the floor, racks along one wall, a drip from the ceiling, a steel door, the steel door ajar, the stairs beyond it black, a hand lamp set on the floor, its light thrown upward, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

</details>

---

## Portraits (6)

### `npc_delphine`

- **File:** `portraits/npc-delphine.jpg`
- **Size:** 768x1024

**Grok Imagine** (prose)

```text
An adult woman in her thirties in a good coat and gloves, sitting very still. Visible detail: a dark cloche hat, gloves she has not taken off, a handbag on her knee, a face composed around a story. A detective's client chair, a rain-streaked window behind her, controlled, careful, true in every part but the shape. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
An adult woman in her thirties in a good coat and gloves, sitting very still, a dark cloche hat, gloves she has not taken off, a handbag on her knee, a face composed around a story, a detective's client chair, a rain-streaked window behind her, controlled, careful, true in every part but the shape, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `npc_sonia`

- **File:** `portraits/npc-sonia.jpg`
- **Size:** 768x1024

**Grok Imagine** (prose)

```text
An adult woman barkeep in her forties behind a jazz bar. Visible detail: sleeves rolled, a polishing cloth, sharp eyes that remember everything, a pencil behind one ear. Bottles lit from behind, the bar's dark wood, warm, dry, keeping her own books. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
An adult woman barkeep in her forties behind a jazz bar, sleeves rolled, a polishing cloth, sharp eyes that remember everything, a pencil behind one ear, bottles lit from behind, the bar's dark wood, warm, dry, keeping her own books, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `npc_ruse`

- **File:** `portraits/npc-ruse.jpg`
- **Size:** 768x1024

**Grok Imagine** (prose)

```text
An adult police lieutenant in his fifties in a rumpled suit. Visible detail: a loosened tie, a badge on his belt, a heavy face, a file under his arm. A precinct office, a frosted glass partition behind him, tired, watchful, an old partner who has not forgiven. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
An adult police lieutenant in his fifties in a rumpled suit, a loosened tie, a badge on his belt, a heavy face, a file under his arm, a precinct office, a frosted glass partition behind him, tired, watchful, an old partner who has not forgiven, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `npc_farrow`

- **File:** `portraits/npc-farrow.jpg`
- **Size:** 768x1024

**Grok Imagine** (prose)

```text
An adult newspaper reporter in her forties at a typewriter. Visible detail: ink on her fingers, a cigarette burning in an ashtray, a folder held shut under one hand. A newsroom desk, a green-shaded lamp, quick, bargaining, wants something she can print. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
An adult newspaper reporter in her forties at a typewriter, ink on her fingers, a cigarette burning in an ashtray, a folder held shut under one hand, a newsroom desk, a green-shaded lamp, quick, bargaining, wants something she can print, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `npc_sarn`

- **File:** `portraits/npc-sarn.jpg`
- **Size:** 768x1024

**Grok Imagine** (prose)

```text
An adult nightclub owner in his sixties in evening dress. Visible detail: silver hair, a gold signet ring, a cigar, a stillness that the room arranges itself around. A booth upstairs at a gold-leaf club, courteous, patient, owns the weather. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
An adult nightclub owner in his sixties in evening dress, silver hair, a gold signet ring, a cigar, a stillness that the room arranges itself around, a booth upstairs at a gold-leaf club, courteous, patient, owns the weather, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `npc_pell`

- **File:** `portraits/npc-pell.jpg`
- **Size:** 768x1024

**Grok Imagine** (prose)

```text
An adult street dealer in his thirties under a street lamp. Visible detail: a raincoat with deep pockets, a flat cap, a carton under one arm, a quick smile. A wet harbour road, the third lamp overhead, friendly, quick, selling what came off a boat. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
An adult street dealer in his thirties under a street lamp, a raincoat with deep pockets, a flat cap, a carton under one arm, a quick smile, a wet harbour road, the third lamp overhead, friendly, quick, selling what came off a boat, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

## Items (7)

### `carton_of_cigarettes`

- **File:** `items/carton-of-cigarettes.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
A carton of cigarettes in plain paper wrapping. Visible detail: a torn corner, one pack half out, a book of matches on top. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A carton of cigarettes in plain paper wrapping, a torn corner, one pack half out, a book of matches on top, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `bonded_rye`

- **File:** `items/bonded-rye.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
A bottle of rye whiskey with its tax stamp intact. Visible detail: amber glass, a paper stamp over the cork, a heavy shoulder. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A bottle of rye whiskey with its tax stamp intact, amber glass, a paper stamp over the cork, a heavy shoulder, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `press_pass`

- **File:** `items/press-pass.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
A worn newspaper press pass in a leather holder. Visible detail: a small photograph and blank ruled lines, the leather cracked. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A worn newspaper press pass in a leather holder, a small photograph and blank ruled lines, the leather cracked, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `filed_watch`

- **File:** `items/filed-watch.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
A gold pocket watch with a bright filed patch on its case. Visible detail: good movement, the chain coiled beside it, the filed patch catching the light. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A gold pocket watch with a bright filed patch on its case, good movement, the chain coiled beside it, the filed patch catching the light, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `weighbridge_carbon`

- **File:** `items/weighbridge-carbon.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
The blue second sheet of a weighbridge docket. Visible detail: carbon-paper blue, ruled columns as faint shapes, a crease where it was folded twice. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
The blue second sheet of a weighbridge docket, carbon-paper blue, ruled columns as faint shapes, a crease where it was folded twice, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `hand_lamp`

- **File:** `items/hand-lamp.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
A battered electric hand lamp with a round glass lens. Visible detail: dented steel body, a wire handle, the lens scratched. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A battered electric hand lamp with a round glass lens, dented steel body, a wire handle, the lens scratched, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

### `the_dry_coat`

- **File:** `items/the-dry-coat.jpg`
- **Size:** 256x256

**Grok Imagine** (prose)

```text
A man's overcoat folded on a desk, bone dry. Visible detail: good wool, the collar turned, not a drop of rain on it. Laid on a scarred dark desk top, a single desk lamp from one side. 1940s port-city noir illustration, wet granite and gold leaf going green, rain on every surface, one practical light source in the frame and deep shadow everywhere else, film grain, painterly, no text or lettering anywhere in the frame.
```

**ComfyUI** (tags)

```text
A man's overcoat folded on a desk, bone dry, good wool, the collar turned, not a drop of rain on it, laid on a scarred dark desk top, a single desk lamp from one side, 1940s film noir illustration, port city, wet granite, tarnished gold leaf, verdigris, rain-slick, single practical light, deep shadow, film grain, painterly, no text, no watermark
```

---

## Manifest block to paste

```yaml
locations:
  the_office:
    times:
      dawn: scenes/the-office-dawn.jpg
      day: scenes/the-office-day.jpg
      dusk: scenes/the-office-dusk.jpg
      night: scenes/the-office-night.jpg
  cadenza_bar:
    times:
      dawn: scenes/cadenza-bar-dawn.jpg
      day: scenes/cadenza-bar-day.jpg
      dusk: scenes/cadenza-bar-dusk.jpg
      night: scenes/cadenza-bar-night.jpg
  the_ledger_offices:
    times:
      dawn: scenes/the-ledger-offices-dawn.jpg
      day: scenes/the-ledger-offices-day.jpg
      dusk: scenes/the-ledger-offices-dusk.jpg
      night: scenes/the-ledger-offices-night.jpg
  precinct_steps:
    times:
      dawn: scenes/precinct-steps-dawn.jpg
      day: scenes/precinct-steps-day.jpg
      dusk: scenes/precinct-steps-dusk.jpg
      night: scenes/precinct-steps-night.jpg
  club_mirado:
    times:
      dawn: scenes/club-mirado-dawn.jpg
      day: scenes/club-mirado-day.jpg
      dusk: scenes/club-mirado-dusk.jpg
      night: scenes/club-mirado-night.jpg
  hillcrest:
    times:
      dawn: scenes/hillcrest-dawn.jpg
      day: scenes/hillcrest-day.jpg
      dusk: scenes/hillcrest-dusk.jpg
      night: scenes/hillcrest-night.jpg
  harbour_road:
    times:
      dawn: scenes/harbour-road-dawn.jpg
      day: scenes/harbour-road-day.jpg
      dusk: scenes/harbour-road-dusk.jpg
      night: scenes/harbour-road-night.jpg
  the_drying_room:
    times:
      dawn: scenes/the-drying-room-dawn.jpg
      day: scenes/the-drying-room-day.jpg
      dusk: scenes/the-drying-room-dusk.jpg
      night: scenes/the-drying-room-night.jpg
portraits:
  npc_delphine: portraits/npc-delphine.jpg
  npc_sonia: portraits/npc-sonia.jpg
  npc_ruse: portraits/npc-ruse.jpg
  npc_farrow: portraits/npc-farrow.jpg
  npc_sarn: portraits/npc-sarn.jpg
  npc_pell: portraits/npc-pell.jpg
items:
  carton_of_cigarettes: items/carton-of-cigarettes.jpg
  bonded_rye: items/bonded-rye.jpg
  press_pass: items/press-pass.jpg
  filed_watch: items/filed-watch.jpg
  weighbridge_carbon: items/weighbridge-carbon.jpg
  hand_lamp: items/hand-lamp.jpg
  the_dry_coat: items/the-dry-coat.jpg
```
