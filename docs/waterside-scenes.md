# Stories on the water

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

## The press conference at the Neues Schloss

[The local report of 27 November 2026](https://diebildschirmzeitung.de/kisslegg/sorgen-wegen-biberaktivitaeten-am-bahndamm-nach-aulendorf-haben-sogar-bruessel-erreicht-257648/)
inspired the joke. The press conference and its announcement are fictional.
The stable link `#der-biber-sitzt-am-laengeren-hebel` now leads to the lawn
at local (43.3, 160.1) m, projected to (1940, 1129) near the palace path.
The banner and broadcast van identify the scene throughout the loop.

Rebuild with `.venv/bin/python scripts/map/encounters.py der-biber-sitzt-am-laengeren-hebel`.
All 96 poses passed the town depth check. Each twelve-second cycle repeats
60 times per world loop. The speaker finishes his announcement by knocking
on the right corner of the wooden lectern at 1 and 1.5 seconds. Only then
does the beaver peek out of the hedge, blink and run to the stem. The worker
already has a spare raised by 3.125 seconds, before the first bite.
The beaver gnaws from 3.75 seconds until the stem
snaps at 6 seconds. It turns with a splinter in its teeth and disappears
tail last by 8.5 seconds. The worker replaces the lectern while the
speaker steps aside. He pushes his glasses back up, smiles and returns
to the microphone. The [concept illustration](biberproblem.webp) is kept here for reference.
The map caption shows only the headline.

At 16 samples per native pixel the standing speaker measures 6.56 native
pixels against 6.19 for a garden adult and 5.39 for a projected 1.80 m
person. The slightly larger head keeps the round glasses and smile
readable. The lectern stands 4.25 pixels high, including the sloped desk.
The van is 14.25 pixels long (3.75 m). At 4 seconds the gnawing beaver
measures 3.13 pixels high and 6.31 from nose to tail. This deliberate
enlargement keeps the teeth and cut visible on phones. Raising its head
to peek brings it to 3.81 pixels. At 7.5 seconds the first bound of the
escape stretches its silhouette to 4.13 pixels high, including the tail.
The hedge spans 8.94 pixels (2.35 m) and its
foliage covers 4.81 pixels vertically including depth. The
[pose tests](../scripts/map/test_beaver_interview.py) check the reveal,
tooth contact, turn, escape, falling microphone and replacement.
