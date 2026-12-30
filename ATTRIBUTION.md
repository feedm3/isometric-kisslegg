# Sources and reuse

The [README screenshot](docs/atlas.webp) shows the [town centre and Zellersee](https://isometric-kisslegg.dietenberger.me/?view=1750,1390,2.25)
in the exported atlas with the scene guide open. Captured at 1280 × 800 CSS
pixels, 1.5× density and 10 seconds into the shared loop. The screenshot
credits and reuse terms below apply.

| Material | Origin and modifications | Terms |
| --- | --- | --- |
| Building geometry | LGL Baden-Württemberg, LoD2 CityGML, 41 survey tiles listed in `data/region-survey.json`, including town tile 32/565/5292. Roof and wall surfaces are triangulated, styled and projected. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [LGL product](https://www.lgl-bw.de/Produkte/3D-Produkte/3D-Gebaeudemodelle/LoD2/) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| [Parish church](docs/parish-church.md) | The LoD2 walls, roof, DGM1, nDOM1 and DOP20 locate the new tower cap, porch, chapel and terrace. OpenStreetMap provides the course of the Kirchweg steps. The Gemeinde Kißlegg, Montaregio and the regional tourism directory provide exterior views. The clock, cross, windows, shutters, sundial, dormers, handrails and finishes are original drawings. | © OpenStreetMap contributors, ODbL 1.0 · Datenquelle: LGL-BW, www.lgl-bw.de, dl-de/by-2-0 (verändert) · original illustration CC BY 4.0. Photographs stay with their publishers. |
| [St. Anna](docs/parish-church.md#st-anna) | LGL LoD2, DGM1, nDOM1 and DOP20 locate the chapel, second hall, walls and planting. The municipal cemetery site, Oberschwaben Tourismus and the cited Wikimedia Commons views helped identify the buildings and architectural features. All finishes and garden details are original illustrations. | © OpenStreetMap contributors, ODbL 1.0 · Datenquelle: LGL-BW, www.lgl-bw.de, dl-de/by-2-0 (verändert) · original illustration CC BY 4.0. No photographs are redistributed. |
| [Inns and cafés](docs/inn-details.md) and [workshops and factories](docs/industry-details.md) | LGL LoD2, DGM1, nDOM1 and DOP20 inform building dimensions, roof outlines, additions and courtyards. The pinned OSM extract locates roads, drives, gardens and the six service points on [way 351949969](https://www.openstreetmap.org/way/351949969). The linked site records identify the operator photographs, plans and public references used to assign entrances and the projecting figure at the Ochsen. Openings, furniture, vehicles and finishes are drawn for the atlas. | © OpenStreetMap contributors, ODbL 1.0 · Datenquelle: LGL-BW, www.lgl-bw.de, dl-de/by-2-0 (verändert) · original illustration CC BY 4.0. No third-party photos or logos are bundled. |
| Bridges | OpenStreetMap ways and LGL DGM elevations locate the illustrated decks and connect them to the approaches. Overlapping LoD2 bridge slabs are replaced in the drawing. Railings, abutments, plank spacing and colours are illustrative. | © OpenStreetMap contributors, ODbL 1.0. Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [OSM copyright](https://www.openstreetmap.org/copyright) · [LGL licence](https://www.govdata.de/dl-de/by-2-0) |
| Roof colours and rooftop details | LGL DOP20 colour orthophotos, accessed 2026-12-02 and sampled at 0.5 m across the illustrated extent. Illustrated tones represent LoD2 and supplementary roof faces. Adjacent slopes are compared under estimated local source illumination to distinguish shade from material changes. Narrow unsampled borders can inherit a consistent nearby roof tone. The three school roof strips were checked against native 20 cm imagery. Selected rectangular contrasts are generalised to four corners. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [LGL orthophotos](https://www.lgl-bw.de/Produkte/Geodatendienste/Luftbildprodukte/) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| [Fresh asphalt on Herrenstraße](docs/rendering.md#fresh-asphalt-on-herrenstraße) | Local OSM centreline and LGL DGM1 locate this fictional street scene. The asphalt, vehicles and workers are original illustrations. They describe no actual operator, infrastructure or household. | © OpenStreetMap contributors, ODbL 1.0 · Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert) · original illustration CC BY 4.0. |
| [Achweg roof details](docs/rendering.md#achweg-junction-and-closed-roof-party-scene) | LGL LoD2, nDOM1, DGM1 and DOP20 RGB inform the roof breaks, terrace, paving and planted boundaries. The illustrated fittings, guests and event are fictional. Existing tree envelopes retain their credited sources. Google Maps satellite imagery and Street View were visual cross-checks only. No photographs are bundled. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert) · original illustration CC BY 4.0. |
| Registered rooftop arrays | Eighteen field outlines on six LoD2 buildings were traced from LGL DOP20 at 20 cm per pixel on 2026-12-02 and fitted to the surveyed roof edges. The painted module divisions are illustrative. `data/roof-arrays.json` records the EPSG:25832 extraction windows and JPEG checksums. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [Orthophoto service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Paved surfaces and forecourts | LGL-BW DOP20 colour and colour-infrared orthophotos, accessed 2026-12-02, sampled in 58 one-kilometre cells at 0.5 m and 1 m respectively. The illustrated hardstanding uses visible colour, infrared vegetation, nDOM1 heights and ALKIS/LoD2 building footprints. OSM land uses protect cemeteries, parks and gardens. OSM carriageways separate adjacent driveways. The Rathausplatz, western fire-station apron, drainage strip and the planted island at Bayums are drawn from these sources. | © OpenStreetMap contributors, ODbL 1.0. Datenquelle: LGL-BW (2026), www.lgl-bw.de, dl-de/by-2-0 (verändert). [Colour orthophoto service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) · [Colour-infrared service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_CIR?SERVICE=WMS&REQUEST=GetCapabilities) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Supplementary footprints | LGL Baden-Württemberg, ALKIS Hausumringe, October 2026. Cadastral polygons are matched against LoD2, projected and extruded with estimated heights. ALKIS Hauskoordinaten from 8 October 2026 were used to check reported omissions. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [LGL open-data catalogue](https://opengeodata.lgl-bw.de/) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Track geometry and road marking checks | LGL DOP20 colour orthophotos, accessed 2026-12-01. The Bikepark circuits and main cemetery paths were digitised and generalised from the orthophoto. The palace lawn was checked against the orthophoto for party placement. The Gemeinde documents the park and Friedhof St. Anna. | Same LGL attribution. [Orthophoto service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) · [Bikepark](https://www.kisslegg.de/buerger/freizeit-kultur/ausflugsziele/bikepark) · [Friedhof](https://www.kisslegg.de/buerger/leben-wohnen/friedhof) |
| Elevation and vegetation evidence | LGL DGM1 and nDOM1 position buildings, roads and trees. nDOM1 uses 2025 bDOM imagery in all 41 survey tiles. Height peaks and a DOP20 RGBI vegetation mask help check and supplement the individual-tree data. Simplified woodland crowns use the height peaks within mapped woods. | Same LGL attribution, modified. [Open GeoData portal](https://opengeodata.lgl-bw.de/) |
| Close-up ground relief | LGL DGM025 bare-earth heights from the four 1 km cells in archive `32/565/5292`. The source metadata lists acquisition on 11 March 2017 and revision on 21 March 2023. The atlas derives and illustrates local slope and curvature as illumination over vegetated ground. The pinned source checksum is in `data/dgm025-sources.json`. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [LGL archive](https://opengeodata.lgl-bw.de/data/dgm025/dgm025_32_565_5292_2_bw.zip) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Individual trees outside woodland | Grinblat et al. (HeiGIT and partners), heiDATA release 2.0, September–October 2026. Crown centres, two bounding dimensions and heights were clipped, checked against LGL height and imagery, and illustrated. The original crown polygons are modelled bounding rectangles. Unverified genus predictions do not appear as individual species labels. | [HeiGIT dataset](https://doi.org/10.11588/DATA/MKZPUY) · [Study](https://doi.org/10.1038/s41597-026-08400-y) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (modified) |
| Individual tree observations | `data/tree-anchors.json` records verified tree positions and rejected crown candidates. Sources include LGL DOP20 and nDOM1 from the 9 August 2025 flight over Kißlegg, ATKIS Basis-DLM, verified OpenStreetMap tree points, and LUBW natural monuments. The Schlossallee positions and dimensions use visible crowns and local height peaks. Three [overhanging crowns](docs/rendering.md#trees) use illustrative trunk positions on stream banks inferred from ATKIS channels, DGM1, DGM025 and orthophotos. The foliage hides the roots. | Datenquelle: LGL, dl-de/by-2-0 (verändert) · © OpenStreetMap contributors, ODbL 1.0 · Grundlage: Daten aus dem Umweltinformationssystem (UIS) der LUBW Landesanstalt für Umwelt Baden-Württemberg. [Tree observations](data/tree-anchors.json) · [LUBW terms](https://www.lubw.baden-wuerttemberg.de/en/umweltinformationssystem/nutzungsvereinbarung) |
| Main road classification | Straßendaten: Straßeninformationsbank Baden-Württemberg. Classified road network dated 2026-01-01, clipped to the illustrated region and simplified to local metre coordinates. The atlas matches OSM carriageways to these corridors to illustrate road priority, centre markings and relative traffic. | [State dataset and map](https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg) · [Datenlizenz Deutschland – Namensnennung 2.0](https://www.govdata.de/dl-de/by-2-0) |
| Motor-vehicle traffic volumes | Verkehrsministerium Baden-Württemberg, Straßenverkehrszählung 2024, published via MobiData BW. The atlas matches station positions and annual average daily motor-vehicle and heavy-vehicle counts to road sections, projects coordinates and derives illustrative directional trips. | [Station data](https://mobidata-bw.de/dataset/karte_strassenverkehrszaehlung/resource/5b627d01-7d83-479b-9f14-e87008a9b738) · [Census results](https://mobidata-bw.de/dataset/endergebnisse_strassenverkehrszaehlung) · [Datenlizenz Deutschland – Namensnennung 2.0](https://www.govdata.de/dl-de/by-2-0) |
| Streets, land cover, rail, water, route geometry and place positions | © OpenStreetMap contributors. Town extract retrieved 2026-12-01 and [Geofabrik Tübingen regional extract](https://download.geofabrik.de/europe/germany/baden-wuerttemberg/tuebingen-regbez.html) dated 2026-11-30, filtered and projected to local metres. The redistributable extract and extraction code are included in this repository. | [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [OSM copyright](https://www.openstreetmap.org/copyright) |
| [Street furniture, crossings and parked cars](docs/street-details.md) | The same Geofabrik extract supplies the projected nodes in `data/osm/street-furniture.json` and the ten crossing positions. LGL DOP20 colour imagery checked on 2026-12-26 informs the road paint, roundabouts and distribution of parked vehicles. The original models use illustrative colours, dimensions and headings. | © OpenStreetMap contributors, ODbL 1.0. Datenquelle: LGL-BW (2026), www.lgl-bw.de, dl-de/by-2-0 (verändert). [Orthophoto service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Restaurant directory | Names, cuisine categories, public addresses and individual links from the [Kißlegg App](https://www.kisslegg.app/restaurants), checked 2026-12-01. Positions independently matched to OpenStreetMap business features, street addresses or the matching LGL building. Each restaurant records its position source. | Directory facts used with the project owner's instruction. Live hours, Google Places content, business photos and reviews are not included. |
| Cycling school | The Jugendverkehrsschule gallery informed the figures, high-visibility vests, cones and signals. Pavement boundaries, islands, zebra stripes, lane markings and centre lines were digitised from the LGL DOP20 in EPSG:25832 (565680, 5293610 to 565790, 5293730), accessed 2026-12-01. OSM service roads supply continuity under trees. The riding itinerary and signal timing are illustrative. | LGL, dl-de/by-2-0 (verändert), and © OpenStreetMap contributors, ODbL 1.0. Original illustrations. [LGL DOP20](https://www.lgl-bw.de/Produkte/Geodatendienste/Luftbildprodukte/) · [Verkehrswacht Württembergisches Allgäu](https://www.verkehrswacht-allgaeu.de/angebote-tatigkeiten/radfahrausbildung/) · [School grounds on OpenStreetMap](https://www.openstreetmap.org/way/453363546) |
| Local discoveries | The Gemeinde documents Kino Weiland, the Käseküche and the Rochus custom. The municipality and Allgäu tourism describe the Mariensäule and the Schaupunkt. The catalogue links each story and, where applicable, the coordinate reference. | Original summaries. [Kino Weiland](https://www.kisslegg.de/buerger/freizeit-kultur/kunst-kultur/kleine-kinoreihe) · [Mariensäule](https://www.outdooractive.com/de/poi/allgaeu/mariensaeule-vor-dem-rathaus-in-kisslegg/49995415/) · [Schaupunkt](https://www.outdooractive.com/en/poi/allgaeu/schaupunkt-zeller-see-am-trilogie-rundgang-kisslegg/7200135/) |
| Place descriptions | Original short descriptions informed by the Gemeinde Kißlegg. Each place links to its municipal source in the guide. | The municipality's photographs and page text are hosted by the municipality. |
| Primary school courtyard | The paved courtyard, safety surface, canopy edges and rooftop solar arrays follow the LGL DOP20. The entrance roof heights and a setback in the upper floors were checked against nDOM1. The cream classroom wing, ringed rope tower, painted circles, benches and small trees are illustrated from the [school’s October 2024 reopening photographs](https://www.gwrs-kisslegg.de/schoene-einweihung-des-neu-sanierten-schulhofs-an-der-grundschule-kisslegg/). Dimensions and the figures at play are illustrative. | Same LGL attribution. Original scene artwork is CC BY 4.0. Photographs stay with the school. |
| Realschule and school sports ground | The LGL DOP20 colour image at 20 cm per pixel, checked 2026-12-17, locates the roof arrays, field lines, runways, red surfaces and sand. [Image bounds and checksum](docs/rendering.md#realschule-and-school-sports-ground). LoD2 supplies roof planes and wall edges. OSM identifies pitch surfaces. The [school's aerial photograph](https://rs-kisslegg.de/wp-content/uploads/2025/12/Drohne-scaled.webp) shows the deck and external stairs on the west end of the south wing. The school documents its [sports facilities](https://rs-kisslegg.de/faecher/) and [summer tournament](https://rs-kisslegg.de/spannung-und-teamgeist-das-smv-sommerturnier-2024/). The window bands, court markings, equipment, people and events are illustrations. No photographs are distributed. | Datenquelle: LGL-BW, www.lgl-bw.de, dl-de/by-2-0 (verändert) · © OpenStreetMap contributors, ODbL 1.0 · Original artwork CC BY 4.0 · [DOP20 service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) |
| Albert-Schweitzer-Schule | The [school](https://www.ass-kisslegg.schule/unsere-einrichtung.html) identifies the site at Gebrazhofer Straße 29. Its [entrance photo](https://www.ass-kisslegg.schule/unsere-einrichtung/schule/leitung.html) informs the pale fascia, name and red frames. DOP20 and LoD2 supply the roof layout, skylight positions, garden and footprint. [Reference and interpretation](docs/rendering.md#albert-schweitzer-schule). No photographs are distributed. | Datenquelle: LGL-BW, www.lgl-bw.de, dl-de/by-2-0 (verändert) · Original artwork CC BY 4.0 · [DOP20 service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) |
| Moor mist | Original procedural artwork derived from the credited LGL terrain and buildings, OSM water and settlement data and projected traffic paths. The older OpenAI ImageGen studies in `data/cloud-*.webp` are retained as source history. | Isometric Kißlegg contributors · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · map data credits as above |
| Fonts and icons | DM Sans and DM Serif Text, served locally through Fontsource. Lucide icons. Leaflet map interactions. | [Font licences](https://openfontlicense.org/) · [Lucide licence](https://lucide.dev/license) · [Leaflet licence](https://github.com/Leaflet/Leaflet/blob/main/LICENSE) |
| Link preview and site icons | `public/map/brand/share.jpg` is a 1200 × 630 screenshot of the exported town centre without interface elements, taken and scaled by `scripts/brand.mjs`. The same script rasterises the project emblem `public/map/brand/icon.svg` into the PNG icons and `public/favicon.ico`. | Isometric Kißlegg contributors · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · map data credits as above |

The regional geometry packs in `public/map/regional-geometry/` combine clipped
OSM and state road paths with projected LGL building meshes, terrain samples
and illustrated tree models placed from the reconciled crown and height observations. The inspection
tiles in `public/map/inspection/` and `public/map/inspection-region/` render
those sources and the detailed town survey in the atlas camera. The artwork in `public/map/network-tracks/` follows the regional OSM railways and road bridges, with surveyed terrain, buildings and crowns determining visibility. Rails, sleepers and ballast use the illustrated station materials. The source
licences and modification notices in the table above apply to these formats.

The MIT licence covers this project's code. The OSM-derived settlement names and locations in `data/osm/settlements.json`, the database in
`data/osm/centre.json` and `data/osm/region.json.gz`, the street-aligned courtyard geometry in `data/hardstanding.json.gz`, the OSM-derived venue positions and driving and walking paths in `public/map/road-life/*.pack`, `public/map/traffic.bin`, `public/map/walkers.bin`, the cycling lesson in `public/map/cycling-school.bin` and the walking-way selections in `data/walks.json`
as well as the derived regional train routes, station approaches and platform positions in `src/data/railway.json`, `public/map/station/` and `src/data/station.json` are available under ODbL 1.0. The terrain survey remains available under its
source licence. For the project's original artwork in the exported tiles,
mist, thumbnails, train, car, mixer and pedestrian artwork, cycling lesson, mallards and wakes, party guests, schoolyard figures, decorations and screenshots, the contributors grant
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain the map-data
credits alongside any published copy. For a screenshot or print, credit
“Isometric Kißlegg contributors · © OpenStreetMap contributors · Datenquelle:
LGL-BW (2026), www.lgl-bw.de, dl-de/by-2-0 (verändert) · Datengrundlage: MLR (2026), Datenlizenz Deutschland – Namensnennung – Version 2.0, https://mlr.baden-wuerttemberg.de (verändert) · Straßendaten: Straßeninformationsbank Baden-Württemberg (verändert) ·
Baumkronen: Grinblat et al., HeiGIT, CC BY 4.0 (verändert) · Grundlage: Daten aus dem Umweltinformationssystem (UIS) der LUBW Landesanstalt für Umwelt Baden-Württemberg”.

Isometric Kißlegg is an independent project inspired by
[Isometric World](https://github.com/krasun/isometricworld) and its Stuttgart
map. The renderer and web application in this repository were written for
Kißlegg.

The train illustrations use the [Arverio Bayern FLIRT press photograph](https://www.arverio-by.de/unternehmen/presse) and [DB InfraGO’s Kißlegg station photograph on page 9](https://bauprojekte.deutschebahn.com/media/projects/13759/docs/PR_abs48_deutschlandtakt_kisslegg_bf_20240911.pdf#page=9) as visual references. The three illustrated station stops use the OSM stop positions for [track 1](https://www.openstreetmap.org/node/5538865683), [track 2](https://www.openstreetmap.org/node/5538865682) and [track 3](https://www.openstreetmap.org/node/6187747980).

### Sightseeing flight and lake life

The red biplane, pilot, route, shoals, surface rings and splashes are
original illustrations by the Isometric Kißlegg contributors (CC BY 4.0).
The flight and fish are fictional. The flight follows an authored curve
over the existing atlas, and the ripples use colours from the rendered
shoreline. The guide images for `rundflug` and `silberschwarm` are crops of
the atlas and carry its map-data credits above.

The balloon, stork emblem, passengers, goose, duck, flower, flight path,
fish wakes and the additional schoolyard, nest and pasture animation are
original work by the Isometric Kißlegg contributors (CC BY 4.0).
The reactions, balloon ride and cattle on the meadow near Burg are
fictional. The cattle reuse the project's Oberriedgarten illustrations.
The `ballonfahrt`, `gans-schoen-verliebt` and `zugweide` previews use the
same underlying atlas and map-data credits.

### Train dimensions

The original rolling stock illustrations use these dimensional references.

- [DB Class 605](https://www.deutschebahn.com/en/Digitalization/The-fastest-lab-on-rails-6935126) and [ICE TD technical tables, p. 10](https://s3.eu-central-1.amazonaws.com/coverpubl-gnb/208/07202/SP/9783968072029.pdf#page=10) for the four-car 106.70 m train. The illustrated stop is fictional.
- [Baden-Württemberg E-Netz Allgäu fleet](https://vm.baden-wuerttemberg.de/de/mobilitaet-verkehr/bahn-und-bus/oepnv-angebot-fuer-reisende/bahnnetze-in-baden-wuerttemberg/netz-46-e-netz-allgaeu) and [Arverio technical data](https://www.arverio-by.de/fileadmin/user_upload/Arverio_Bayern/download/Go-Ahead-Bayern_Newsletter_0321_web.pdf#page=2) for the four-section 74.70 m FLIRT. The individual sections are estimated from the 16.10 m difference between the [three-, four- and five-section versions](https://vm.baden-wuerttemberg.de/de/mobilitaet-verkehr/bahn-und-bus/oepnv-angebot-fuer-reisende/unsere-zuege/stadler-flirt).
- [NEB Regio-Shuttle RS1 specifications](https://www.neb.de/unternehmen/fahrzeuge/regio-shuttle-rs1/) for the two 25.50 m railcars in the illustrated bodo service.

### Wallmusried sailplanes

The FSG Wangen-Kißlegg club photographs informed the liveries, registrations and silhouettes of the [ASK 13](https://fsg-wangen.de/flugzeugpark/ask-13/), [DG 300](https://fsg-wangen.de/flugzeugpark/dg-300/) and [Twin Astir II Acro](https://fsg-wangen.de/flugzeugpark/twin-astir-ii-acro/). The atlas ships original illustrated meshes. The club's [approach sketch](https://fsg-wangen.de/anflug/) places the winch launch on 30 and shows the approach to 25 crossing the railway from the east. The mown strip and landing axis use the LGL DOP20, regional terrain and [OSM runway way 865115894](https://www.openstreetmap.org/way/865115894) under the geodata licences above. The northern circuit, timing and ground retrieve are illustrative.

The meshes use the published length, wingspan and height of each type. The DG 300 also uses the published fuselage width and height and main tyre diameter. [Schleicher ASK 13 technical data](https://www.alexander-schleicher.de/en/flugzeuge/ask-13/) · [Glaser-Dirks DG 300 flight manual, pp. 3–4](https://aeroclubnimbus.aero/wp-content/uploads/2022/03/DG300_Elan_FM_mit_TM359_24.pdf#page=6) · [Grob Twin II Acro aerobatic flight manual, p. 3](https://streckenflug.at/download/handbuch_twin_kunstflug.pdf#page=3)

### Rinninger concrete works

The Kißlegg works supplies ready-mixed concrete and precast elements. Rinninger’s product range includes reinforced pipes and shaft systems. The operator dates its nearly 40 m central mixing tower to 2014. The aggregate bin, bucket elevator, six binder silos and loading bay were illustrated from the operator's works photograph and the equipment manufacturer's account of delivery to truck mixers and the bucket conveyor. LGL DOP20, nDOM1 and LoD2 locate the tower at the west end of its production hall and the two yard accesses on Stolzenseeweg. The stock layout, workers' rounds and vehicle movements are illustrative. [Rinninger company history and works photograph](https://www.rinninger.de/unternehmen/) · [Liebherr Betomat IV-515 at Rinninger](https://www.liebherr.com/de-de/n/hans-rinninger-sohn-gmbh-co-kg-nimmt-neuen-liebherr-mischturm-zur-betonwaren-herstellung-in-betrieb-23144-3704916)

The street-facing administration building follows LGL LoD2 building 889764393. The wood cladding, glazing, blind bands, white portal and roof sign are illustrated from a user-supplied photograph. [Rinninger's office and tower photographs](docs/venue-research.md#entrances-and-lettering) distinguish the red lettering above the office from the single dark name curving around the mixing tower. Dimensions and letterforms are approximate.

### Gartenstraße and the eastern solar park

The 17 December 2026 revision uses local observations and contributor-supplied
aerial views to interpret the duplex, adjacent garages, asphalt court, sheep
pasture and three groups of solar tables. The housing geometry uses the LGL
LoD2 and ALKIS footprints and DOP20 cell 565-5293. The approach, farm, lone
tree and forest edge match LGL DOP20 cell 567-5292, which predates the solar
park. The service lanes meet the OSM approach on the regional terrain.
Google Maps satellite views were consulted for a visual cross-check. Their
acquisition dates were unavailable. Building finishes, hedges, panel counts
and equipment are estimates. The lamb’s jump and mower gag are original fiction.
No imagery is distributed.
© OpenStreetMap contributors · Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0

### Skatepark and Zaisenhofen vehicle rows

The 17 December 2026 revision uses LGL DOP20 cells 566-5292 and 566-5291
for the skatepark layout on Gebrazhofer Straße, the rows of cars along
Wangener Straße and the photovoltaic groups on the western hall.
Google Maps satellite views served as a visual cross-check. The imagery
dates were unavailable. Ramp profiles, railings, vehicle types, colours,
occupancy and module divisions are illustrative. The skateboarder and
terrier are original fiction. No aerial photographs are distributed.
© OpenStreetMap contributors · Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0

### Service yards, side streets and farm sites

The [yard outlines and ground paint](docs/ground-checks.md), [freight and
containers](docs/zaisenhofen-yards.md), [turning heads and islands](docs/side-streets.md),
[field tracks](docs/field-tracks.md), [roof and tree boundaries](docs/roof-trees.md)
and [round farm structures](docs/farm-basins.md)
use LGL DOP20 colour and colour-infrared surveys, DGM1, nDOM1, LoD2
and ALKIS building outlines. The dated OpenStreetMap extract identifies
roads, junctions, the helipad and site boundaries. The OSM-derived way
selections and positions in `data/zaisenhofen-ground.json`,
`data/side-streets.json` and `data/field-tracks.json` are available under
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
Datenquelle: LGL-BW (2026), www.lgl-bw.de,
[dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) (verändert).

Apple Maps and Google Maps satellite views served as visual checks.
The linked operators' photographs show types of equipment. Vehicle
details, supports, cargo and finishes are original illustrations under
CC BY 4.0. No commercial imagery or photographs are distributed.

### Supermarket forecourts

The store names and services were checked on the branch pages on 2 December 2026.
Feneberg lists a bakery and rapid charging. The [forecourt photo and LGL DOP20](docs/venue-research.md#feneberg)
locate the charging cabinet on the west row. The Federal Network Agency
register identifies the installation. The Siemensstraße branch is ALDI SÜD.
The 17 December 2026 revision follows the operator’s current address at Erlenweg 1.
Local information identifies the vacant former market across Erlenweg and
confirms Netto on the east side of the lot. The contributor’s aerial view
guides the new north and south buildings and their roof arrays. Local
observations identify the EDEKA drinks market opposite Rossmann and the
noise barrier at the Buchenweg end of the parking aisle. The drinks market
uses LGL LoD2 buildings 2745398742 and 26209918. The LGL
photograph shows construction. The [operator's photographs and local
reporting](docs/venue-research.md#entrances-and-lettering) establish the sides
of the entrances, including EDEKA Hammer's bakery recess and the separate
drinks market. Heights, glazing and offsets are estimates.
[Feneberg](https://www.feneberg.de/maerkte-service/markt/feneberg-kisslegg/) · [Netto](https://www.netto-online.de/filialen/kisslegg/erlenweg-3/7949) · [ALDI SÜD](https://www.aldi-sued.de/filialen/l/kisslegg/siemensstrasse-5/bl91) · [EDEKA Hammer, Erlenweg 1](https://www.edeka.de/maerkte/035375/)

The 14 December 2026 revision uses [local photographs of Netto and Feneberg](https://diebildschirmzeitung.de/kisslegg/grosser-zuspruch-bei-der-eroeffnung-der-neuen-rossmann-filiale-255516/)
for the yellow entrance, shutters and four south window bays at Netto and
the six-row green and yellow pattern on Feneberg’s dark cladding. The
[municipal photographs, pp. 52–53](https://www.kisslegg.de/fileadmin/Dateien/Website/Dateien/Gemeindeinfo-Wirtschaft/Gemeindeentwicklung/1._%C3%84nderung_Erlenweg_-_Textteil.pdf#page=52)
show an earlier red finish at Netto. The [ALDI exterior photographed by Michael Haas in March 2022](https://www.google.com/maps/place/ALDI+S%C3%9CD/@47.7731153,9.8910158,3a,75y,90t/data=!3m5!1e2!3m3!1sCIHM0ogKEICAgICWse3gxwE!2e10!3e12)
locates the glass doors at the east end of the arcade under a light ribbed gable.
The [regional retail atlas, pp. 191–192](https://www.rvbo.de/media/1495de34-eb7c-4e60-b50a-397a4b32fa9d/hhrMtw/RVBO/PDF/06_Konzepte/Regionales%20Einzelhandelskonzept/Endfassung_RVBO_Regionalatlas_internet_557.pdf#page=196)
shows the former EDEKA footprint. Its visible west wall finish is unconfirmed.

The illustrated roof fields, fittings, aisles and parking rows use LGL LoD2
and DOP20 (including the [ALDI west slope](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=IMAGES_DOP_20_RGB&STYLES=&SRS=EPSG:25832&WIDTH=600&HEIGHT=900&FORMAT=image/jpeg&BBOX=566720,5291410,566780,5291500))
and the town and regional OSM extracts. Individual panes, panel divisions,
roof fitting types, occupancy and journeys are illustrative. No retailer
photography, signage or logo artwork is included. The OSM-derived shopping routes are available under ODbL 1.0.
© OpenStreetMap contributors · Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0
(verändert). Original scene artwork is CC BY 4.0.

### Venue activities and driving tours

The Hotel Sonnenstrahl garden scene draws on the municipality's [venue description](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/wirtschaft-handel/tagungslocation) and the [Ulm yoga programme](https://www.vh-ulm.de/fileadmin/content/programm/2026/vhUlm-Programmheft-Fruejahr-Sommer-2026.pdf#page=62). The [municipal Strandbad guide](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/strandbad-obersee) identifies the swimming area, kiosk and car park. Basin positions, foreground objects, parking approaches and public streets use the LGL and OpenStreetMap editions credited above. The Schlosspark playground uses the coordinates supplied by the contributor (47.7907058 N, 9.8836633 E).

The [Kißlegg directory](https://www.kisslegg.app/restaurants/salvatore) identifies Da Salvatore at Steinbeisstraße 7/1. The LGL house-coordinate service identifies the hall at 7/1, and its DOP20 terrace is the reference for the loading spot. The contributor identified the delivery car as a white Fiat Punto. See the [venue research notes](docs/venue-research.md) for aerial crop bounds, image checksums, the restaurant’s Pizzataxi advertisement and the other operator references. The two delivery stops in Kißlegg, purchase, other vehicle colours, poses, equipment, visitor parking and timing are original illustrations. No third-party photos or map imagery are redistributed in these activities.

The playground remodel uses the [2018 Schlosspark visitor photograph](https://spielplatznet.de/spielplatz/31369/Ki%C3%9Flegg/Im%20Schlo%C3%9Fpark) as a visual reference. The wooden towers and metal tube are original procedural geometry. Additional illustrated shopping journeys use the credited OSM street network and survey data.

### Gartenstraße and Blumenstraße

The neighbourhood uses the LGL LoD2 residential building footprints, terrain and foreground survey credited above. Street names and routes use the credited OpenStreetMap extracts. The garden-site generator excludes surveyed buildings and mapped transport and water features. It uses the credited near-infrared vegetation, low canopy-height observations and courtyard polygons to distinguish planting, play and sweeping sites. The households, garden activities, car liveries, visits, parking choices and timetables are fictional. The original miniature artwork is available under CC BY 4.0. OSM-derived road geometry retains ODbL 1.0 and LGL-derived positions retain the LGL attribution and modification notice above.

### Outdoor encounters

The [press conference](docs/waterside-scenes.md#the-press-conference-at-the-neues-schloss)
is satire inspired by [local reporting on beavers near Kißlegg](https://diebildschirmzeitung.de/kisslegg/sorgen-wegen-biberaktivitaeten-am-bahndamm-nach-aulendorf-haben-sogar-bruessel-erreicht-257648/).
The mayor is a pixel caricature of Dieter Krattenmacher based on the
portrait supplied by the contributor. The photograph is not distributed.
The scene, van, props and animation are original (CC BY 4.0). The paper's
name appears in plain lettering.
The [concept illustration](docs/biberproblem.webp) was generated with OpenAI using the illustrated
atlas lawn and the [municipality's portrait of Dieter Krattenmacher](https://www.kisslegg.de/buerger/rathaus-service/rathaus/buergermeister)
as references. The crest is a simplified interpretation of the
[description in LEO-BW](https://www.leo-bw.de/de/web/guest/detail-gis/-/Detail/details/ORT/labw_ortslexikon/19597/Ki%C3%9Flegg).
The newspaper did not publish the fictional announcement or cartoon.

The [Cornell Lab mallard measurements](https://www.allaboutbirds.org/guide/Mallard/id)
guide the revised Schlosspark birds (about 62 cm long). The
[AKC dachshund profile](https://www.akc.org/dog-breeds/dachshund/) and
The Wildlife Trusts' accounts of the [common frog](https://www.wildlifetrusts.org/wildlife-explorer/amphibians/common-frog)
and [mole](https://www.wildlifetrusts.org/wildlife-explorer/mammals/mole)
provide size comparisons. The drawings are original. The crowned frog, postal
moles and inflatable snail remain enlarged so their gestures read at zoom 6.

The dog catching a flying disc, the children's football game and the lakeside coffee break are fictional. The original miniature artwork in `scripts/map/encounters.py` and `public/map/encounters` uses the atlas garden painter and is available under CC BY 4.0. The lawn, pitch and lakeshore locations use the credited OpenStreetMap extracts (ODbL 1.0). The football game uses [grass pitch 376216305](https://www.openstreetmap.org/way/376216305), identified by its soccer tag in the pinned Geofabrik extract. The atlas places the game and picnic using the credited LGL DOP20 colour-infrared imagery. The dog scene uses the [dog school address in Burg](https://www.dogelements.info/kontakt/kontakdaten/) and its [training ground description](https://www.dogelements.info/meine-hundeschule/neu-dogelements-bewegt/). An LGL DOP20 colour crop locates the grass east of Burg 2 (EPSG:25832 bounds 564590,5293930,564800,5294120 at 1050 × 950 pixels, SHA-256 `b0c0e17c3f0f69849842b16cb0601e925478b4821e5437f72e37c951a0b7539c`). The disc game is an illustration. The operator does not document that specific activity in these sources. Their projection and visibility use the modified LGL terrain and foreground survey credited above (dl-de/by-2-0).

#### Six local stories

The original art in `scripts/map/{stork,market,lakeside,meadow,pasture,wedding}_scene.py`
and the resulting encounter sheets and guide illustrations are available under
CC BY 4.0. The characters, gestures, dialogue implied by the titles, equipment
details and timing are fictional. No source photographs appear in the sprites.
The sources below establish the settings.

- **Neues Schloss.** [Die Störche Oberschwabens](https://www.stoerche-oberschwaben.de/kisslegg.html)
  documents breeding at the palace, including two young in 2018. The illustrated
  nest is on the west ridge junction of the LGL LoD2 roof at 566040.705,
  5293177.871, 670.978 m. The historical account does not pinpoint the nest
  or establish present occupancy.
- **Rathausplatz.** The [municipal market guide](https://www.kisslegg.de/gaeste/erleben-entdecken/kisslegger-marktleben)
  confirms the Saturday food market. The apple and flower stalls fit inside
  both the OSM marketplace and the DOP20-derived forecourt. The stand layout
  and selection of goods are illustrative.
- **Obersee.** The [municipal Strandbad leaflet, p. 2](https://www.kisslegg.de/fileadmin/Dateien/Website/Dateien/Brosch%C3%BCren_und_Prospekte/rz_strandbadflyer_2019_web.pdf#page=2)
  lists the 1 m and 3 m diving boards and a separate raft. The scene uses the
  southern platform with the projecting board near 565773, 5294147.
- **St. Anna.** The [municipal recreation guide](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/familienfreizeitgelaende)
  describes the play lawn. The handstand uses a grassy opening within
  [OSM playground 202514794](https://www.openstreetmap.org/way/202514794).
- **Oberriedgarten.** [OSM way 1222562119](https://www.openstreetmap.org/way/1222562119)
  is tagged as pasture in the pinned Geofabrik extract. The orthophoto
  shows open grass. The cow, calf and blue tit are imagined.
- **Bärenweiler.** [Heimat Bärenweiler](https://heimat-baerenweiler.de/dein-veranstaltungsort/heiraten)
  describes garden weddings and outdoor photography. The scene uses the
  grass between the former hospital building and the path. The arch and
  exact photography spot are artistic choices.

The artists used LGL-BW DOP20 RGB for manual placement and clearance checks
on 11 December 2026. Bounds are EPSG:25832 at 20 cm per pixel, from
`WMS_LGL-BW_ATKIS_DOP_20_C`, layer `IMAGES_DOP_20_RGB`. The LGL and
OpenStreetMap licences and modifications above apply.

| Site | WMS bounding box | SHA-256 of JPEG |
| --- | --- | --- |
| Neues Schloss | 565990,5293110,566130,5293220 | `01cd47f6083d0da33c65692f92acf42fe61aaf2c3ad6e3db74fdfc249edf90a6` |
| Rathausplatz | 565970,5293150,566040,5293210 | `5ead37f54d14a2a44f94a1a286927660d678bea9a80813c05aed7a0d372c1fdf` |
| Obersee | 565692,5294048,565902,5294208 | `e3e47ac2e36526b5f522fba712748c5095405c3f02e0951a78507fafd46ab6ea` |
| St. Anna | 565250,5293300,565400,5293455 | `cc1f545f472e4141f1cc5e446e166b6277820da0d5a045d3fa69ee0d19f88a4f` |
| Oberriedgarten | 563628,5292555,563848,5292715 | `c5562ec968b79a1fa97b36760ab08ce432fad857bd92869b7eaba73e94bb19a8` |
| Bärenweiler | 564870,5291580,565070,5291770 | `a4dc8782dce6f329dd901a514b312d6957cd86573984888feba49fbea1089264` |

### Twelve more local stories

The miniature artwork in `scripts/map/{town,village,farm,waterside}_scenes.py`,
the three sheets per story and their guide previews are original CC BY 4.0
illustrations. All people, animals, events within the scenes and temporary
props are fictional. The positions combine the credited OpenStreetMap extracts
(ODbL 1.0) with LGL-BW terrain, foreground and DOP20 imagery (dl-de/by-2-0).
The artist selected open surfaces, projected the sites and masked foreground
objects. No aerial images are embedded in these sprites.

The [village](docs/village-scenes.md), [farm](docs/farm-scenes.md) and
[waterside](docs/waterside-scenes.md) notes give site evidence, image bounds
and checksums for nine scenes. The remaining three use the following evidence.

- **Da bist du ja!** [DB](https://db.info/kisslegg) and the [station plan](docs/place-context.md)
  establish the passenger setting. The family stands on the asphalt approach
  east of the building, near the Bahnhofstraße crossing. The yard beside
  them is mapped as a beer garden in the credited
  OpenStreetMap extract. The local correction replaces its seating with
  fictional travellers, luggage and a dog. The platform is clear.
- **Einmal um den Bären, bitte!** The [Verkehrs- und Gewerbeverein](https://vgv-kisslegg.de/service)
  places the children's flea market in the Schlosspark. The blanket occupies
  grass beside the duck pond on the Parkfest side, at local (58.68, 298.94). Individual
  stalls, traders, customers, goods and the cake table around it are imaginary.
- **Den hält doch keiner!** [SG Kißlegg](https://sg-kisslegg-de.jimdofree.com/der-verein/sportheim-sgk/)
  gives Rötenbacher Straße 20 as its clubhouse address. The eastern grass
  pitch has visible football goals at the short ends in the orthophoto. The
  atlas draws both, with authored chalk lines and mowing stripes inside the
  mapped outline. The children do not represent club members.

Surveyed on 11 December 2026 using the same DOP20 RGB layer, CRS and resolution
as the preceding table. Local metres are offsets from (566000, 5293000).

| Site | Local metres | WMS bounding box | SHA-256 of JPEG |
| --- | --- | --- | --- |
| Bahnhof | 65.5, 705.5 | 565965,5293660,566095,5293770 | `a9afdc45d42efeb195425dc8ff90b037bce938924dc519fec2dd4fb2fd7b7c00` |
| Schlosspark (original site) | 100, 492 | 566010,5293395,566165,5293535 | `de06a1a809a2f71e75bff322b9138318db3d5d282e3795720251a27fc8f098db` |
| Rötenbacher Straße | −661, 905 | 565292,5293816,565386,5293936 | `c21e7db95bcd031751de6120d78ca10e4745b604ebd78a821401a9aa2f39f331` |

### Road and rail schedules

Closed road itineraries, off-map rail extensions and the level-crossing positions use the pinned OpenStreetMap extracts credited above. The level-crossing extract stores OSM node IDs, projected local coordinates and distances along the survey track. Projection and clipping use the credited modified LGL elevation data. Routes, formation timetables, road volumes and closure windows are fictional. [Level-crossing extract](data/osm/rail-crossings.json)

### Weather, barriers and geese

The cloud-shadow texture is procedural noise from `scripts/map/cloud_shadows.py`
and uses no external source. Barrier positions, road bearings and carriageway
widths in `src/data/level-crossings.json` derive from the credited OSM
extracts (© OpenStreetMap contributors, ODbL 1.0). Closure times follow the
fictional train timetable. The half barriers, warning lamps and St Andrew's
crosses are generic drawings, not surveyed installations: the real crossings
may be equipped differently. The greylag skeins, their routes and timing are
fictional. Original barrier and goose artwork is CC BY 4.0.

### Households and wildlife across the atlas

The atlas-wide household inventory uses the residential functions and ground footprints in the pinned LGL LoD2 survey. Projected roofs, crowns and terrain govern foreground clearance. Nearest place names, roads, public and commercial grounds and habitat polygons come from the OpenStreetMap extracts credited above. The facility supplement extracts and projects tagged venues from the same SHA-pinned Geofabrik edition. Household siting also uses the credited DOP20 near-infrared vegetation, surface heights and hardstanding. Venue anchors were fitted against the surveyed footprints and orthophotos. The station, club, care operators and municipality document the uses of the four illustrated facilities. [Local primary sources and placement notes](docs/place-context.md) The illustrated activities and animal encounters are fictional. They describe neither actual occupants nor observed wildlife. Original illustrations are CC BY 4.0. OSM-derived data retains ODbL 1.0; LGL-derived positions retain the source and modification notices above. [ALKIS building function catalogue](https://registry.gdi-de.org/codelist/de.adv-online.gid/AX_Gebaeudefunktion)

Size references for the original animal drawings include the [European hare](https://www.wildtierportal-bw.de/de/frontend/product/detail?productId=1),
[red fox](https://www.donauauen.at/wissen/natur-wissenschaft/fauna/rotfuchs-vulpes-vulpes),
[great crested grebe](https://www.nabu.de/natur-und-artenwissen/voegel/vogelportraets/haubentaucher),
[robin](https://www.nabu.de/natur-und-artenwissen/voegel/vogelportraets/rotkehlchen)
and the wingspan of a large [swallowtail](https://ansbach.bund-naturschutz.de/themen/arten-und-biotopschutz/insekten/der-schwalbenschwanz).

### Castle architecture and reed beds

The castle illustrations use the LGL LoD2, DGM1, nDOM1 and DOP20 products
credited above. The former two-plane roof of Altes Schloss is replaced by a
model of the stepped main house, wings and towers. Neues Schloss has
illustrated three-storey façades and roof ornaments. The [old castle
study](docs/old-castle.md) and [palace observations](docs/geodata-research.md#neues-schloss)
identify the municipality, Landesarchiv Baden-Württemberg, Göttingen Academy
and photographic references. No reference photographs are distributed.
Original artwork is available under CC BY 4.0.

The [reed survey](data/reed-survey.json) contains clipped, simplified
`Röhricht, Schilf` polygons from the [ATKIS Basis-DLM WFS](https://owsproxy.lgl-bw.de/owsproxy/wfs/WFS_LGL-BW_ATKIS_Basis-DLM?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetCapabilities),
vegetation layer `nora:v_vegetationsflaeche`, retrieved 11 December 2026.
The painter uses LGL DOP20 RGBI vegetation to exclude open areas and uses
the credited OSM water polygons for shoreline tints, clipping the ATKIS
axes and wildlife settings. Reed tufts, reflections and colours are
illustrative. No bathymetry is included. Datenquelle: LGL-BW (2026),
www.lgl-bw.de, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0)
(verändert). © OpenStreetMap contributors, ODbL 1.0.

### Homes, gardens and fields

The [façade painter](docs/facades.md) uses building functions and wall dimensions
from the credited CityGML data. At garages and agricultural service buildings
the [gate register](data/gate-approaches.json) combines DGM1, LoD2, the
ALKIS supplement, OSM parking areas and streets and the DOP20 and nDOM1 derivatives in the
[hardstanding](data/hardstanding.json.gz) and [hedge](data/garden-borders.json.gz)
surveys. A [gate inferred from an approach](docs/facades.md#entrances-and-signs)
remains an illustration.
The [roof inserts](docs/roof-observations.md)
simplify contrasts on DOP20 imagery. The [low hedges](docs/garden-borders.md)
combine DOP20 RGBI and nDOM1. Windows, doors, materials, individual leaves
and roof fittings are original illustrations. The OSM and LGL credits above
apply to the placement and clearance checks.

The [garden cover](data/garden-cover.json.gz) combines LGL DOP20 colour
samples, RGBI vegetation, nDOM1 and roof outlines with the OSM exclusions
above. The [roof field register](data/roof-inlays.json) records contrasts
observed in LGL DOP20 RGB at 20 cm per pixel on 26 December 2026.
The [roof fittings](data/roof-fixtures.json) use 31 further crops of that
service and the pinned LGL LoD2 roof planes. Centres and simplified outlines
follow visible contrasts. Heights, glazing, trim and gable openings are
illustrative. See the [survey and scale notes](docs/roof-observations.md#small-roof-fittings).
The [landscape detail](docs/landscape-detail.md) includes simplified
planting, pond edges, parking rows, yards and field variations. Riding
grounds and sports markings use the OSM pitch outlines and DOP20 checks.
The graded paths use the November regional OSM extract, including 52
matching ways in the town extract. Colours, panel divisions, individual
plant forms and painted markings are illustrations. Datenquelle: LGL-BW
(2026), www.lgl-bw.de, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0)
(verändert). © OpenStreetMap contributors, ODbL 1.0.

The [nursery register](data/osm/nurseries.json) uses three plant nursery
boundaries from the November regional OSM extract. © OpenStreetMap
contributors, ODbL 1.0. The [planting rows and growing tunnel](docs/nurseries.md)
combine LGL DOP20 RGB imagery reviewed on 26 December 2026 with nDOM1
and the existing terrain, canopy and building survey. Colours, species,
individual crowns, bed widths, hoops and doors are illustrative.
Datenquelle: LGL-BW (2026), www.lgl-bw.de,
[dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) (verändert).

The [farm register](data/osm/farm-bays.json) uses the November regional OSM
extract for silo locations, axes and the riding arena. © OpenStreetMap
contributors, ODbL 1.0. The [illustrations](docs/farm-bays.md) use 23
LGL DOP20 RGB crops checked on 26 December 2026, plus LoD2, DGM1 and
nDOM1. The lane extents, loading areas and arrangement of covered and open
areas follow visible features. Wall heights, sheet profiles, ties, bale counts, poles
and colours are approximate. Datenquelle: LGL-BW (2026), www.lgl-bw.de,
[dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) (verändert).

The [countryside extract](data/countryside.json.gz) includes simplified
boundaries from [FIONA 2022](https://metadaten.geoportal-bw.de/geonetwork/srv/api/records/7c1ae842-c92a-45d3-8fee-6bf6c7d58485),
WFS layer `lw:v_fiona_flaecheninformation`, clipped and filtered with
LGL DOP20 vegetation and colour samples. The [field patterns](docs/countryside.md#mowing-patterns-and-taller-vegetation)
combine DOP20 colour, RGBI vegetation and LGL nDOM1 heights. The garden
cover uses these fields to distinguish tall vegetation from woodland.
Datengrundlage: MLR (2026),
[Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0),
[https://mlr.baden-wuerttemberg.de](https://mlr.baden-wuerttemberg.de) (verändert).

The extract also contains selected above-ground axes from the ATKIS
Basis-DLM WFS, `nora:v_gewaesserlinie`, and the endpoints of buried sections.
[Watercourse selection](docs/countryside.md) uses the LGL DGM1 and OSM
water polygons. The [Lautersee vegetation limit](data/lautersee-bank.json)
was traced from LGL DOP20. Both WFS layers and the local WMS crop were
checked on 11 December 2026. Datenquelle: LGL-BW (2026), www.lgl-bw.de,
[dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) (verändert).
© OpenStreetMap contributors, ODbL 1.0.

### Fictional countryside scenes

The [woodland dinosaur models](scripts/map/dinosaurs.py), forest-floor
details and resulting artwork are original illustrations under CC BY 4.0.
The scene uses the credited OSM forest outline and modified LGL terrain
and tree survey for positioning and foreground masks. The animal colours
and grouping are fictional. Scale references for the original meshes are
the [Museum für Naturkunde Berlin's Giraffatitan](https://www.museumfuernaturkunde.berlin/forschung/projekte/forschung-und-verantwortung/)
and the [Field Museum's SUE](https://www.fieldmuseum.org/blog/how-well-do-you-know-sue).

The [western sites](docs/moor-scenes.md), [northern sites](docs/forest-scenes.md),
[eastern sites](docs/cosmic-scenes.md) and [southern sites](docs/countryside.md#tall-tales)
use the OSM, LGL terrain, survey and orthophoto sources credited above.
The [municipality](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/erlebnispfad-burgermoos)
documents peat extraction and the former railway at Burgermoos. The
[illustrated peat workings](scripts/map/peat_workings.py) use the regional
tree survey for masking and shade. The [Frankfurter Feldbahnmuseum](https://www.feldbahn-ffm.de/wagen-561/)
provided reference dimensions for a historical peat wagon.
The cut faces, shed, track alignment, cart,
characters, animals, events and props are fictional. All original illustrations
are CC BY 4.0.

### Scene dressing

The [ground layers and companion cells](docs/scene-dressing.md) around the
story scenes are original illustrations under CC BY 4.0. The settings are
the surveyed sites of the stories, credited above. Everything added to them
is imagined: at Hagwies the crop circle, the scorch marks and the four
cows. On the Rathausplatz the bread, cheese, vegetable, honey, sausage,
herb and hat stalls, their traders and customers, the accordion player and
the gear on the paving are invented. The municipal market guide cited for
the story confirms only that a Saturday food market is held there. No
trader, stand layout or product range is documented. At Unterhorgen the
paddock fence, the bath, the Haflinger and the two onlookers are invented,
at Oberriedgarten the water tank, the two cows and the second calf, and at
Wallmusried the tractor, the baler, the swaths, the farmer and his dog. No
paddock, herd or harvest is surveyed at these sites: OSM maps all three as
meadow. At the Rötenbacher
Straße pitch the squad on the bench and in the waiting line, the coach and
their kit are invented, as are the onlookers, the dog and the bicycles at
the Bolzplatz Am Sonnenbühl. At Bärenweiler the guests, the bar table, the
decorated car and the toddler are imagined. No real wedding, vehicle or
guest is shown. The Dolomiti and Linde locations follow local
guidance. The terrace, bar guests, furniture and pigeons are illustrative.
The dressing uses the same OSM, LGL terrain and survey sources as
its story for positioning and foreground masks, and the walker poses of the
atlas to keep clear of their routes. No further source was added.

### Walking parties and the Burgermoos trail

The [hiking scenes](docs/moor-scenes.md#the-burgermoos-nature-trail) use
© OpenStreetMap contributors (ODbL 1.0). Ways and projected board, bench
and fingerpost positions were selected from the 2026-11-30 Geofabrik
extract credited above. Route references are
[13](https://www.openstreetmap.org/relation/18587869),
[1](https://www.openstreetmap.org/relation/18580960) and
[Wiesengänger 13](https://www.openstreetmap.org/relation/19825199).
Modified LGL terrain, building and vegetation data supply ground positions
and foreground masking under the licences above. The clothing, group
sizes, walks, furniture and path textures are original illustrations
(CC BY 4.0). The town and Allgäu tourism descriptions linked in the
[scene notes](docs/moor-scenes.md#the-burgermoos-nature-trail) provided
context. No guide artwork or trail map was copied.

### Running scenes

The [Strava Global Heatmap](https://www.strava.com/maps/global-heatmap/routes?sport=All&style=standard&terrain=false&labels=true&poi=true&cPhotos=true&3d=false&gColor=blue&gOpacity=100#13.68/47.7838/9.8689)
and the displayed Schloßpark Loop recommendation were visual references for
choosing areas on 14 December 2026. The all-sport view does not identify
runner counts. The [2024 Strava Year in Sport report, p. 12](https://assets.ctfassets.net/wad4jonn1ykp/1sJg4OiBKFoGYDtw9NV9v4/8c39f8a577db84a32cec43055938124c/Strava_Year_in_Sport_-_The_Trend_Report_-_en-US.pdf#page=12)
gives the global median pace of 6 min 22 s/km. The five runners, individual
speeds, training sections and timetable are fictional. No Strava imagery,
personal activity or GPS trace is distributed.

The projected routes in `src/data/runs.json` and the four scene pose files
derive from the credited OSM extracts (© OpenStreetMap contributors, ODbL 1.0).
The field lap uses DOP20 cells 566-5292 and 566-5293 (cached edition
credited above, checked 14 December 2026 in EPSG:25832, easting
566590–566810 and northing 5292880–5293060). Terrain and foreground
use the credited regional survey (Datenquelle: LGL-BW, www.lgl-bw.de,
dl-de/by-2-0, verändert). Original runner artwork is CC BY 4.0.

## Town and club buildings

The [survey windows and scale notes](docs/civic-buildings.md) record the
LoD2 models, DGM heights, nDOM1 canopy checks and DOP20 observations of
2026-12-27. The artwork also uses the credited OSM ways and sports grounds.
Datenquelle: LGL-BW (2026), www.lgl-bw.de,
[dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) (verändert).
© OpenStreetMap contributors, ODbL 1.0.

The Rathaus uses [Andreas Praefcke's garden view](https://commons.wikimedia.org/wiki/File:J%C3%B6rg_Bach_Vielfalt_der_Kr%C3%A4fte_Ki%C3%9Flegg_01.jpg)
and the [Schlossstraße elevation](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Rathaus_01.jpg)
as references. The [municipal building record](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/gemeindeentwicklung/aktueller-stand-buergerhaus-im-ehem-gasthaus-loewen)
and [south elevation](https://www.tag-der-staedtebaufoerderung.de/fileadmin/veranst_fotos_2026/2423/598/mid/B%C3%BCrgerhaus%20L%C3%B6wen.jpg)
inform the planned exterior of the Bürgerhaus Löwen.
[Hall photographs](https://www.sport-jugend-kultur.de/projekte/steckbrief/kisslegg/mehrzweckhalle),
the [Musikverein renovation gallery](https://www.mv-kisslegg.de/vereinsheim/)
and [Musikball report](https://www.mv-kisslegg.de/musikball/) document the
two music venues and the indoor ski-jumping sketch.
The [clubhouse view](https://www.mv-kisslegg.de/%C3%BCber-uns/unser-vereinsheim/)
shows the uphill entrance. [SG Kißlegg](https://sg-kisslegg-de.jimdofree.com/der-verein/sportheim-sgk/),
its [site plan, p. 9](https://s85d7e8200dccb09d.jimcontent.com/download/version/1650398289/module/14460840923/name/2020_09%20HYGIENEKONZEPT%20SGK%20September%202020.pdf#page=9),
[stadium photographs](https://www.europlan-online.de/krumbach-stadion/stadion-13123.html)
and [TC Kißlegg](https://tc-kisslegg.jimdofree.com/unser-verein/) informed
the clubhouses and playing surfaces. All six outdoor sketches and all
illustrated details are original artwork under CC BY 4.0. No photos, plans,
logos or portraits are included.

## Local scene additions, December 2026

The Freiwillige Feuerwehr Kißlegg documents its [station on Parkstraße](https://www.feuerwehr-kisslegg.de/unser-haus/),
[LF 20](https://www.feuerwehr-kisslegg.de/fahrzeuge-2/loeschgruppenfahrzeug-lf20/)
and visits from the Kinderhaus Füchse in
[2022](https://www.feuerwehr-kisslegg.de/2022/08/01/die-fuechse-des-kinderhaus-regenbogen-erkunden-das-feuerwehrhaus/)
and [2024](https://www.feuerwehr-kisslegg.de/2024/04/10/die-fuechse-des-kinderhaus-regenbogen-erleben-spannende-abenteuer-bei-der-feuerwehr/).
The photographs informed the two door styles, three dormers, projecting radio
room and equipment on the fire engine. The red and white livery is illustrated.
The entrance uses an invented shield in place of the mural.

The [municipality](https://www.kisslegg.de/buerger/leben-wohnen/kinderbetreuung/katholisches-kinderhaus-regenbogen)
identifies Kinderhaus Regenbogen on Eugen-Bolz-Straße.
[Roterpunkt Architekten](https://www.roterpunkt-architekten.de/de/projekte/inklusionskindergarten-kisslegg/)
and the [Chamber of Architects](https://www.akbw.de/baukultur/beispielhaftes-bauen/datenbank-beispielhaftes-bauen/beispielhaftes-bauen/objekt/inklusionskindergarten-regenbogen-8088)
document the retained wing and four staggered additions. The
[Kinderhaus gallery](https://kinderhaus-regenbogen-kisslegg.de/raeume/)
informed the terraces, timber cladding, sun sails and play equipment.

Both illustrations use the credited LoD2, DGM, nDOM1 and DOP20 surveys.
Datenquelle: LGL-BW (2026), www.lgl-bw.de, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0)
(verändert). [Reference windows, interpretation and scale](docs/rendering.md#fire-station-and-kinderhaus-regenbogen).
The bath duck, flying fox toy and carrot kart race are fictional. All figures
and scenery are original illustrations under CC BY 4.0. No photographs,
portraits or vehicle registration numbers are included.

The courtyard race and the six adults playing Flunkyball at the Jugendhaus
are fictional illustrations at user-supplied locations. No portraits or
photographs are included.

The enclosure at Bärenweiler follows [OSM way 33736238](https://www.openstreetmap.org/way/33736238)
and gate nodes 10305042772, 10305042771 and 10305042795 from the credited
Geofabrik extract (© OpenStreetMap contributors, ODbL). The line was
projected to local metres, split at gates and extruded over the terrain.
The [municipal planning record, p. 42](https://www.kisslegg.de/fileadmin/Dateien/Website/Dateien/Gemeindeinfo-Wirtschaft/Gemeindeentwicklung/3_Vorhabenbezogener_Bebauungsplan_Parkplatz_Heimat_B%C3%A4renweiler_mit_%C3%B6rtlichen_Bauvorschriften_hierzu_-_Zusammenfassende_Erkl%C3%A4rung__PDF_.pdf#page=42)
describes the enclosure and gatehouse. The [operator's aerial view](https://heimat-baerenweiler.de/)
informed the pale finish and grey coping. The 1.4 m height, gate widths,
plinth and piers are estimates. No imagery was copied.
