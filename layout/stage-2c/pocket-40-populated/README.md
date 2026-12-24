# CARTBOY 40R · display study

[Front and rear](straight.png) · [Angled views](oblique.png) · [Underlying artwork](../check-40/proof.png)

KiCad 10.0.6 renders of `pocket-40/Pocket.kicad_pcb` (SHA256 `6eece9f89b6785e8130ceadae56d9c2e565342c9f0650b8f4f7976a9cfa767dd`). The [model inventory](coverage.json) matches all 142 fitted entries in parts.csv, 82 front and 60 rear. The 20 bare sites have no component models. The display is additional. The render copy differs from the source only in 3D models. The existing cherry mask and white ink were retained.

The ER-TFT1.54-3 non-touch outline on drawing page 6 gives a 31.52 × 33.72 × 1.55 mm module and a 27.74 mm square active area. Top left in board coordinates: (1.49, 1.93) mm module, (3.38, 3.38) mm active. Glass is off. The nominal 3.25 mm seat, 1.50 mm radius, 27.95 mm tail and 0.75 mm connector entry height use the project's [flex study](../pocket-05/flex.py). The centreline crosses the slot at y=37.911 mm. The tail obscures the rear portrait in this pose. Its shoulder, conductor pattern, opacity and bends are illustrative, as are the glass finish, colours, and package envelopes including J102 and U118–U121. No case, supports, battery or loose accessories shown.

This is a visual mock-up, not a fit test, assembly drawing or power approval. Retain [40R holds](../check-40/README.md).
