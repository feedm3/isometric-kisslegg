# Sources and reuse

| Material | Origin and modifications | Terms |
| --- | --- | --- |
| Building geometry | LGL Baden-Württemberg, LoD2 CityGML, 41 survey tiles listed in `data/region-survey.json`, including town tile 32/565/5292. Roof and wall surfaces are triangulated, styled and projected. The parish steeple has an illustrated cap. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [LGL product](https://www.lgl-bw.de/Produkte/3D-Produkte/3D-Gebaeudemodelle/LoD2/) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Supplementary footprints | LGL Baden-Württemberg, ALKIS Hausumringe, October 2026. Cadastral polygons are matched against LoD2, projected and extruded with estimated heights. ALKIS Hauskoordinaten from 8 October 2026 were used to check reported omissions. | Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert). [LGL open-data catalogue](https://opengeodata.lgl-bw.de/) · [Licence](https://www.govdata.de/dl-de/by-2-0) |
| Track geometry and road marking checks | LGL DOP20 colour orthophotos, accessed 2026-12-01. The Bikepark circuits and main cemetery paths were digitised and generalised from the orthophoto. The palace lawn was checked against the orthophoto for party placement. The Gemeinde documents the park and Friedhof St. Anna. | Same LGL attribution. [Orthophoto service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) · [Bikepark](https://www.kisslegg.de/buerger/freizeit-kultur/ausflugsziele/bikepark) · [Friedhof](https://www.kisslegg.de/buerger/leben-wohnen/friedhof) |
| Elevation and canopy | LGL DGM1 and nDOM1 from the same survey tiles. Ground heights position roads and buildings. Local height peaks outside buildings estimate tree crowns. | Same LGL attribution. [Open GeoData portal](https://opengeodata.lgl-bw.de/) |
| Main road classification | Straßendaten: Straßeninformationsbank Baden-Württemberg. Classified road network dated 2026-01-01, clipped to the illustrated region and simplified to local metre coordinates. The atlas matches OSM carriageways to these corridors to illustrate road priority, centre markings and relative traffic. | [State dataset and map](https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg) · [Datenlizenz Deutschland – Namensnennung 2.0](https://www.govdata.de/dl-de/by-2-0) |
| Streets, land cover, rail, water, route geometry and place positions | © OpenStreetMap contributors. Town extract retrieved 2026-12-01 and [Geofabrik Tübingen regional extract](https://download.geofabrik.de/europe/germany/baden-wuerttemberg/tuebingen-regbez.html) dated 2026-11-30, filtered and projected to local metres. The redistributable extract and extraction code are included in this repository. | [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [OSM copyright](https://www.openstreetmap.org/copyright) |
| Restaurant directory | Names, cuisine categories, public addresses and individual links from the [Kißlegg App](https://www.kisslegg.app/restaurants), checked 2026-12-01. Positions independently matched to OpenStreetMap business features, street addresses or the matching LGL building. Each restaurant records its position source. | Directory facts used with the project owner's instruction. Live hours, Google Places content, business photos and reviews are not included. |
| Local discoveries | The Gemeinde documents Kino Weiland, the Käseküche and the Rochus custom. The municipality and Allgäu tourism describe the Mariensäule and the Schaupunkt. The catalogue links each story and, where applicable, the coordinate reference. | Original summaries. [Kino Weiland](https://www.kisslegg.de/buerger/freizeit-kultur/kunst-kultur/kleine-kinoreihe) · [Mariensäule](https://www.outdooractive.com/de/poi/allgaeu/mariensaeule-vor-dem-rathaus-in-kisslegg/49995415/) · [Schaupunkt](https://www.outdooractive.com/en/poi/allgaeu/schaupunkt-zeller-see-am-trilogie-rundgang-kisslegg/7200135/) |
| Place descriptions | Original short descriptions informed by the Gemeinde Kißlegg. Each place links to its municipal source in the guide. | The municipality's photographs and page text are hosted by the municipality. |
| Fonts and icons | DM Sans and DM Serif Text, served locally through Fontsource. Lucide icons. Leaflet map interactions. | [Font licences](https://openfontlicense.org/) · [Lucide licence](https://lucide.dev/license) · [Leaflet licence](https://github.com/Leaflet/Leaflet/blob/main/LICENSE) |

The MIT licence covers this project's code. The OSM-derived settlement names and locations in `data/osm/settlements.json`, the database in
`data/osm/centre.json` and `data/osm/region.json.gz`, the OSM-derived venue positions and driving and walking paths in `public/map/road-life/*.pack`, `public/map/traffic.bin`, `public/map/walkers.bin` and the walking-way selections in `data/walks.json`
are available under ODbL 1.0. The terrain survey remains available under its
source licence. For the project's original artwork in the exported tiles,
thumbnails, car, mixer and pedestrian artwork, mallards and wakes, party guests, decorations and screenshots, the contributors grant
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain the map-data
credits alongside any published copy. For a screenshot or print, credit
“Isometric Kißlegg contributors · © OpenStreetMap contributors · Datenquelle:
LGL, www.lgl-bw.de, dl-de/by-2-0 (verändert) · Straßendaten: Straßeninformationsbank Baden-Württemberg (verändert)”.

Isometric Kißlegg is an independent project inspired by
[Isometric World](https://github.com/krasun/isometricworld) and its Stuttgart
map. The renderer and web application in this repository were written for
Kißlegg.
