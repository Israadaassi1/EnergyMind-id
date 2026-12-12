# Source of the 3D presentation

`../SHAHID_Pitch_Deck.html` is built from these files: one offline HTML page with three.js and the fonts embedded.
Every result shown in it is SIMULATED on SimBench networks.

```
npm install
node build.mjs        # writes SHAHID_Pitch_Deck.html here; copy it to ../
```

- `src/index.html`: the slides, their text and the speaker notes (`data-notes`; `[Click]` marks a step).
- `src/main.js`: slide order, steps and pace; `src/scene.js`: the 3D neighbourhood (an illustration, it decides nothing).
- `src/styles.css`: the look of the SHAHID 3D stage (`../../stage/`).
- `src/chart.jpg`: the classifier comparison figure used on backup slide 1.

Keys: Right arrow, Space or click = next; Left = back; F = fullscreen; N = speaker notes; P = auto-play;
End = first backup slide.
