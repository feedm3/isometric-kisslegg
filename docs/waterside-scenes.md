# Three stories on the water

The [miniatures](../scripts/map/waterside_scenes.py) depict imaginary late-summer encounters. The survey supports the setting. The characters, colours, props and action are original illustrations. Small animals, flowers and splashes are enlarged for legibility.

## Evidence

- **Knapp am Haken vorbei.** One fishing boat sits in open water on the Zellersee. The [reserve ordinance, §§ 4–5, p. 222](https://www.landtag-bw.de/resource/blob/75016/cc2f145d942f81c30e5de9bb20f4a991/GBl199409.pdf#page=14) specifically provides for fishing boats with restrictions on numbers, seasons and protected zones. The [local club](https://fischerfreunde-zellersee.de/) lists [boat booking](https://fischerfreunde-zellersee.de/fischerfreunde-zellersee-kisslegg/beispiel-seite/boot-buchung/). The passenger points at a free-swimming fish jumping past the float. Its species is unspecified.
- **Ein Sprung Vorsprung.** A [municipal environmental assessment, p. 5](https://www.kisslegg.de/fileadmin/Dateien/Website/Dateien/Gemeindeinfo-Wirtschaft/Gemeindeentwicklung/6_%C3%84nderung_des_Fl%C3%A4chennutzungsplanes_im_Bereich_des_vorhabenbezogenen_Bebauungsplanes_Parkplatz_Heimat_B%C3%A4renweiler_-_Zusammenfassende_Erkl%C3%A4rung__PDF_.pdf#page=5) records the pool frog at the Lautersee. The aerial view shows a belt of floating plants. The scene sits about 11 m out from the illustrated reed margin after checking ATKIS against DOP20 RGBI. The frog escapes across the leaves. [NABU](https://www.nabu.de/natur-und-artenwissen/voegel/vogelportraets/graureiher) documents grey herons hunting amphibians. The bird, its perch and the particular flowers remain unverified at this spot.
- **Zwei Biber, ein Ast.** The wooded pond west of Burg lies beside the L 330. [LUBW's wetland inventory, p. 142](https://www.lubw.baden-wuerttemberg.de/documents/10184/868896/8224-311_06_erhebungsboegen_lebensstaetten.pdf/c43fc26b-96a8-4384-a473-4dddda0a4eb3?download=true&t=1605616206000#page=142) records beaver territories in the wider area. [SWR](https://www.tagesschau.de/inland/regional/badenwuerttemberg/swr-biber-bauen-am-bahndamm-in-kisslegg-buergermeister-beantragt-abschuss-100.html) reports activity by a roadside pond in Kißlegg. The precise pond and the presence of a kit could not be confirmed. The story places two swimmers sharing a twig in the open western pocket. The eastern pocket was obscured by tree crowns in the atlas.

## Reproducing the placement check

Request north-up JPEGs from the [LGL DOP20 service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) with the RGB parameters in [orthophotos.py](../scripts/map/orthophotos.py), EPSG:25832 and five pixels per metre. Only the observations and checksums are retained.

| Site | Local metres | Image bounds | JPEG SHA-256 |
| --- | --- | --- | --- |
| Zellersee | −300, −239 | 565644,5292712,565780,5292834 | `c960e8d3c2e117ef312bc5ddb6c63855b9134797733fae3e9571afbd2cfb127b` |
| Lautersee · OSM way 26177120 | −1040, −1506 | 564865,5291350,565031,5291541 | `9896383e5ff863890fe4e43bf7bb8ccd9ef25f6f141cd07f50d22283f653a028` |
| Burg · OSM way 453325369 | −1643, 1153 | 564309,5294112,564443,5294200 | `7b9880b357ee154b8293e78b4df26821fa968d21eeba792e5e83ad1b4f0be837` |

The [regional OSM polygons](../data/osm/region.json.gz) give 42.4, 29.6 and 14.6 metres to the nearest mapped bank respectively. All 144 frames cleared the terrain and foreground test. The nearest published resident anchors were 602, 280 and 59 native pixels away. Checks against the existing encounter and garden anchors, venue and pedestrian poses, ducks, vehicle routes, railway and glider tracks found no overlap. [Regression tests](../scripts/map/test_waterside_scenes.py) check water clearance, separation from residents and the three contact sequences.
