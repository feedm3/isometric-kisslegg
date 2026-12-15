# Four improbable encounters east of Kißlegg

The [miniatures](../scripts/map/cosmic_scenes.py) are original fictional
illustrations. The survey establishes the setting. The animation supplies
the visitors, props and action. The hamlet names indicate the nearest
mapped settlement.

- **Einmal Allgäuer, bitte!** A flying saucer touches down next to a picnic.
  Its beam lifts a wedge of cheese onto the bubble above the pilot. The
  wedge drops back onto the cloth before the saucer departs. A crop
  circle and four cows [dress the landing site](scene-dressing.md#ufo-landung).
- **Boxenstopp im Schneckentempo.** Three strokes of the pump inflate a
  snail's spiral shell. Escaping air sends it towards the chequered flag
  until the hose pulls it back.
- **Ein Tropfen zu viel.** A gardener waters a bud. The sunflower shoots up,
  bows and waters the gardener in return.
- **Wolle fliegt durch den Reifen.** A jumping sheep leaves its fleece
  hanging in the hoop. The bell stays around its neck. On the way back,
  the sheep leaps into its coat.

## Placement

The positions are local east and north metres relative to (566000, 5293000)
in EPSG:25832. The clearance column measures distance to the nearest mapped
road, path, railway or watercourse centreline. Each 10 m radius around the
anchor lies inside an OpenStreetMap meadow. In each surrounding 17 × 17
sample window of LGL DOP20 colour infrared imagery at 1 m spacing, all 289
samples met the vegetation thresholds in [hardstanding.py](../scripts/map/hardstanding.py).
The local JPEGs matched the [source checksums](../data/orthophoto-cir-sources.json).
See [source credits and reuse terms](../ATTRIBUTION.md) for the survey
and the derived OpenStreetMap data.

| Link | Hamlet | Anchor | DOP20 CIR cell | Clearance | Preview time |
| --- | --- | --- | --- | ---: | ---: |
| `#ufo-landung` | Hagwies | 1740, 1634 | 567-5294 | 43.3 m | 3375 ms |
| `#schneckenrennen` | Wuhrmühle | 2267, −2315 | 568-5290 | 25.5 m | 2500 ms |
| `#sonnenblumenwunder` | Liebenried | 1547, −2365 | 567-5290 | 21.6 m | 4375 ms |
| `#zirkusschaf` | Wolfgelts | 1106, −3696 | 567-5289 | 29.5 m | 1875 ms |

The [tests](../scripts/map/test_cosmic_scenes.py) measure the gestures
from the actual painted colours and check the grass and route clearances
using the committed map extract. The [encounter baker](../scripts/map/encounters.py)
checks all 48 poses of each scene against the regional foreground. Follow
the [outdoor encounter workflow](rendering.md#outdoor-encounters) for the
sprite sheets and guide previews.
