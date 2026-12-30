# Town landmarks and club grounds

These six illustrations cover municipal services, a community project, sport
and music in Kißlegg and Zaisenhofen. The two castles, the parish church and
the fire station already have individual models. The new stories are fictional.
Each plays 48 poses over six seconds, exactly 120 times per 720-second UTC loop.

| Building | Overview | Close view | Story | Guide pose |
| --- | --- | --- | --- | ---: |
| Rathaus | `?view=1680,1140,3` | `?view=1680,1140,5.25` | `#amtsschimmel` | 4 s |
| Bürgerhaus Löwen | `?view=2050,1255,3` | `?view=2050,1255,5.25` | `#loewenmaehne` | 2.625 s |
| Turn- und Festhalle | `?view=3100,966,3` | `?view=3100,966,4.75` | `#trockenspringen` | 1.25 s |
| Musikverein | `?view=7740,3260,3` | `?view=7740,3260,5.75` | `#tubablasen` | 3.25 s |
| Sportheim SG Kißlegg | `?view=-1435,424,3` | `?view=-1435,424,4.75` | `#la-ola` | 1.5 s |
| Tennisclub | `?view=-855,710,3` | `?view=-855,730,5.5` | `#ballregen` | 3.625 s |

All measurements below use [the atlas camera](rendering.md#checking-model-scale).
An upright 1.80 m reference projects to 5.39 native pixels. The shared adult
miniature reaches about 6.1 pixels including hair. Base and close sheets have
2 and 12 samples per native pixel. WebP comparisons exclude the cast shadows.

## Town centre

The [Rathaus](../scripts/map/town_hall.py) at Schlossstraße 5 measures
11.22 × 17.04 m. The south wall spans 39.6 native pixels. The eaves
stand 10.1 m high (30.2 pixels), the ridge 15.81–15.99 m, and the bell roof
and finial reach about 18.6 m above the base. The [painted façade](https://www.staatsanzeiger.de/serie-rathaeuser/die-fassade-des-rathauses-zeigt-die-geschichte-von-kisslegg/)
faces east, away from the atlas camera. The [garden side](https://commons.wikimedia.org/wiki/File:J%C3%B6rg_Bach_Vielfalt_der_Kr%C3%A4fte_Ki%C3%9Flegg_01.jpg)
shows two arches, an extra upper window, a half-round dormer and a hedge.
[Street photographs](https://www.goingelectric.de/stromtankstellen/Deutschland/Kisslegg/Rathaus-Fuerst-Eberhard-Strasse-3/11412/)
also show the railing and low wall. The [east portal](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Rathaus_01.jpg)
faces Schlossstraße. Neither the garden photograph nor DOP20 establishes
another portal on the west wall. It has a continuous window rhythm, with
no entrance, stair or notice board added. The west windows, roof fittings,
7 m striped poles and 1.72 m piers are estimates. Check `?view=1678,1141,6.65`.

The [Amtsschimmel](../scripts/map/town_hall_scene.py) stamps a form with a
hoof at 1.5 s. At 4 s the clerk displays the horseshoe, then files the form.
The closest foot is about 2.8 m from the estimated centre of Jörg Bach's
sculpture in the garden. The sculpture itself is omitted. At base and close
density the grey horse spans 10 / 10.75 pixels from tail to muzzle (about
2.8 m), and the clerk stands 6 / 6.25 pixels high. The stool spans 3.5 / 3.25
pixels and stands 0.45 m high. The green file spans 2.8 pixels. The page
(2.5 × 3 / 2.58 × 3.08 pixels) and the red mark (about 1.9 pixels wide)
are oversized for legibility.

The [former Gasthaus Löwen](../scripts/map/community_house.py) at Herrenstraße
15 shows the planned permanent exterior. The [municipal December update](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/gemeindeentwicklung/aktueller-stand-buergerhaus-im-ehem-gasthaus-loewen)
reported larch shingles on three sides and scaffolding still up. The illustration
omits the temporary works and makes no claim about opening. The 16.58 m
frontage spans 57.4 pixels. The [section on page 13](https://www.zukunftaltbau.de/fileadmin/user_upload/Veranstaltungen/Netzwerktreffen_klimaneutraler_kommunaler_Geb%C3%A4udebestand/2025/3_Lenz_Leitfaden_Nachhaltiges_Bauen_2025.pdf#page=13)
places the mansard break near 9.3 m between the 6.49 m eaves and 14.22 m
surveyed ridge. The five shuttered bays, split steps and projecting dormer
follow the [south elevation](https://www.tag-der-staedtebaufoerderung.de/fileadmin/veranst_fotos_2026/2423/598/mid/B%C3%BCrgerhaus%20L%C3%B6wen.jpg).
The west service windows, alley finish, chimney depths and small fittings
are inferred. Rounded shingle ends and joints are enlarged for contrast.
The stair rail clears both pedestrian routes by at least 0.87 m.

The [lion](../scripts/map/lion_scene.py) rests its paws on the 1.58 m sill,
7.32 m above the floor datum. A feather tickles its nose. At 2.625 s the
mane has risen about 5.5 pixels (1.84 m). It lands askew and a paw nudges
it back. The 1.40 m opening spans 4.53 pixels horizontally. The mascot spans
3.5 / 3.75 pixels from paw to paw at base / close density. Its oversized
ruff spans 4.5 / 4.83 pixels in flight. Its support plane is just in front of
the dormer so the shadow of the window scene stays off the street.

## Music and the school grounds

[The rehearsal hall](../scripts/map/band_hall.py) at Robert-Bosch-Straße 22
in Zaisenhofen matches [OSM way 351949965](https://www.openstreetmap.org/way/351949965)
and LoD2 `DEBW_001000dhiXR`. The [club's renovation gallery](https://www.mv-kisslegg.de/vereinsheim/)
shows the plaster, boarded gable, flue, gutters and dark roof. DOP20 carries
that roof across the inset in the 11.77 × 10.99 m plan. The ridge is 8.79 m
above the LoD2 base. The [club photograph](https://www.mv-kisslegg.de/%C3%BCber-uns/unser-vereinsheim/)
shows a single door, steps and a high window under the eave. The paved
approach is on the uphill east side. The west lawn lies about 1.6 m lower.
The step layout follows this grade, with the lowest tread about 19 cm
above the apron. The 2.16 m leaf spans 6.47 native pixels or 52 CSS pixels
at zoom 6. The roof hides most of it. The south gable has neither a garden
entrance nor a music sign. Glazing, step dimensions and geraniums are
estimates. Compare `?view=7741,3260,3` and `?view=7741,3260,6.85`.
The existing `#notenflug` stays southeast.
The players with the instrument case move 2.5 m east along the paved approach
to clear the projecting roof.

A [tuba soloist](../scripts/map/brass_scene.py) blows bubbles over the west
lawn. One encloses a leaping hound's nose, then bursts. The musician reaches
6.0 / 6.1 pixels from feet to hair against the 6.47-pixel east door.
The close artwork gives the tuba 4.67 pixels in height and a 2.08-pixel bell
(1.56 m and 0.55 m), the dog 2.75 pixels to the ears and 4.5 pixels nose to
tail (0.92 m and 1.18 m). The 3-pixel bubble is large enough to frame the muzzle.

[The Turn- und Festhalle](../scripts/map/festival_hall.py) at
[Franz-Speth-Straße 2](https://www.openstreetmap.org/way/642023348)
matches LoD2 `DEBW_001000dhiti`. [Municipal photographs](https://www.sport-jugend-kultur.de/projekte/steckbrief/kisslegg/mehrzweckhalle),
DOP20 and nDOM1 resolve the survey's single gable into a 35.59 × 19.44 m
flat-roofed gym about 7.7 m above the ground, two lower roof levels around
4.0 and 3.3 m and the 5.1 m timber foyer. The school-facing glass front is
hidden from the atlas camera. The three west panes, sunshades, skylights
and canopy joint to the school are visible. The 4.95 × 15.37 m shelter
(`DEBW_001000qr92a`) has an open frame. Window divisions, finishes away
from the entrance, playbill and bunting are illustrative.

Three mock ski jumpers performed at the [2026 Musikball](https://www.mv-kisslegg.de/musikball/).
The [outdoor jump](../scripts/map/festival_scene.py), springy mat, confetti and
judge turning an upside-down ten are invented. The hard court is west of
the entrance, clear of the southern car park and the primary school yard.
Footings and projected shadows stay at least 7 m from mapped way edges here
and 22.6 m away by the clubhouse. The skier measures 5.9 / 6.1 pixels
from the board to the helmet, the judge 6.8 pixels including the fool's cap.
Both skis together span 6.58 pixels (1.73 m), the board 6.3 pixels (1.66 m)
and the pad 8.7 pixels (2.29 m). Seven frame intervals give a 0.875 s flight
with a 2.8-pixel rise (0.94 m). The scorecard is deliberately 3.75 × 2.83
pixels, about a metre wide at this scale, to keep the flipped digits legible.

## The two sports clubs

The [Sportheim](../scripts/map/sports_club.py) sits on the strip between
Rötenbacher Straße and the football pitch. [SG Kißlegg](https://sg-kisslegg-de.jimdofree.com/der-verein/sportheim-sgk/)
dates the original clubhouse to 1977, the event hall and changing rooms to
2001 and the façade and roof overhaul to 2014. [Stadium photographs](https://www.europlan-online.de/krumbach-stadion/stadion-13123.html)
inform the lime walls, white frames and ribbed metal. The club lists a large
glass front facing the pitch. The atlas sees its western return and the
viewing deck. Three staggered roof ridges follow LoD2 at 6.18, 7.79 and
6.03 m above the base. The 15.04 m west wing frontage spans 51.8 pixels,
the 10.16 m central frontage 35 pixels. DOP20 shows two dark solar fields.
The [club's site plan, page 9](https://s85d7e8200dccb09d.jimcontent.com/download/version/1650398289/module/14460840923/name/2020_09%20HYGIENEKONZEPT%20SGK%20September%202020.pdf#page=9)
marks the home and visiting team entrances on the pitch side. Neither
projects into the street-side return. Check `?view=-1443,406,5.75`.
Pane divisions, module counts, seats and the [green and white](https://www.fupa.net/club/sg-kisslegg)
scarf on the rail are illustrative.

The [three supporters](../scripts/map/club_games.py) stand between the
building and the path behind the goal. The outside fans are 6.5 pixels tall
including their hats at both densities. The crossbar on the same pitch is
7.3 pixels above the goal line. The scarf spans 4 / 4.58 pixels at the top
of the wave. A sausage travels to the opposite roll and back. The two rolls
are about 2 pixels wide. The airborne sausage measures 3 / 3.08 pixels,
deliberately long so the mustard and the somersault survive the small crop.

The [tennis clubhouse](../scripts/map/tennis_club.py) is at Am Tennispark 23.
[TC Kißlegg](https://tc-kisslegg.jimdofree.com/unser-verein/) describes a
terrace overlooking four clay and two quartz-sand courts. Its
[history](https://tc-kisslegg.jimdofree.com/unser-verein/geschichte/)
records conversion of the two hard courts and work on the clubhouse roof.
DOP20 shows the lighter pair to the east and the sixth court to the west
of the clubhouse. The shed roof extends over a raised terrace. The ridge
along the west edge had also produced a tree candidate in the nDOM1
survey. The [tree register](../data/tree-anchors.json) excludes that peak.
The [municipal directory](https://www.kisslegg.de/buerger/leben-wohnen/vereine/57/tennisclub-kisslegg-e-v)
confirms the address. The club history also mentions a boules court in
2014. Neither the aerial image nor the OSM extract clearly identifies
its current position, so it is omitted.

The 11.82 m south wall projects to 43 pixels. The [archived DOP20 cell
565-5293](../data/orthophoto-sources.json) shows a narrow walk from the
parking row to a second roof over the western part of this wall. At 7 m
south of the model origin, nDOM1 measures about 4.2 m above the ground
across this roof and only 0.1 m to its east. The roof and walk remain
visible. Neither the surveys, the pinned OSM extract nor the club's
description establishes the exact doorway or stairs. The club's photo host
returned HTTP 403. Wall colours, windows, flower boxes, railing and fence
details are estimates. Check `?view=-856,743,6.5`.

The [court markings](../scripts/map/site_surfaces.py) follow the
[ITF dimensions](https://www.itftennis.com/media/7221/2024-rules-of-tennis-english.pdf#page=5).
Each doubles court measures 23.77 × 10.97 m (61.3 × 39.9 pixels along
its projected axes). The two halves of each net dip from 1.07 m at the
posts to 0.914 m at the centre strap. The tapes and chalk are widened for
visibility. The player on the southern clay court stands 6 / 6.08 pixels
high, facing a 3.5 × 4 / 3.83 × 4.25 pixel ball machine. The racket head
spans 2.17 pixels in the close view. The open umbrella spans about 7 /
7.58 pixels, just under 2 m. The 0.83-pixel yellow balls are enlarged to
keep the return and subsequent seven bounces legible.

## Survey and regeneration

DOP20 colour JPEGs sampled via [the LGL WMS](../scripts/map/orthophotos.py)
on 2026-12-27 at five samples per metre. Bounds use EPSG:25832. The scene
sources store east/north metres relative to (566000, 5293000).
[Attribution and reuse](../ATTRIBUTION.md#town-and-club-buildings).

| Site and LoD2 seed | Image bounds | Pixels | SHA-256 |
| --- | --- | --- | --- |
| Rathaus · 1215403492 | 565941,5293145,566030,5293219 | 445 × 370 | `463d9979f509122eb2dc3357f6b3bfa2493444a6aacfcb0ba726abbf9da3fe28` |
| Bürgerhaus · 4039913707 | 566005,5293057,566090,5293135 | 425 × 390 | `d2d565e8e34c393a95d1133fd7c2027f9bff7300badd5a3b9a99c4b518a74d1b` |
| Turn- und Festhalle · 2404746273, 3702875433 | 566285,5293039,566432,5293180 | 735 × 705 | `6d93c2290a7cf5fe308e96a1451867d98dfb7385e5eba9022e5fd885c6d8784f` |
| Musikverein · 124716715 | 566995,5291645,567070,5291705 | 375 × 300 | `ba81c8b8fd9e54108a4991d5683ee0954cbd5518b56a1881a150b8e9aaa9c03a` |
| Sportheim · 2291187438 | 565315,5293765,565413,5293852 | 490 × 435 | `bf65922bd95bf043962136512c6be679eb4e884100d332795f83934abce4515a` |
| Sportheim detail | 565331,5293786,565394,5293831 | 315 × 225 | `197e2c13cfd230055f1a65280c641194909e2884fc5eae09f4edf4af34d51b9a` |
| Tennisclub · 545285771 | 565390,5293570,565515,5293690 | 625 × 600 | `c719ecc1f8be4aa090acf96332c2a8c45c5aa6f1d7f54dae5aed1f184ea751f8` |

Run the [town and regional bakes](rendering.md#regenerating-the-atlas).
Keep the schoolyard overlay and town traffic masks in the full town bake.
The changed mansard roof hides parts of passing cars on Schlossstraße,
including the Netto shopping trip in both directions. That car has its
own sprite sheet. Rebuild it with `venue_life.py` after publishing the
regional geometry packs. Then refresh the resident near the music club,
reactions, scenes and guide. Recheck the older schoolyard and rehearsal
thumbnails against the new courtyard and paths.

```sh
.venv/bin/python scripts/map/venue_life.py
.venv/bin/python scripts/map/atlas_residents.py
.venv/bin/python scripts/map/world_events.py
.venv/bin/python scripts/map/atlas_resident_art.py
.venv/bin/python scripts/map/footprint.py
.venv/bin/python scripts/map/encounters.py amtsschimmel loewenmaehne trockenspringen tubablasen la-ola ballregen
pnpm build
pnpm review:run node scripts/scene-previews.mjs amtsschimmel loewenmaehne trockenspringen tubablasen la-ola ballregen notenflug grundschule
pnpm build
```
