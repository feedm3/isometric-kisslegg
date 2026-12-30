# Workshops, factories and shops

The [building register](../scripts/map/industry_details.py) connects eleven
businesses to eighteen LoD2 buildings. The [northern pair](../scripts/map/works_north.py)
adds a precast plant and a solar roof across the railway. The
[eastern models](../scripts/map/works_east.py) add two businesses and a
covered tank at Berghof. The survey sets wall bearings, roof contours and
levels. DOP20 supplies roof patterns, yard layouts and material changes.
Comparing nDOM1 with DGM1 gives the height of the
tall tanks, the roof equipment and the extension on Steinbeisstraße.

## Signs and access

The fourteen businesses below have no added lettering, logos, murals or
symbol boards. An address or a business name in OpenStreetMap does not
locate a wall sign. The access check used the full pinned OSM extract,
including service nodes on building outlines, driveways, gates and paths.
Only the dairy had tagged entrances. Elsewhere we matched operator views
to the survey using the street layout, roof steps, skylights and PV banks.
The map contains no operator photographs.

The model keeps a door only where the evidence identifies its wall and
approximate position. The southwest camera can hide a real entrance. The
opposite elevation keeps its windows or cladding. Ordinary window spacing,
colours, opening widths, equipment and stock are approximate. These models
do not establish current visitor access or delivery instructions.

## Evidence by site

Coordinates below refer to the [pinned survey](../data/region-survey.json)
in EPSG:25832. The 2 km cells are 563–5292, 565–5292, 565–5290 and
567–5290. The imagery is the archived 0.5 m RGB sampling of LGL DOP20,
checked against the [orthophoto checksums](../data/orthophoto-sources.json).
The one-kilometre cells used here are 563–5293, 565–5292, 566–5290 to
566–5293, 567–5290 and 567–5291. The 44 OpenStreetMap references below
were checked against the [Geofabrik Tübingen extract](https://download.geofabrik.de/europe/germany/baden-wuerttemberg/tuebingen-regbez.html)
of 30 November 2026 ([checksum](../data/osm/source.sha256)). The links
open live OSM records, which may have changed since that snapshot.

### Zaisenhofen

* **Kisslegg Käsefreunde** lists [Wangener Straße 42](https://kaesefreunde-allgaeu.de/kontakt/)
  and records [several tank storage expansions](https://kaesefreunde-allgaeu.de/meilensteine/).
  [Way 351949969](https://www.openstreetmap.org/way/351949969) contains
  six delivery nodes. [13718286471](https://www.openstreetmap.org/node/13718286471)
  places gate 1 under the eastern cover. [13718286472](https://www.openstreetmap.org/node/13718286472)
  and [13718286473](https://www.openstreetmap.org/node/13718286473)
  place gates 2 and 3 about 7.1 m apart on the south wall along
  [service way 1497902137](https://www.openstreetmap.org/way/1497902137).
  The [operator's north view](https://kaesefreunde-allgaeu.de/) and nodes
  [13718286468](https://www.openstreetmap.org/node/13718286468),
  [13718286469](https://www.openstreetmap.org/node/13718286469) and
  [13718286470](https://www.openstreetmap.org/node/13718286470)
  locate the three dock shelters behind the hall. The gate numbers
  are identifiers only. Four roughly 4 m vessels
  between the smaller LoD2 tanks reach about 34 m above the atlas datum.
  The pale rectangular banks on the higher east roof reach about 27 m.
  The walkway, pipe connections and fan crosses are illustrative.
* **Stengele** documents the [production hall, offices and expansion on
  Siemensstraße 11/2](https://stengele.com/unternehmen/). OSM way [1436142971][w1436142971]
  locates this plant. The [2018 office](https://stengele.com/wp-content/uploads/2023/04/2018-768x493.jpg)
  and [2022 aerial](https://stengele.com/wp-content/uploads/2023/04/2022-780x501.jpg)
  show the central entrance in the pale concrete office and the long
  covered loading area.
  nDOM1 resolves the entrance slab about 3.6 m above ground. Gate nodes
  [13200411892][n13200411892] and [13200411893][n13200411893] belong to service way [881644828][w881644828] outside
  the halls. Nine pale interruptions in the dark east roof determine
  the light wells. The stacks under the loading frontage suggest the
  sheet material handled here. Their surveyed apron stays clear of the drive.
* **mbk Maschinenbau** gives [Friedrich-List-Straße 19, 28 and 30](https://www.mbk-kisslegg.de/unternehmen/mbk/)
  for its welding machinery business. OSM places [number 19][w438177249]
  on the office at the east side of the [96 m hall][w438141787]. They
  share 50.6 m of outline. Across the road, [number 28][w438177269]
  includes the three-storey office and shares a 31.4 m edge with the
  [long eastern hall][w438141810]. Neither hall has an address of its
  own in the extract. [Number 30][w438177255] stands farther north.
  The [operator's close view](https://www.mbk-kisslegg.de/wp-content/uploads/2023/05/mbk-header-1-10-2018.jpg)
  shows glass, concrete and neutral metal trim. Neither this view nor
  the two yards in DOP20 establish the former signs or openings. Both
  signs, the office door and five sectional doors have been removed.
  The roof strips follow the dark banks and isolated pale openings in DOP20.
* **NL Zerspanungszentrum** gives [Steinbeisstraße 15](https://www.nl-zerspanung.de/).
  OSM way [356321970][w356321970] locates the shop. The west hall visible in DOP20 and
  nDOM1 tapers from 16.1 to 7.3 m. Its roof sits about 0.65 m above the
  original building. The new polygon follows that taper along Siemensstraße
  (way [33684255][w33684255]). The end walls no longer show speculative roller doors.
* **Cafésito** distinguishes the [roastery at Friedrich-List-Straße 16](https://cafesito.de/kontakt/)
  from the café in Ravensburg. OSM node [4183487693][n4183487693] and way [356321029][w356321029] agree.
  The south bay is 4 m deep. Red sheets extend up the lower west slope and
  across both slopes at the south end. Four of the eight mapped lights
  need matching collars on top of the sheets. The [roastery page](https://cafesito.de/ueber-uns/kaffeeroesterei-im-allgaeu/)
  does not locate a door. The neighbouring roof and yard stock occupy
  part of the ground outside the visible gable.
* **Autohaus Stützenberger** lists [Gebrüder-Kolb-Straße 1](https://www.vw-autohaus-stuetzenberger.de/kontakt).
  Node [11922787719][n11922787719] and way [1227900004][w1227900004] match the long hall west of the
  roundabout. The [operator's aerial](https://www.vw-autohaus-stuetzenberger.de/uploads/ud8O976W/Drohnen-Bild__msi___jpg.jpg)
  looks southwest from the roundabout.
  The wash bays and the two large PV banks locate the showroom at the
  north end. The workshop doors and name face the east drive along way
  [1285259274][w1285259274]. They remain hidden. The west and south walls have raised
  windows instead of showroom graphics and gates. Survey canopy
  (seed 1034069314) supports the northeastern array. The parked vehicles
  outside and eight banks of panels already belong to
  [the vehicle yard](../scripts/map/vehicle_yard.py). A pale strip between
  the two southern banks in DOP20 matches the barrel light in the aerial.
  Its 8.1 m length spans 22 and 177 CSS pixels at zooms 3 and 6. The
  curvature and 0.78 m rise above the roof are estimates.
* **Shell** lists [Friedrich-List-Straße 2](https://find.shell.com/de/fuel/10024975-kisslegg-friedrich-list-str/de_DE).
  Way [105809351][w105809351] identifies the station. The 16 × 20 m canopy spans two
  mapped service lanes, ways [365550083][w365550083] and [365550084][w365550084]. The dispenser islands
  and columns leave both kerbs clear. Their number and layout are estimates.
  The pump lanes are north of the shop and do not locate its door.
* **APEG Automarkt im Allgäu** gives [Friedrich-List-Straße 1](https://automarkt-im-allgaeu.de/apeg-kontaktdaten.php),
  matching way [105809355][w105809355]. The south yard sits 1.25 m above the base
  of the surveyed hall. Both existing solar slopes stay in place. DOP20
  shows three rows of cars south of the hall. The 30 illustrated cars
  reuse the traffic body and the 2.55 m spacing of the nearby vehicle yard.
  Their colours and individual positions are estimates. The nearest body
  clears the kerb of way [75297953][w75297953] by 1.68 m. The [aerial view](https://automarkt-im-allgaeu.de/)
  shows a continuous paved apron at the south end. We could not locate a
  doorway on that gable.
* **Gomm Fahrzeugbau** identifies [Raiffeisenstraße 10](https://www.gomm-fahrzeugbau.de/kontakt/)
  and describes [its production hall and truck bodies](https://www.gomm-fahrzeugbau.de/firmengeschichte/).
  Way [438141813][w438141813] agrees with the LoD2 address. The [open-day aerial](https://www.gomm-fahrzeugbau.de/tag-der-offenen-tuer/)
  looks southeast into the yard beside service way [1436142966][w1436142966]. The
  [two sectional doors and small nameplate](https://www.gomm-fahrzeugbau.de/wp-content/uploads/2026/11/PS-GOMM-TDOT-2026-1-768x576.jpg)
  face west on the short north wing. We omitted the small lettering.
  The light grey folded sheets on this wall also inform the treatment
  of the main hall. The exact panel spacing is illustrative.
  The height survey resolves
  a raised centre bay, a higher northwest corner and a canopy about 5 m
  above the southern apron. The [workshop model](../scripts/map/works_east_coach.py)
  leaves the two observed skylights beside the ridge. Two light rectangles
  at the far end of the apron stand about 3 m high. We interpret them as
  box bodies awaiting fitting. Their supports and door hardware are illustrative.

### Berghof

The three LoD2 tanks northwest of the track leave out the white domed
vessel in DOP20. OSM [way 859349949](https://www.openstreetmap.org/way/859349949)
records a storage tank about 30.6 m across. Its centre lies about 0.6 m
from the measured crown at (567365.5, 5291269.5). The atlas uses a 28.4 m
shell and a 1.05 m concrete border. The cap reaches 14.53 m above the
centre of the site. The profile follows the surface survey and the
base follows the falling ground. The concrete border clears gravel
track [1436142968][w1436142968] by 0.88 m and the nearest older tank, way [859349951][w859349951],
by about 2 m. The atlas leaves the operator and contents unspecified.

### Centre and east

* **Zweirad Wenzler** lists [Herrenstraße 24](https://www.2rad-wenzler.de/kontakt/),
  matching node [1324710317][n1324710317]. The camera looks across a low garage to the
  rear gable. Herrenstraße (way [9702165][w9702165]) runs beyond the opposite wall.
  The rear has plain plaster and windows. The surveyed roof and its
  chimney stay in place.
* **Elektro Schneider** gives [Franz-Erler-Straße 2](https://elektroschneider.gmbh/),
  matching node [8202635730][n8202635730]. The [northwest view](https://elektroschneider.gmbh/ueber-uns)
  shows [dark metal cladding, a red dormer and two doorways](https://elektroschneider.gmbh/assets/img/gebaeude.webp) along
  the west drive beside the corner glazing. The DOP20 rectangle and
  nDOM1 locate the flat dormer roof about 10.6 m above the drive. The
  low southern extension is behind the shop.
* **Speidel** lists [its outlet on Erlenweg 8](https://www.speidelshop.com/outlet-stores).
  Way [202515147][w202515147] matches the shop. Two rows of five roof lights stand out
  in DOP20. The existing roof data already provide the fourth rear light.
  The parking area by Erlenweg (way [29342612][w29342612]) lies beyond the building.
  The visible wall has no added display or sign.

### North of the station

* **Rinninger** describes [Werk 3 on Stolzenseeweg](https://www.rinninger.de/unternehmen/).
  Node [889347181][n889347181] and way [453027251][w453027251] locate the L-shaped hall at number 59,
  east of the animated concrete works. DOP20 and nDOM1 show two groups of
  silos, a raised span and stacks of concrete products. The arrangement
  within each stack is illustrative. The [DN 2000 rings](https://www.rinninger.de/produkte/tiefbau-umwelttechnik-produkte/schachtaufbauten/aufbauten-fuer-schaechte/)
  have a 2 m opening and a 150 mm wall. The nearest stock clears the
  pavement by 1.84 m and the railway centreline by over 31 m. The yard
  and Stolzenseeweg (way [42887687][w42887687]) do not locate individual hall doors.
  The [signed office](https://www.rinninger.de/kontakt/) is a separate building.
* Across the tracks, the long roof drops 78 mm over 87.47 m. The drawing
  fits 26 more solar fields around the two light strips and seven existing
  banks. The OSM extract and operator sites did not confirm the tenant.

### Western edge

**Mineralbrunnen Krumbach** gives [Krumbach 1](https://krumbach-mineralwasser.de/unternehmen/).
The [operator's 2022 report, p. 5](https://krumbach-mineralwasser.de/wp-content/uploads/2024/01/MinKG_GB_2022_Website.pdf#page=7)
records investment in bottling and solar equipment at Kißlegg. Way [219554631][w219554631]
matches the factory. The panels run east–west across the diagonal hall at
about 2.3 m pitch. The six circular tops extend behind the short LoD2
connections. The loading area is roughly 7 m lower than this rear strip.
The packed rows in DOP20 taper towards the hedge south of service way
[219554620][w219554620]. The road runs parallel to the hall. The survey supports the
short projecting cover but does not locate dock doors. The crate colours
and divisions are approximate. The loading area and roof tower sit in
the western clearing. The site's outer edges
fade into the existing map mist.

## Scale and camera checks

Everything uses local metres. At zoom 3 one native pixel occupies one CSS
pixel. At zoom 6 it occupies eight. A vertical 1.80 m reference spans
5.39 and 43.1 CSS pixels at those zooms. The wall lengths below are
projected along their actual bearings, including the vertical component on
screen. Compare each camera at zoom 3 and at the indicated close zoom.

| Site | Close view | Survey reference in metres and native pixels | Detail in metres and CSS pixels at zooms 3 / 6 |
| --- | --- | --- | --- |
| Käsefreunde | `?view=6654,2606,5.75` | 35.72 m frontage, 117 px | Gate height 4.50 m, 13.5 / 108 px |
| Stengele offices | `?view=7032,3615,5.75` | 34.48 m wall, 130 px | Canopy width 7.77 m, 29.2 / 234 px |
| Stengele loading shed | `?view=7342,3422,5` | 58.76 m wall, 221 px | Three packs 3.12 m high, 9.3 / 75 px |
| mbk assembly hall | `?view=8590,4587,5.5` | 30.99 m wall, 112 px | Upper window height 1.94 m, 5.8 / 46 px |
| mbk offices | `?view=9019,4515,6` | 12.74 m wall, 44 px | Window height 2.12 m, 6.3 / 51 px |
| NL | `?view=7736,3586,5.5` | 30.44 m wall, 115 px | West extension 16.1 m wide, 61 / 487 px |
| Cafésito | `?view=8417,4877,6` | 29.99 m gable, 109 px | Roof light 1.80 m wide, 6.6 / 52 px in plan |
| Stützenberger | `?view=7226,4654,5.75` | 26.82 m south wall, 95 px | Window width 5.62 m, 19.9 / 159 px |
| Shell | `?view=7437,4408,6` | 16 m canopy, 58 px | Pump height 2.07 m, 6.2 / 50 px |
| APEG | `?view=7878,4571,5.4` | 20.59 m south wall, 75 px | First row car 4.4 m long, 16 / 128 px |
| Gomm north wing | `?view=8299,4373,6` | 20.46 m west wall, 54 px | Door height 4.65 m, 13.9 / 111 px |
| Gomm yard | `?view=8420,4576,6` | 12.48 m canopy edge, 45 px | Box lengths 7.31 and 5.16 m, 19.2 / 153 and 13.5 / 108 px |
| Berghof | `?view=9530,3720,5.6` | Adjacent tank 18.5 m across, 70 px | Crown height 14.53 m, 43.5 / 348 px |
| Wenzler | `?view=2329,1247,6` | 9.56 m gable, 34 px | Window width 2.92 m, 10.3 / 82 px |
| Elektro Schneider | `?view=3114,2995,5.5` | 11.46 m south wall, 42 px | Dormer length 12.54 m, 31.1 / 249 px |
| Speidel | `?view=4853,1371,5.35` | 30.38 m frontage, 109 px | Window width 4.02 m, 14.4 / 115 px |
| Rinninger Werk 3 | `?view=2336,-663,5.6` | 25.96 m south wall, 92 px | Shaft ring 2.30 m across, 8.7 / 70 px |
| Solar hall | `?view=2480,-220,5.4` | 57.70 m roof edge, 203 px | Strip width 2.45 m, 6.7 / 54 px |
| Krumbach | `?view=-8460,3135,5` | 151.95 m frontage, 558 px | Crate lane 5.24 m wide, 19.2 / 154 px |

Use `?view=6673,2394,6` to see the four dairy vessels and
`?view=-8290,3005,3` for the whole bottling hall. At Werk 3, use
`?view=2195,-652,3.8` for the yard and `?view=2031,-497,6` for the south wall.
Compare the Gomm doors with the unobstructed apron at `?view=8363,4513,5.75`.
Thin rails, seams and straps are widened for legibility. Buildings, roof
equipment and vehicles retain physical scale.

## Rendering and verification

The [shared painter](../scripts/map/landscape.py) draws twenty-two sets of
details after the surveyed walls and roof fixtures. Only the closed canopy
box at the filling station is replaced. Its roof follows the survey
corners at 21.411 m above the 640 m datum. Base tiles, the town inspection
layer, foreground depth and regional geometry share these models. The
panel and light materials 19 and 20 leave the matching roof depth intact.
On the larger plain metal walls the existing sheet material 18 gives
vertical seams at 1.54 m pitch on a single face. This is a material
convention. The survey does not resolve individual joints.
All details travel in the normal map tiles and geometry cells.
On the east side of Krumbach, level-2 cells (−16, 5) and (−16, 6)
each have four level-3 children covering the plant. Keep the adjacent
cell (−15, 5) and its four children as well. A neighbouring roof crosses
x = −7680 between the two cells. The same [building coverage rule](rendering.md#football-pitches-in-the-overview)
applies to other farmsteads and workshops.

Follow the [map rebuild and inspection steps](rendering.md) and check the
[vehicle yard overlay](rendering.md#skatepark-and-zaisenhofen-vehicle-rows).
Rebuild regional inspection after the town inspection. Its close views
cover the railway at Werk 3 and the town boundary at Elektro Schneider.
After the bake run
`.venv/bin/python -m unittest discover -s scripts/map -p 'test_industry_*.py'`.
The tests measure the six dairy gate positions against the OSM nodes,
check door-sized surfaces against photographed walls and sample formerly
lettered areas in the exported tiles. Three samples below Schneider's
red dormer check for show-through from the old pale roof strip. The
dealership test checks the projected clearance between the barrel light
and the panels in the vehicle overlay. Tests also cover the two open fuel
lanes, panel separation, tank heights, roof depths and Krumbach clearing.
Run `.venv/bin/python -m unittest discover -s scripts/map -p 'test_works_north.py'`
for the northern clearances, silos, solar fields and the open shaft that
crosses a regional geometry cell boundary.

Run `.venv/bin/python -m unittest discover -s scripts/map -p 'test_works_east.py'`
to check the dome profile, tank and track clearance, Gomm's west doors,
two exposed roof lights, box bodies, parking distances and tyre contact.
At `?view=7888,4607,6`
the roof of an estate car crosses the boundary between cells 15/8 and 15/9.
The three eastern models occupy these two cells and cells 16/8 and 18/7.
They share vertices of the same colour within each vehicle and the dome.
They require no additional map files.

The paving follows the 10 m terrain grid used by the regional painter.
The base image interpolates ground depth over each 1024 px block. Close
views sample a separate 33 × 33 height grid in each 512 px geometry cell.
The two interpolations differ most at the left side of the tank and the
eastern end of the APEG apron. The slab edges use the higher ground
sample plus a nominal 5 cm allowance. The test samples each paved pixel
at level 3 against the published elevation grid. With the DGM1 archives
available it also checks the same points against the 10 m terrain grid.

[w1436142971]: https://www.openstreetmap.org/way/1436142971
[w438177249]: https://www.openstreetmap.org/way/438177249
[w438141787]: https://www.openstreetmap.org/way/438141787
[w438177269]: https://www.openstreetmap.org/way/438177269
[w438141810]: https://www.openstreetmap.org/way/438141810
[w438177255]: https://www.openstreetmap.org/way/438177255
[w356321970]: https://www.openstreetmap.org/way/356321970
[n4183487693]: https://www.openstreetmap.org/node/4183487693
[w356321029]: https://www.openstreetmap.org/way/356321029
[n11922787719]: https://www.openstreetmap.org/node/11922787719
[w1227900004]: https://www.openstreetmap.org/way/1227900004
[w105809351]: https://www.openstreetmap.org/way/105809351
[w365550083]: https://www.openstreetmap.org/way/365550083
[w365550084]: https://www.openstreetmap.org/way/365550084
[w105809355]: https://www.openstreetmap.org/way/105809355
[w75297953]: https://www.openstreetmap.org/way/75297953
[w438141813]: https://www.openstreetmap.org/way/438141813
[w1436142968]: https://www.openstreetmap.org/way/1436142968
[w859349951]: https://www.openstreetmap.org/way/859349951
[n1324710317]: https://www.openstreetmap.org/node/1324710317
[n8202635730]: https://www.openstreetmap.org/node/8202635730
[w202515147]: https://www.openstreetmap.org/way/202515147
[n889347181]: https://www.openstreetmap.org/node/889347181
[w453027251]: https://www.openstreetmap.org/way/453027251
[w219554631]: https://www.openstreetmap.org/way/219554631
[w219554620]: https://www.openstreetmap.org/way/219554620
[w881644828]: https://www.openstreetmap.org/way/881644828
[n13200411892]: https://www.openstreetmap.org/node/13200411892
[n13200411893]: https://www.openstreetmap.org/node/13200411893
[w33684255]: https://www.openstreetmap.org/way/33684255
[w1285259274]: https://www.openstreetmap.org/way/1285259274
[w1436142966]: https://www.openstreetmap.org/way/1436142966
[w9702165]: https://www.openstreetmap.org/way/9702165
[w29342612]: https://www.openstreetmap.org/way/29342612
[w42887687]: https://www.openstreetmap.org/way/42887687
