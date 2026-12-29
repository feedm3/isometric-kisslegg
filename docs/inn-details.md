# Inns, cafés and restaurant terraces

The [building register](../scripts/map/inn_details.py) puts 20 venues on
21 surveyed buildings in the existing tile, inspection and survey layers.
All the artwork travels with the scenery. The
[Ochsen](../scripts/map/inn_ochsen.py) and the
[Schloßmetzgerei](../scripts/map/inn_butcher.py) replace simplified roofs
and walls. All other sites keep the surveyed building. The new faces
participate in the model bounds and depth test. Roof and canopy faces cast
shadows. Eleven paved areas join the existing ground, with a 0.81 m radius
of soil around the tree between Linde and Dolomiti.

## Survey and scale

The measurements below use the cached LGL LoD2, DGM1 and nDOM1 archives,
the [DOP20 derivatives](../data/orthophoto-sources.json) at 0.5 m per pixel
and OpenStreetMap. The photo cells are `565-5293`, `566-5293`, `566-5292`,
`566-5291`, `563-5292` and `564-5291`. The [place list](../data/places.json) gives
starting points, sometimes in the middle of a large property. The venue
links document what belongs there. The artwork is original. Colours, shop
windows, ornamental signs, plants and exact table or door positions are
illustrative unless a specific observation is given below.

Each [wall](../scripts/map/inn_fronts.py) follows an edge in EPSG:25832,
relative to 566000 E, 5293000 N and 640 m elevation. Measure from left to
right looking at the façade. The outward direction is negative local y.
The LoD2 column omits the common `DEBW_001000` prefix. Widths compare two
endpoints on that edge via `raster.project` at a common height. Use the
centre coordinates in `?view=2253,1190,3` for context and change the last
number to 6 for a close view. A native pixel spans eight CSS pixels there.
On a 390 px phone that leaves about 49 native pixels across the screen.
Use zoom 4.5 to see a full frontage or the two sides of the garden café.

| Site and reference | LoD2 | Centre x, y | Edge in metres → native pixels | Landmark in the illustration |
| --- | --- | --- | --- | --- |
| [Hotel-Gasthof Ochsen](https://www.ochsen-kisslegg.de/de/hotel/impressionen/) | dhif6 | 2253, 1190 | 34.81 → 120.81 | Twin gables, coloured shutters, gilded ox and a pair of small trees |
| [Schlossgarten](https://www.ochsen-kisslegg.de/de/restaurant/schlossgarten/) | dhif3 | 2088, 1122 | 2.10 → 7.31 per table | Six trestle sets and bunting on the lawn by the castle path |
| [Gleis Neun](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/16/gleis-neun) | dhiq7 | 1125, −65 | 11.00 → 40.03 | Clock over the round arch, green shutters and seven bench sets by the tracks |
| [Schloßmetzgerei](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/22/schlossmetzgerei-imbiss) | dhij9 | 796, 365 | 21.76 → 68.94 | Rose gable, pig crest and lower service roof facing the lane |
| [Sontag's Schlossparkrestaurant](https://sontags-kisslegg.de/) | dhigJ | 1348, 702 | 8.70 → 29.55 | Curved glazing, fan of green roof ribs and terrace above the park |
| [Eiscafé Dolomiti](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/14/eiscafe-dolomiti) | dhifA | 1930, 1189 | 12.91 → 39.49 | Three scoops on the upper gable, striped awning and a counter on the west wall |
| [Linde](https://de.restaurantguru.com/Linde-Kisslegg) | dhifz | 1901, 1183 | 7.22 → 27.41 | Lime tree, green valance and bottles on the sill |
| [Waaghaus Kebab](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/19/waaghaus-kebab) | dhiiy | 1112, 607 | 8.86 → 30.29 | Balance scales, takeaway window, projecting counter and chimney |
| [Lotus Asia Küche](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/8/lotus-asia-kueche) | dhiiE | 1023, 525 | 15.07 → 49.71 | Five-petal blossom and a row of red lanterns along the slope |
| [Zappa](https://www.openstreetmap.org/node/940243225) | dhif4 | 2138, 1237 | 11.72 → 33.83 | Blue bar frontage turning around the 1.98 m corner with a cocktail glass |
| [Herrenstraße 7](https://vgv-kisslegg.de/ueber-uns/projekte/herrenstrasse7) | dhifw | 1836, 1355 | 6.78 → 23.03 | Coffee cup and a flower display in the former florist's shop, partly behind the church |
| [Metzgerei Sontag](https://metzgerei-sontag.de/kontakt/) | dhieW | 2836, 1228 | 19.90 → 75.52 | Cleaver, shop counter and shallow awning on Jägerstraße |
| [Swagat](https://swagat-kisslegg.de/kontakt/) | dhifQ | 1749, 1088 | 15.65 → 49.22 | Steaming bowl, amber awning and two tables at the south wing |
| [Kaffeehaus Strang-Einhauser](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/20/baeckerei-kaffeehaus-strang-einhauser) | dhidL | 2251, 1266 | 14.83 → 41.30 | Pretzel, loaves behind the glazing and [outdoor seating](https://www.openstreetmap.org/node/2124818890) |
| [La Dolce Vita](https://www.kisslegg.de/buerger/freizeit-kultur/gastronomie/13/pizzeria-la-dolce-vita) | dhidJ | 2165, 1308 | 15.75 → 43.31 | Flower boxes on the long west wall and pasta on the angled entrance |
| [Lieblings-Café](https://sz-kisslegg.de/cafe/) | sZuFz | 2971, 2115 | 5.46 → 14.54 | Layer cake poster in the west vestibule, two striped parasols by the garden path |
| [Da Salvatore](venue-research.md#da-salvatore) | dhiXC | 7828, 3908 | 11.71 → 44.43 | Pizza with a loose slice above the driver's door |
| [Kegelstüble Zaisenhofen](https://diebildschirmzeitung.de/kisslegg/der-dfgk-laedt-zu-kegelnachmittag-nach-zaisenhofen-258267/) | dhiZk | 8059, 4142 | 4.40 → 15.80 | Three pins and a ball by the 14.76 m dining wing |
| [Burgermoos-Stüble](https://www.kisslegg.de/buerger/freizeit-kultur/gastronomie/6/burgermoos-stueble-oberriedgarten) | dhjds | −4905, 4724 | 15.30 → 58.12 | Horseshoe on the timber gable and a sheltered beer garden |
| [Café Heimat Bärenweiler](https://heimat-baerenweiler.de/cafeheimat/) | uj9r3, dhj6I | 615, 5290 | 8.65 → 26.51 and 40.45 → 123.77 | Two sets of tables on the stepped deck and nine dormers on the adjoining wing |

At the same angle a 1.80 m adult measures 5.39 native pixels. The glazed
doorways are 1.45–2.62 m wide and 2.17–2.73 m tall, or 6.50–8.17 native
pixels tall. The little brass pulls sit 1.09 m above the threshold.
The 2.10 × 0.62 m beer tables and 0.98 × 0.74 m café tables both reach
0.78 m. Benches and chairs reach 0.46 and 0.48 m. Octagonal parasols are
2.48–3.32 m across, with the rim at 2.15 m and the peak at 2.66 m.
At Schlossgarten the two bright covers span 10.5 native pixels at level 3,
11.0 at level 5 and 11.06–11.13 at inspection, excluding the dark edge. The
3.14 m canopy allows up to 11.93 pixels including the edge. Signs up to about
3 m across, 0.24 m mugs, broad flower heads and high-contrast mullions make
the subject readable through the reduced tiles.

The camera sees the top and two sides of each solid fitting. `Wall.block`
projects the viewing direction onto the local axes before choosing the two
vertical faces. At the west entrance of the Lieblings-Café the visible
end of the planter lies at the larger local x. On the garden terrace the
visible edge runs along the larger y. The blocks keep three faces in both
cases. Trestle legs reach 0.23 m below their reference level to meet the
uneven lawn under all six sets at Schlossgarten.

## Fitting the buildings

**Ochsen.** The LoD2 front runs from (88.38, 88.03) to (122.99, 91.74)
about 8 m high. Its base is at local z = 6.896 m. The single hip reached
10.725 m above that base. Adding nDOM1 to DGM1 and subtracting the base
instead gives two high strips near 7.7 and 28.3 m along the front. The new
model follows these with 12.35 and 11.59 m ridges, a 7.92 m valley and
a 10.48 m transverse ridge. The tall stack reaches 14.19 m. Two pale spots
on the centre slope read as roof lights. The two gridded fields echo the
orthophoto without assigning a function to them. The
[hotel's exterior descriptions](https://www.ochsen-kisslegg.de/de/layout/)
and [visitor photograph listing](https://www.holidaycheck.de/hm/bilder-videos-hotel-gasthof-ochsen/d6d3a952-5519-31f8-9ce7-e3a0bdfee217/-/m/picture/mediaId/27991a59-9a12-4a9a-862e-c3b1e97b3726)
suggest the shutter colours and ox motif. The exact window rhythm is inferred.

The isolated hotel depth silhouette at three samples per pixel grew from
(2177.33, 1140.67)–(2324.00, 1241.00) to (2175.00, 1138.67)–(2327.67,
1241.33). The `herrenstrasse-east` walk stays 2.37 m from fittings at
pedestrian height. Replaying all 326 poses in each direction through
[`visible_pixels`](../scripts/map/traffic.py) against both silhouettes
hid zero of 62,050 painted body samples in each case. Other objects along
the street still occlude the walker. Keep the shared movement masks in
the rebuild whenever the hotel changes.

**Gleis Neun.** The [bakery](https://www.strang-einhauser.de/kopie-von-gesch%C3%A4fte)
lists Bahnhofstraße 7. The municipality describes a sun terrace and the
[mapped bakery](https://www.openstreetmap.org/node/2287200664) lies inside
the station.
The [station listing](https://remstal.de/artikel/bahnhof-kisslegg/id/0cdac9b5-c636-4c16-9d2b-d90b31096950/lang/de)
and [2016 exterior](https://commons.wikimedia.org/wiki/File%3AEmpfangsgeb%C3%A4ude_Bahnhof_Ki%C3%9Flegg_2016.jpg)
informed the pale plaster, shutters and clock. The clock is decorative.
The 11 m entrance is recessed between two 5.84 m gables with peaks at
13.55 m above the LoD2 base of 8.932 m. The existing roof and solar field
stay in place. The number nine and cup over the right counter are original.

The [mapped garden](https://www.openstreetmap.org/way/1413590164) shares the
forecourt with [the station reunion](scene-dressing.md#endlich-da). The
2.10 m tables project to 7.63 native pixels each. The seats follow the
rise towards the platform, 0.54–0.74 m above the station base. The outer
edges of all furniture and fabric stay at least 0.36 m inside the polygon.
Low fittings are 2.45 m from the waiting groups' feet. The projected
terrace clears every pose of the greeters and walkers by 3.96 and 5.68
native pixels respectively, and the family bounds by 4.64 pixels.
The closest track centre line passes 8.18 m away. Use `?view=1125,-65,5.75`
on a desktop to include the café, passengers and platforms. On a phone,
inspect the clock at `?view=1094,-58,6` and the tables at `?view=1168,-91,6`.

**Schloßmetzgerei.** The [operator](https://www.schlossmetzgerei.de/ueber-uns/)
confirms production at Schloßstraße 53 and the
[mapped shop](https://www.openstreetmap.org/node/2308898001) falls inside
the same shell. The shop entrance faces away from the camera. The visible
lane wall runs from (−102.06, 571.76) to (−81.55, 579.02). LoD2 continues
the high ridge over the service wing. The orthophoto and nDOM1 show a
drop about 9 m along the wall. The replacement retains the eastern 12.58 m
of the house with 9.38 m eaves and a 13.55 m ridge above the base at
5.922 m. The low roof now starts at 5.74 m and rises to 8.44 m. The
pig and battlements on the exposed gable and the two small vents are
illustrative.

**Schlosspark.** The [municipal description](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/9/sontags-schlossparkrestaurant)
places a sun terrace at Sontag's. The eastern 7.52 × 7.15 m projection
has a low flat roof, level with the rising approach from Schloßstraße.
The deck follows it at 2.77 m above the building base. The window band
wraps a 5.05 m radius from LoD2. The nearest point on the
`schlossstrasse-north` walk is 2.18 m above the base and 1.50 m from
the fittings at pedestrian height. Unprojecting the compressed walk poses
with the regional terrain gives 1.40 m here and 2.45 m at the Ochsen.
Farther south the Schlossgarten tables fit among surveyed crowns west
of the castle path. The small building
at the approach supplies their survey cell. Their exact layout is a
seasonal illustration.

**Town shops.** Two flat roofs (`dhifn` and `dhifo`) meet the Dolomiti
gable at 3.01 and 3.02 m. The 3.84 m awning and ice cream counter face
the courtyard on the 4.23 m west wall. The door follows the 2.04 m return
of the first link. See `?view=1901,1175,5.75` for both shops and the existing
[ice cream and bar scenes](scene-dressing.md#eisnase).
The [Linde map point](https://www.openstreetmap.org/node/4248419099) and the
Zappa point agree with the place list. A search of the municipal directory
and public listings did not establish the current operators of the two bars.
The [municipality](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/27/indisches-spezialitaeten-restaurant-swagat)
and operator agree on Swagat at Schloßstraße 7. An older
[map entry](https://www.openstreetmap.org/node/2000243693) names La Piazza.
Only the south wing gets new shopfronts. The bank shares the building.
The tables sit 4.06 m from the wall. Their chairs leave 1.07 m to the
nearest ground contact of the [Saturday market](scene-dressing.md#apfel-im-hut).
Even with the fabric included, Swagat clears every pose at the produce
stall by 4.25 native pixels.

**Lieblings-Café.** The operator describes a public café with summer
seating. The [developer](https://www.tenbrinke.com/de/projekte/abgeschlossene-projekte/referenzen-details/im-alter-idyllisch-wohnen-in-ki%C3%9Flegg-kissl00002.html)
identifies House 2. The [ground-floor plan on page 31](https://www.tenbrinke.com/de/projekte/abgeschlossene-projekte/referenzen-details/im-alter-idyllisch-wohnen-in-ki%C3%9Flegg-kissl00002.html?file=files%2Fobject_manager%2Fgermany%2FKi%C3%9Flegg%2FPfarrer-Lohr-Str.+7%2F20220301+Pflege+Seniorenresidenz+Ki%C3%9Flegg+Expos%C3%A9_Ansicht_ohne+KfW_neuer+Verk%C3%A4ufer.pdf#page=31)
places the cafeteria and terrace in the central link opposite the public
entrance. Matching the plan to the survey suggests the 5.46 m vestibule
on Pfarrer-Lohr-Straße and the 10 m projection towards the garden. The
6.72 × 2.24 m illustrated deck keeps the seats west of the path. Only the
public link gets new details. Its northern roof steps up to 13.63 m above
the base at 10.876 m. A 2.90 × 3.14 m bright patch reaches 14.51 m, near
the measured 14.6 m. The southern slope follows the surveyed roof.
The doorway at `?view=2931,2127,6` and the tables at `?view=3009,2102,6`
fit into separate phone views.

**Zaisenhofen and Oberriedgarten.** The [town listing](https://www.kisslegg.de/buerger/freizeit-kultur/gastronomie/1/ristorante-la-trattoria-zaisenhofen)
gives Steinbeisstraße 7. The earlier address survey identifies 7/1 in the
eastern hall. Its new door is 7.21 m along the south face. The existing
`pizza-express` scene supplies three 2.94 m parasols, the parked cars and
the delivery Punto. At `?view=7845,3924,6` the tree clips the second
parasol and covers the third. The runner's first pose is 0.82 m from
the pulls in plan. The path retains 0.63 m clearance to the nearest low
fittings. In Oberriedgarten the pale strip
below the gable and a sloping nDOM1 return inform the 3.31 m deep veranda.
Its roof falls from 3.98 to 3.28 m above the base. The 12.97 × 3.50 m
deck leaves an aisle to the door between the tables and the supports.

**Bärenweiler.** The operator describes a terrace in front of the café.
The [estate outline](https://www.openstreetmap.org/way/653785901) and
orthophoto support a paved court at the main complex. The exact café bay
is uncertain. An [earlier address check](place-context.md) identified
`dhj6J` about 80 m away. The illustrated terrace occupies the low link,
where the ground rises towards the door, and the nine equally spaced
marks on the adjoining roof are interpreted as dormers. Existing household
exclusions and the wedding scene stay in place.

## Verification

After the [map rebuild](rendering.md), run
`.venv/bin/python -m unittest discover -s scripts/map -p test_inn_details.py`.
The tests inspect the compressed town tiles at levels 3, 5 and inspection,
the regional tiles at levels 2 and 3, and the station inspection strips at
levels 4–6. In the published regional mesh, depth probes sample the veranda
slope, both pizzeria awnings and three of the nine Bärenweiler dormers.
The tests also check the pizza delivery poses, the station reunion, the
Saturday market, the two closest town walks and the Burgermoos deck.
On a fresh export, `pnpm test:e2e tests/browser/pizza-detail.spec.ts`
holds the model index back while the camera stays still. The two visible
parasols and the blue car should sharpen as soon as the index arrives,
keeping their ground positions and the tree's cut through the canopy.
The test also drops the first index or model page on a paused map.
Visible actors share a retry after 30 seconds or on reconnection. Moving
the camera slightly during the delay keeps the original deadline. If the
retry also fails, a paused scene waits for the next connection event.
Leaving the scene cancels the subscription. Hidden tabs wait for visibility.
Use [the scale checks](rendering.md#checking-model-scale)
and review the centres above with neighbouring buildings and trees visible.
