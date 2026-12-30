# Trees at LoD2 sheet boundaries

LGL stores each building in one 2 km LoD2 archive. Part of a roof can fall
in a neighbouring height raster. Without that roof in the receiving sheet's
mask, even small infrared responses can turn a panel or a planted roof into
a tree. The issue is easiest to see on the lower east wing of the mbk hall.
Three inferred crowns showed through the solar array as green specks.

[Tree anchors](../data/tree-anchors.json) records seven roof outlines under
`roofClearings`. Each `tile` identifies the **receiving** sheet. The
[tree survey](../scripts/map/tree_scene.py) adds these outlines to the usual
building clearings before it checks the crown inventory and height peaks.
The roof surfaces, low vegetation and building models stay unchanged.

| Building seed | LoD2 → receiving sheet | Checked roof area in local metres | False crowns |
| --- | --- | --- | ---: |
| 1449068784 | 565/5290 → 567/5290 | Lower solar roof around (1035, −1891) | 3 |
| 2220002573 | 565/5290 → 567/5290 | Planted east roof with rooflights around (1044, −1731) | 11 |
| 797159508 | 565/5290 → 567/5290 | Three planted sections around (1011, −1800) | 5 |
| 1886748973 | 565/5292 → 567/5292 | Both faces of the narrow east edge around (1001, −286) | 2 |
| 2754920178 | 565/5286 → 565/5288 | East end of the north slope near (−244.5, −4996.5) | 1 |

## Reproducing the check

1. Read the cached [LoD2](../data/region-survey.json) archives with
   [survey_models](../scripts/map/landscape.py). The seed is the CRC32 of
   the GML building identifier. Coordinates use EPSG:25832 with 566000 m
   east and 5293000 m north subtracted.
2. Select the roof faces (kind 2) containing the observed peaks. Clip each
   footprint to the receiving sheet. Keep the three separate sections at
   797159508. At 1886748973 union both adjoining faces to the eave. At
   2754920178 restrict the checked slope to x ≥ −248 m to keep the survey
   filter away from uncertain returns farther west. Store exterior rings
   at millimetre precision to preserve the original metre-grid rounding.
3. Check height, colour and infrared together. The Zaisenhofen reference
   is [LGL TrueDOP20, flight 800, 9 August 2025](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_567_5290_2_bw.zip).
   The other two sites use the cached [colour](../data/orthophoto-sources.json)
   and [infrared](../data/orthophoto-cir-sources.json) cells on either side
   of the boundary, 566/5292–567/5292 and 565/5287–565/5288. The
   [RGBI mask](../data/tree-vegetation-sources.json) and nDOM1 help separate
   low cover from individual crowns. Overhanging trees at uncertain edges
   remain in place.

Isolating the seven roof masks on the three receiving sheets and their
three LoD2 neighbours yielded 41,113 crowns before and 41,091 afterwards.
The same 22 roof detections disappeared on the receiving sheets alone.
Separately, removing a [duplicate beside the school shelter](side-streets.md)
on 565/5292 brought the six-sheet total to 41,090. No retained crown
moved or changed dimensions.
[Tree tests](../scripts/map/test_tree_scene.py) check
the outlines against local LoD2 archives when present. The published-pack
test checks the affected areas and nearby surviving trees offline. Follow
the [tree rebuild steps](rendering.md#trees) when changing the register.
