# St. Gallus und Ulrich

The [parish church model](../scripts/map/parish_church.py) follows LGL LoD2
building 3516320319. Check the [whole church](https://isometric-kisslegg.dietenberger.me/?view=1825,1428,3),
the [south side](https://isometric-kisslegg.dietenberger.me/?view=1825,1428,5.5)
and the [clock tower](https://isometric-kisslegg.dietenberger.me/?view=1750,1416,6).

## What the sources show

The LoD2 south wall drops by 0.63 m along its 41.9 m run. The short gable
above the porch, the 4.29 m radius of the chapel wall and the nave ridge at
28.08 m above the atlas datum anchor the details. The tower is a special
case. The orthophoto and the height grid show one tower. A second tall
projection north of the tower in the survey would pass through the new
cupola. The renderer omits that projection and the simplified pyramid
from both the visible surfaces and the shadow calculation. The high tower
walls remain.

The local DGM1 and nDOM1 grids put the broad upper part of the cupola near
49.2 m above datum. The 1 m grid cannot resolve the thin staff and cross.
Their illustrated tip reaches 54.45 m above datum. All these heights use
640 m as the local zero. The [municipal description](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/barockkirche),
[south elevation](https://www.montaregio.de/de/regionen/allgaeu/westallgaeu/kisslegg.html)
and [exterior views](https://www.visitbiberach.de/attraktion/barockkirche-st.-gallus-und-ulrich-mit-augsburger-silberschatz-256ace6659)
informed the two bulb profiles, shutters, painted sundial, arched window
spacing, clock and crest. Colours, glazing, trim, dial dimensions and the
small roof fittings are artistic estimates. Both faces show a fixed 10:10
as part of the painting.

The [churchyard](../scripts/map/churchyard.py) follows the pale paving
around the chapel in the pinned 0.5 m DOP20 tile `565-5293.jpg`. The WMS
returned blank pictures for the closer crop on 2026-12-29. The OSM Kirchweg
steps start at (−33.0, 30.1) and descend to (−40.1, 10.2). DGM1 drops
from about 8.5 to 4.7 m here, with a landing near 6.35 m. The terrace
edge follows the break in that slope. The wall finish, two flights with
22 steps, narrow planted margin and handrails are interpretations. The
exact step count and rail shape could not be verified in the aerial view.

## Scale in the atlas camera

Widths follow the corresponding wall in the oblique projection. Heights
project at 3.8 × cos(38°) native pixels per metre. The 7–11 cm dial marks
and 12 cm cross arms are deliberately thickened to keep them distinct
from the roof at close zoom.

| Reference or detail | Model | Zoom 3 | Zoom 6 |
| --- | ---: | ---: | ---: |
| Standing adult, height | 1.80 m | 5.39 px | 43.1 px |
| South tower wall, width | 6.47 m | 21.7 px | 173.7 px |
| West tower wall, width | 6.10 m | 17.9 px | 143.4 px |
| Blue and black dial, height | 2.18 m | 6.53 px | 52.2 px |
| Nave window, clear width | 1.94 m | 6.60 px | 52.8 px |
| South porch, width | 3.97 m | 13.5 px | 108.1 px |
| Double door opening, width | 2.00 m | 6.80 px | 54.4 px |
| Upper flight, width including nosings | 1.76 m | 6.66 px | 53.2 px |
| Stair rail above the paving | 0.86 m | 2.58 px | 20.6 px |

Use the [full scenery sequence](rendering.md#regenerating-the-atlas).
[The image checks](../scripts/map/test_parish_church.py) sample both dials,
the shutters and the two windows around the sundial on three raster levels.
They count the treads at zoom 5 and 6, including the western ends where
the upper flight passes through the steepest part of the bank. A sample
below the last step checks that the treads cast no detached shadow on
the road. They are below the church's shadow plane.
[The browser check](../tests/browser/cartography.spec.ts) samples the pivot
and dial in the delivered inspection tile.

## St. Anna

The [cemetery chapel](../scripts/map/anna_chapel.py) uses LGL LoD2 building
1803858636. The west gable and chevron door are behind the existing trees
in this camera. The ridge at 28.18 m above the local datum runs towards a
small east belfry. The top of the dome is at 33.09 m, consistent with the
local DGM1 and nDOM1. The finial at 35.67 m is an estimate. The eastern
wing is lower, with one short hip. The [second hall and courtyard](../scripts/map/anna_grounds.py)
follow LoD2 building 478380634, the [mapped site](https://www.openstreetmap.org/way/41708539)
and the pinned DOP20 image `565-5293.jpg`. The ground along the south
wall falls about 5.5 m from the chapel to the eastern corner. The wall
steps down in short sections, with openings towards the paths and the
hall. It has a narrow ground strip because projecting a roof shadow onto
the lower hall's plane would leave a detached dark line on the street.

The [municipal description](https://www.kisslegg.de/buerger/leben-wohnen/friedhof)
and [regional tourism directory](https://www.oberschwaben-tourismus.de/attraktionen/st.-anna-kapelle-kisslegg-f5564e7db5)
identify the site. The May 2012 [west front](https://commons.wikimedia.org/wiki/File:Fassade_St_Anna_Friedhofskapelle_Ki%C3%9Flegg_Mai_2012.JPG),
[chapel](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Mai_2012_Friedhofskapelle_St_Anna.JPG)
and [courtyard](https://commons.wikimedia.org/wiki/File:Kapelle_St_Anna_und_Friedhof_Ki%C3%9Flegg_Mai_2012.JPG)
views inform the scrolled gables, bell openings, dark cap and wall details.
The south window rhythm is inferred from the visible opposite side.
The colour, wall openings, flower patches, clipped hedges, hall doors
and window divisions are illustrations. The aerial image supplies broad
planting rows and paths. No individual graves or names are recorded.

Compare the [whole garden](https://isometric-kisslegg.dietenberger.me/?view=-84,1164,3),
[chapel](https://isometric-kisslegg.dietenberger.me/?view=-145,1218,6)
and [stepped wall](https://isometric-kisslegg.dietenberger.me/?view=34,1184,6).
The thicker 8–11 cm window bars and 12 cm stone ledges stay legible in
the close view. The camera foreshortens dimensions along each wall.

| Reference or detail | Model | Zoom 3 | Zoom 6 |
| --- | ---: | ---: | ---: |
| Standing adult, height | 1.80 m | 5.39 px | 43.1 px |
| Chapel south wall, width | 21.88 m | 78.9 px | 630.9 px |
| Gable width | 10.30 m | 27.1 px | 216.8 px |
| Arched opening, width | 1.92 m | 6.92 px | 55.4 px |
| Belfry louvre opening, width on south facet | 0.74 m | 2.67 px | 21.3 px |
| Hipped hall, south width | 6.43 m | 23.2 px | 185.8 px |
| Brick and plaster wall to coping | 1.65 m | 4.94 px | 39.5 px |
| Bed, width | 4.20 m | 15.0 px | 120.4 px |
| Clipped hedge, height | 0.88 m | 2.64 px | 21.1 px |
