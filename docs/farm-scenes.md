# Farm miniatures

The three stories in `scripts/map/farm_scenes.py` are fictional. The anchors use
east and north metres relative to (566000, 5293000) in EPSG:25832. The site
checks use the [regional OSM extract and LGL surveys](../ATTRIBUTION.md).
The images below are identified for reproducibility. No aerial photographs
are shipped in the artwork.

## What the sources establish

- **Unterhorgen, (590, −2826).** [Reitstall Fimpel](https://www.reitstall-fimpel.de/)
  describes horse care and training at [Unterhorgen 8](https://www.reitstall-fimpel.de/kontakt/).
  The aerial image shows grass paddocks north of the [sand arena](https://www.openstreetmap.org/way/454012489)
  and west of two [circular](https://www.openstreetmap.org/way/1504248440)
  [horse walkers](https://www.openstreetmap.org/way/1504248441).
  The horse, groom and stolen hat are invented. The field's ownership is unverified.
- **Hafners, (−2428, −2219).** [Hofstelle Hafners](https://www.hafners-allgaeu.de/hofstelle-hafners/)
  lists chickens among its animals. The open strip south of the farm's tree row
  is west of the [playground](https://www.openstreetmap.org/way/1227842968)
  and clear of the pool. The hen, chick and boots are illustrative.
- **Niederholz, (2272, −1086).** [LEO-BW](https://www.leo-bw.de/en/web/guest/detail-gis/-/Detail/details/ORT/labw_ortslexikon/19694/Niederholz%2B%2BKi%C3%9Flegg%2BRV)
  identifies the settlement. OSM identifies a [meadow orchard](https://www.openstreetmap.org/way/859216830)
  and the aerial image shows a grassy opening south of the eastern tree row.
  The [municipal orchard guide](https://www.kisslegg.de/buerger/rathaus-service/buergerdienste/lebenslagen/5001825/streuobst)
  describes this habitat. The hives, beekeeper and bees forming a moustache on
  the veil are artistic choices. The sources do not document an apiary here.

## Orthophoto windows and clearances

[LGL DOP20](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities),
accessed 2026-12-11 via WMS 1.1.1, layer `IMAGES_DOP_20_RGB`, JPEG at 0.20 m per pixel.
Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). © OpenStreetMap contributors, ODbL 1.0.

| Site | EPSG:25832 bounds | Pixels | SHA-256 |
| --- | --- | --- | --- |
| Unterhorgen | 566496,5290052,566736,5290232 | 1200 × 900 | `fb20696508f0549791135484695710110f088e82e9db801621cdaf4c7a437626` |
| Hafners | 563488,5290727,563688,5290889 | 1000 × 810 | `e86a2bf2f2a6185e71a5eb252474895b969b41e0db13c9f34694d28b74d5dd64` |
| Niederholz | 568167,5291818,568347,5291958 | 900 × 700 | `371e366f5aa81a65ebc107d540cb1e3e9082e58e438ceb013244bbb286a6ad3d` |

Every anchor has at least 5 m of mapped meadow around it and lies over 32 m
from the nearest mapped highway, railway or waterway. All 48 poses per scene
cleared the regional foreground survey. The nearest atlas resident anchor was
over 106 native pixels away and the nearest regional traffic sample over 212.
