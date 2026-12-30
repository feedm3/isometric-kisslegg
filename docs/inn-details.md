# Inns, cafés and restaurant terraces

The [building register](../scripts/map/inn_details.py) puts 20 venues on
22 surveyed building parts in the existing tile, inspection and survey layers.
All the artwork travels with the scenery. The
[Ochsen](../scripts/map/inn_ochsen.py) and the
[Schloßmetzgerei](../scripts/map/inn_butcher.py) replace simplified roofs
and walls. All other sites keep the surveyed building. The new faces
participate in the model bounds and depth test. Roof and canopy faces cast
shadows. Ten paved areas join the existing ground.

## Survey and scale

The measurements below use the cached LGL LoD2, DGM1 and nDOM1 archives,
the [DOP20 derivatives](../data/orthophoto-sources.json) at 0.5 m per pixel
and OpenStreetMap. The photo cells are `565-5293`, `566-5293`, `566-5292`,
`566-5291`, `563-5292` and `564-5291`. The [place list](../data/places.json) gives
starting points, sometimes in the middle of a large property. In the table
below, n and w identify nodes and ways in the local Tübingen OSM extract.
The links open their current records, which may have changed.
None of the 22 footprints has a tagged entrance. The closest such node at
the station, [13068126943](https://www.openstreetmap.org/node/13068126943),
is 20.9 m away and on level −1. A business point, animation endpoint or
paved area alone cannot locate a door.

The fourteen thresholds below follow identifiable openings in exterior
photographs or a site plan, aligned to the survey by roof shape, frontages
and approaches. They represent building entrances without assigning exclusive
use to tenants. Positions within each bay, frame colours, glazing, step counts
and seasonal furniture remain approximate. The hotel has a small projecting
gilt figure. There are no added business names, logos or pictorial plaques.
All artwork is original. The photographs remain with their publishers.

Each [wall](../scripts/map/inn_fronts.py) follows an edge in EPSG:25832,
relative to 566000 E, 5293000 N and 640 m elevation. Measure from left to
right looking at the façade. The outward direction is negative local y.
The LoD2 column omits the common `DEBW_001000` prefix. Widths compare two
endpoints on that edge via `raster.project` at a common height. Use the
centre coordinates in `?view=2253,1190,3` for context and change the last
number to 6 for a close view. A native pixel spans eight CSS pixels there.
On a 390 px phone that leaves about 49 native pixels across the screen.
Use zoom 4.5 to see a full frontage or the two sides of the garden café.

| Site and visual or address reference | LoD2 · OSM | Centre x, y | Edge in metres → native pixels | Evidence and limits |
| --- | --- | --- | --- | --- |
| [Hotel-Gasthof Ochsen](https://www.ochsen-kisslegg.de/de/hotel/impressionen/) | dhif6 · [n940243242](https://www.openstreetmap.org/node/940243242), [n2124813464](https://www.openstreetmap.org/node/2124813464) | 2253, 1190 | 34.81 → 120.81 | Two openings on Herrenstraße 21, under the west gable and near the east end. |
| [Schlossgarten](https://www.ochsen-kisslegg.de/de/restaurant/schlossgarten/) | dhif3 · [n7552409602](https://www.openstreetmap.org/node/7552409602) | 2088, 1122 | 2.10 → 7.31 per table | Seasonal garden west of the castle path. The pin is about 10 m north of the illustrated seats. No doorway was established at the small building. |
| [Gleis Neun](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/16/gleis-neun) | dhiq7 · [n2287200664](https://www.openstreetmap.org/node/2287200664), [w1413590164](https://www.openstreetmap.org/way/1413590164) | 1125, −65 | 11.00 → 40.03 | Two station doors under the middle pair of four arches, facing Bahnhofstraße 7. |
| [Schloßmetzgerei](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/22/schlossmetzgerei-imbiss) | dhij9 · [n2308898001](https://www.openstreetmap.org/node/2308898001) | 796, 365 | 21.76 → 68.94 | Shop door left of centre on the hidden east gable at Schloßstraße 53. |
| [Sontag's Schlossparkrestaurant](https://sontags-kisslegg.de/) | dhigJ · [n2308898003](https://www.openstreetmap.org/node/2308898003) | 1348, 702 | 8.70 → 29.55 | Curved bay and low eastern terrace at Schloßstraße 26. No resolved doorway. |
| [Eiscafé Dolomiti](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/14/eiscafe-dolomiti) | dhifA · [n5092310389](https://www.openstreetmap.org/node/5092310389) | 1930, 1189 | 9.28 → 28.36 | Door and timber framing on the gable facing the square at Schloßstraße 3. Plain plaster at the rear. |
| [Linde](https://www.openstreetmap.org/node/4248419099) | dhifz · [n4248419099](https://www.openstreetmap.org/node/4248419099) | 1901, 1183 | 7.22 → 27.41 | Narrow rear gable at Dr.-Franz-Reich-Straße 1. No confirmed entrance. |
| [Waaghaus Kebab](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/19/waaghaus-kebab) | dhiiy · [n2301045308](https://www.openstreetmap.org/node/2301045308) | 1112, 607 | 8.86 → 30.29 | Stack on the west slope at Schloßstraße 37. No service window or door located. |
| [Lotus Asia Küche](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/8/lotus-asia-kueche) | dhiiE · [n2308898000](https://www.openstreetmap.org/node/2308898000) | 1023, 525 | 15.07 → 49.71 | Older Kanton point at Schloßstraße 43. No entrance located on the slope. |
| [Zappa](https://www.openstreetmap.org/node/940243225) | dhif4 · [n940243225](https://www.openstreetmap.org/node/940243225) | 2138, 1237 | 11.72 → 33.83 | Map point just outside the 1.98 m chamfer at Herrenstraße 17. No doorway inferred. |
| [Herrenstraße 7](https://vgv-kisslegg.de/ueber-uns/projekte/herrenstrasse7) | dhifw · [n2298847254](https://www.openstreetmap.org/node/2298847254) | 1836, 1355 | 6.78 → 23.03 | Project description confirms crafts and coffee inside. No exterior entrance located. |
| [Metzgerei Sontag](https://metzgerei-sontag.de/metzgerei/) | dhieW · [n2124821586](https://www.openstreetmap.org/node/2124821586) | 2836, 1231 | 19.90 → 75.52 | Glazed door under the pitched timber porch at Jägerstraße 27. |
| [Swagat](https://swagat-kisslegg.de/kontakt/) | dhifQ · [n2000243693](https://www.openstreetmap.org/node/2000243693) | 1749, 1088 | 15.65 → 49.22 | Earlier La Piazza point, shared block at Schloßstraße 7. Tables on the south apron, no resolved doorway. |
| [Kaffeehaus Strang-Einhauser](https://www.strang-einhauser.de/kopie-von-gesch%C3%A4fte) | dhidL, dhidM · [n2124818890](https://www.openstreetmap.org/node/2124818890), [n6045190973](https://www.openstreetmap.org/node/6045190973) | 2251, 1266 | 14.83 → 41.30 and 6.59 → 22.92 | Two adjacent north-facing entrances on Herrenstraße. A third, white door faces the tables in the bakery’s west court. |
| [La Dolce Vita](https://www.kisslegg.de/buerger/freizeit-kultur/gastronomie/13/pizzeria-la-dolce-vita) | dhidJ · [n2296487488](https://www.openstreetmap.org/node/2296487488) | 2165, 1308 | 15.55 → 54.19 | Central portal in the broad north gable on Herrenstraße 16, away from the visible chamfer. |
| [Lieblings-Café](https://sz-kisslegg.de/unser-haus/) | sZuFz · [w1027202573](https://www.openstreetmap.org/way/1027202573) | 2971, 2115 | 5.46 → 14.54 | Shared western vestibule on Pfarrer-Lohr-Straße 7, garden seating opposite. |
| [Da Salvatore](venue-research.md#da-salvatore) | dhiXC · [n6128458675](https://www.openstreetmap.org/node/6128458675), [n7741652503](https://www.openstreetmap.org/node/7741652503) | 7828, 3908 | 11.71 → 44.43 | The delivery scene uses the south apron at Steinbeisstraße 7/1. Door location unresolved. |
| [Kegelstüble Zaisenhofen](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/2/kegelstueble-zaisenhofen) | dhiZk · [w438177250](https://www.openstreetmap.org/way/438177250) | 8063, 4149 | 4.40 → 15.80 | South door after three windows on the 14.76 m dining wing at Steinbeisstraße 4. |
| [Burgermoos-Stüble](https://www.kisslegg.de/buerger/freizeit-kultur/gastronomie/6/burgermoos-stueble-oberriedgarten) | dhjds · [n2903359229](https://www.openstreetmap.org/node/2903359229), [w286662142](https://www.openstreetmap.org/way/286662142) | −4905, 4724 | 15.30 → 58.12 | Covered seating at Oberriedgarten 8. The pictured doors under the long eaves cannot be assigned to the south gable. |
| [Café Heimat Bärenweiler](https://heimat-baerenweiler.de/die-heimat) | uj9r3, dhj6I · [w653785901](https://www.openstreetmap.org/way/653785901) | 582, 5318 | 24.74 → 75.76 and 40.45 → 123.77 | Main steps at the centre of the west house. Tables beside the low glazed link. Exact café entrance uncertain. |

At the same angle a 1.80 m adult measures 5.39 native pixels. The modelled
doorways are 1.09–2.16 m wide and 2.16–2.65 m tall, or 6.47–7.94 native
pixels tall. At zoom 6 that gives 52–64 CSS pixels beside a 43 px adult.
The small pulls sit 1.09 m above the threshold. The stair flights have
0.16–0.17 m risers, 0.32 m treads and a deeper landing by each door.
The 2.10 × 0.62 m beer tables and 0.98 × 0.74 m café tables both reach
0.78 m. Benches and chairs reach 0.46 and 0.48 m. Octagonal parasols are
2.48–3.32 m across, with the rim at 2.15 m and the peak at 2.66 m.
At Schlossgarten the two bright covers span 10.5 native pixels at level 3,
11.0 at level 5 and 11.06–11.13 at inspection, excluding the dark edge. The
3.14 m canopy allows up to 11.93 pixels including the edge. The ox projects
about 1.3 m from its wall, with a roughly 0.9 m body. The 0.24 m mugs, flower
heads and high-contrast mullions are exaggerated for the reduced tiles.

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
orthophoto without assigning a function to them. The operator's street
photograph shows five window axes under the western gable and four under
the eastern one. The doors are about 7.7 and 33 m from the west corner.
The gilded animal hangs perpendicular to the wall on a narrow bracket
roughly 1.6 m left of the first door.

The isolated hotel depth silhouette at three samples per pixel grew from
(2177.33, 1140.67)–(2324.00, 1241.00) to (2175.00, 1138.67)–(2327.67,
1241.33). The `herrenstrasse-east` walk stays 2.68 m from fittings at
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
The 11 m centre section is recessed between two 5.84 m gables with peaks at
13.55 m above the LoD2 base of 8.932 m. The existing roof and solar field
stay in place. The municipal and operator photographs show the shared
stairs below the middle arches, about 4.1 m and 6.9 m from the west edge
of the recess. The model puts their sills 0.88 m above the base.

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
municipal and shop photographs place the threshold about 3.7 m from the
south end of the east gable.
Three low steps bring the shop to 2.64 m above the base, over the local
street level of about 2.2 m.

**Metzgerei Sontag.** The [municipal photo](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/18/metzgerei-sontag-imbiss)
and the operator's straight-on view show paired displays on either side
of a glazed opening in a stone surround. The projecting roof at Jägerstraße
puts the door about 15 m along the south-facing wall, near the mapped shop.
The wall up to the drainpipe on the right is bare. The next ground-floor
window belongs to the adjoining wing.

**Schlosspark.** The [municipal description](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/9/sontags-schlossparkrestaurant)
places a sun terrace at Sontag's. The eastern 7.52 × 7.15 m projection
has a low flat roof, level with the rising approach from Schloßstraße.
The deck follows it at 2.77 m above the building base. The window band
wraps a 5.05 m radius from LoD2. The nearest point on the
`schlossstrasse-north` walk is 2.18 m above the base and 1.50 m from
the fittings at pedestrian height. Unprojecting the compressed walk poses
with the regional terrain gives 1.40 m here and 2.74 m at the Ochsen.
Farther south the Schlossgarten tables fit among surveyed crowns west
of the castle path. The small building
at the approach supplies their survey cell. Their exact layout is a
seasonal illustration.

**Town shops.** Two flat roofs (`dhifn` and `dhifo`) meet the Dolomiti
gable at 3.01 and 3.02 m. The municipal exterior shows the timbered
gable facing the tree on the square, with a person in an open doorway
beside a glazed leaf with a handle. The opening is about 5.2 m from the
east end of the north-west front. The low west wall and the rear link have
no evidence of public use. See `?view=1901,1175,5.75` for the
[ice cream and bar scenes](scene-dressing.md#eisnase).

On Herrenstraße the [bakery operator](https://www.strang-einhauser.de/kopie-von-gesch%C3%A4fte)
shows both businesses side by side, with a central door in each house.
The [municipal entry](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/20/baeckerei-kaffeehaus-strang-einhauser)
gives number 20. The cream café lies east of the coral bakery. The three
upper windows in the municipal photograph match the long west face in the
[operator's historic view](https://www.strang-einhauser.de/story).
A single white door with an arched light sits about 5.8 m from the street
corner. Two trestle tables and a pale yellow parasol occupy the paved
corner beside the bakery window. The café also shows seats on the street,
but their exact positions are unclear.

The municipality's La Dolce Vita photograph shows
the old Hirsch-Post building. Only the broad front portal was located
unambiguously. The use of individual openings on the return is unclear.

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

**Lieblings-Café.** The [operator](https://sz-kisslegg.de/cafe/) describes a public
café with summer seating. The [developer](https://www.tenbrinke.com/de/projekte/abgeschlossene-projekte/referenzen-details/im-alter-idyllisch-wohnen-in-ki%C3%9Flegg-kissl00002.html)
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
gives Steinbeisstraße 7. The [restaurant advertisement, page 10](https://sv-beuren.de/wp-content/uploads/2018/07/02_03_06.pdf#page=10)
gives 7/1. The address node and the ALKIS point put 7/1 in the eastern
hall. The restaurant point is 6.66 m outside that shell. DOP20 shows
sunshades on the apron. The existing `pizza-express` scene supplies three
2.94 m parasols, parked cars and the delivery Punto. At
`?view=7845,3924,6` the tree clips the second parasol and covers the third.
The runner starts about 0.95 m from the façade, on the clear apron.

At the Kegelstüble the municipal photograph looks past the open, covered
west corner along three windows towards the dark door with a single
step. The 4.4 m recess and the offset to the lane building identify the
wall. A partly screened opening inside the recess is omitted. The threshold is about 7.7 m from the corner. At Oberriedgarten the
pale strip below the gable and a sloping nDOM1 return inform the
3.31 m deep veranda. Its roof falls from 3.98 to 3.28 m above the base.
The 12.97 × 3.50 m deck leaves an aisle between covered and open seating.

**Bärenweiler.** The operator describes a [café terrace](https://heimat-baerenweiler.de/cafeheimat/).
The [estate outline](https://www.openstreetmap.org/way/653785901),
orthophoto and exterior views identify the large west house with striped
shutters, a continuous dormer and a white door at the path fork. The
raised landing meets the centre bay about 1.36 m above the base. At the
right edge of the [estate photograph](https://heimat-baerenweiler.de/die-heimat)
a low glazed link carries a roof railing above a closed awning. The
8.65 m frontage spans 26.51 native pixels. The terrace below the glazing
has a low retaining wall and a rail on the path side. The photograph,
DGM1 and nDOM1 suggest an 8.35 × 5.45 m deck at 1.31 m above the base
of 16.619 m. Two timber tables illustrate the visible seating. Their
layout is approximate. No separate entrance or steps can be located with
confidence on the glazed wall. An [earlier address check](place-context.md) identified
`dhj6J` about 80 m away. Household exclusions and the wedding scene stay
in place.

## Verification

After the [map rebuild](rendering.md), run
`.venv/bin/python -m unittest discover -s scripts/map -p test_inn_details.py`.
The tests check the directions and positions of all fourteen thresholds,
including hidden façades, the orientation of the small ox, the Dolomiti
timber, the clear west approach to the bakery and the link railing. They
inspect the compressed town tiles at levels 3, 5 and inspection,
the regional tiles at levels 2 and 3, and the station inspection strips at
levels 4–6. In the published regional mesh, depth probes sample the veranda
slope, the high pizzeria eave, the Kegelstüble shelter and the Bärenweiler
deck, tables and dormers. The tests also check the pizza delivery poses, the
station reunion, the Saturday market, the two closest town walks and
the Burgermoos deck.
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
