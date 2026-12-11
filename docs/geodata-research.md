# Geodata for Isometric Kißlegg

Checked on 3 December 2026. The atlas already uses LGL LoD2, DGM1, nDOM1,
ALKIS building outlines and DOP20 colour and infrared imagery. The central
survey tile is `32/565/5292`. The pipeline styles roofs and maps visible
rooftop arrays from DOP20. The tree survey brings together HeiGIT, nDOM1,
DOP20 and individually verified locations. See [the atlas source register](../ATTRIBUTION.md) and
[the survey tile manifest](../data/region-survey.json).

## Trees

**Best new source: the HeiGIT tree inventory.** The September 2026 release
maps 16.3 million predicted crowns outside forests in Baden-Württemberg.
It offers crown polygons and centroids, crown dimensions and height, and a
genus class with a detector confidence score. The GeoPackage is in
EPSG:25832 and the deposit lists CC BY 4.0. Its imagery and canopy-height
inputs represent 2024. The previous atlas used canopy peaks from a 1 m
raster and estimated crown radius from the height. Published crowns give the atlas another measurement of
position and spread, especially along streets and around private gardens.
[Paper and limitations](https://www.nature.com/articles/s41597-026-08400-y) ·
[heiDATA deposit](https://doi.org/10.11588/DATA/MKZPUY) ·
[Atlas crown generation](../scripts/map/tree_scene.py)

The municipality summary has **27,132 predictions across 69.12 km²** for
Kißlegg. Queries against the crown polygons' spatial index and the listed
centroid coordinates in `trees_bw.gpkg` verified local records. The
counts below use rectangular clips and count predicted crown centres.

| Clip | Bounds west, south, east, north | Predicted crown centres |
| --- | --- | ---: |
| Kißlegg atlas survey tile | EPSG:25832 `565000,5292000,567000,5294000` | 4,462 |
| Schlosspark and immediate surroundings | WGS84 `9.8797,47.7893,9.8852,47.7924` | 260 |
| Old town sample | WGS84 `9.8794,47.7859,9.8866,47.7898` | 478 |

The two small clips overlap. Their WGS84 bounds were transformed to the
enclosing UTM rectangles before counting. The [tree file](https://heidata.uni-heidelberg.de/api/access/datafile/31156)
is 4.93 GB and supports HTTP byte ranges. Query the `trees` layer with a
spatial filter when preparing a local clip. The municipality row is in
`bw_muni_stats` in the [small indicators file](https://heidata.uni-heidelberg.de/api/access/datafile/29437).

Use the modelled centres, heights and widths as candidates for atlas
trees. A few height values in the local clip are near or below zero,
which calls for a height and imagery check in addition to filtering by
confidence. The paper reports weaker genus classification when evaluated
on a held-out city, so individual genus labels need independent evidence
before appearing in the atlas. Collapse them to broad visual types where
appropriate. The 2024 imagery predates part of the Schlosspark work. The
LGL DOP20 metadata confirms that both 1 km tiles over the centre and park
were flown on **9 August 2025**. Keep the existing canopy method where
HeiGIT excludes woodland. [Paper](https://www.nature.com/articles/s41597-026-08400-y) ·
[LGL orthophoto service metadata](https://www.lgl-bw.de/Produkte/Geodatendienste/Luftbildprodukte/)

**Municipal street-tree inventory.** No public Kißlegg inventory, download or
reuse terms turned up in the municipal Bauhof, environment, council reports
and procurement pages, the district map, or the state geodata catalogue.
This check leaves the existence and coverage of an internal inventory open.
For mapped trees, ask the municipality's Bauamt or Bauhof for its current
public-tree GIS layer or an export with point coordinates, species, surveyed
date and any available height or crown diameter. Ask for the area and park
coverage and the licence for republishing a processed extract, including any
restrictions on third-party surveying work. [Bauamt](https://www.kisslegg.de/buerger/rathaus-service/rathaus/aemter/6011078/bauamt) ·
[Bauhof](https://www.kisslegg.de/buerger/leben-wohnen/ver-entsorgung/bauhof) ·
[Municipal environment page](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/umwelt-energie/umwelt) ·
[Municipal procurement](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/gemeindeentwicklung/ausschreibungen) ·
[Landkreis Ravensburg map](https://www.rv.de/landkreis/unser%2Blandkreis/landkreiskarte) ·
[Geoportal BW](https://www.geoportal-bw.de/)

**Schlosspark planting plan.** Kißlegg commissioned Kappler
Landschaftsarchitektur for the park renovation, awarded tree removal in 2024,
and later awarded the planting of large trees and shrubs with scheduled
completion in 2025. The council identified an old, protected yew in the park
in 2022 and reported that ten trees had been relocated into the park that
year. An as-built planting plan with locations and species would help verify
the gates, paths and tree rows affected by the renovation. The procurement
notice establishes planned work. Current tree-by-tree positions, the exact
completion state and terms for reusing the plan remain unverified.
[Planning appointment](https://www.kisslegg.de/buerger/rathaus-service/gemeinderat/gemeinderat-aktuell/221/pressebericht-gemeinderatsitzung) ·
[Tree removal](https://www.kisslegg.de/buerger/rathaus-service/gemeinderat/gemeinderat-aktuell/268/pressebericht-gemeinderatsitzung) ·
[Planting contract](https://www.kisslegg.de/fileadmin/Dateien/Website/Dateien/Gemeindeinfo-Wirtschaft/Gemeindeentwicklung/Ver%C3%B6ffentlichung_von_Vergaben_-_Gr%C3%BCnr%C3%A4ume_und_Vegetation_-_Fritz_M%C3%BCller_GmbH.pdf#page=1) ·
[2022 council report on the yew](https://www.kisslegg.de/buerger/rathaus-service/gemeinderat/gemeinderat-aktuell/178/pressebericht-gemeinderatsitzung) ·
[2022 tree relocations](https://www.kisslegg.de/buerger/rathaus-service/rathaus-aktuell/205/pressebericht-gemeinderatssitzung)

**Official tree points and rows.** A Basis-DLM WFS query for the atlas
survey tile returned one deciduous tree point and two deciduous tree-row
features. These are possible references for individual locations. The BKG
DigiZ-DE single-tree product is based on the Hamburg pilot area and the
published product has restricted eligibility. [LGL Basis-DLM](https://www.lgl-bw.de/Produkte/Landschaftsmodelle/Basis-DLM/index.html) ·
[BKG product record](https://gdz.bkg.bund.de/index.php/default/digitale-geodaten/digitaler-zwilling-deutschland-datenprodukte/digiz-de-einzelbaeume-digiz-de-eb.html)

**Protected specimens.** LUBW's *Naturdenkmal Einzelgebilde* covers
designated or provisionally protected individual natural monuments,
including selected trees, rocks and caves. Its metadata lists WFS and WMS
and a Shapefile download. The UIS agreement allows reuse with attribution.
The same tile returned *Sommerlinde auf dem Lindenbergle* (`84360525903`)
in the WFS. Its present field condition remains unverified.
[LUBW dataset record](https://rips-metadaten.lubw.de/trefferanzeige?docuuid=e825bb7c-a50c-4fe5-844d-5419c33d8115) ·
[UIS terms and credit](https://www.lubw.baden-wuerttemberg.de/en/umweltinformationssystem/nutzungsvereinbarung)

## Solar

**Rooftop potential.** LUBW models suitability for the whole state and
exposes results by roof in the Energieatlas viewer. The method fits roof
planes to survey points and computes three-dimensional roof facets with
slope, orientation and surface area. This could help to cross-check
selected LoD2 roofs if the underlying facets are available. The viewer
shows estimated installable modules, power and yield. The FAQ identifies
gaps from newer buildings, vegetation and omitted building categories,
including palaces and chapels.
[RIPS potential record](https://rips-metadaten.lubw.de/trefferanzeige?docuuid=6d21c3ec-e6ec-4762-a11c-b64ca2b03938) ·
[Solardachkataster viewer](https://www.energieatlas-bw.de/sonne/gebaeude/karten?activeLayer=solarkataster) ·
[Methodology](https://www.energieatlas-bw.de/de/sonne/gebaeude/grundlagen) ·
[FAQ](https://www.energieatlas-bw.de/de/hilfe/faq)

**Local check.** The viewer's public point query at easting 566341 and
northing 5293123 returned a 2D MultiPolygon and solar attributes for
the school at Franz-Speth-Straße 1. Its calculation is dated 2025 and
lists 2016–2023 as the elevation source. The response includes a 3D
area as a scalar attribute. This verifies a record in town and
illustrates the distinction between the polygon served by the viewer
and the 3D roof planes used by the calculation. Local completeness
remains unverified.
[School point-query response](https://lubw.geoplex.de/api/v2/map/features?layers=sdk-buildings-slim-total&x=566341&y=5293123)

The RIPS entry cites the UIS agreement, which allows reuse with attribution.
The documented access routes are the viewer and UDO. No bulk download
or WFS for the exact layer, Z-enabled polygons, or textured building
model was confirmed in those sources. LUBW removes individual roof
records from its viewer if owners object. If a static atlas layer
needs the solar data, ask `energieatlas@lubw.bwl.de` or
`rips@lubw.bwl.de` for the supported extract and how removals are
handled for downstream copies. The atlas can use DOP20, DOM1 and
classified point clouds for roof geometry checks in the meantime.
[RIPS potential record](https://rips-metadaten.lubw.de/trefferanzeige?docuuid=6d21c3ec-e6ec-4762-a11c-b64ca2b03938) ·
[UIS terms and credit](https://www.lubw.baden-wuerttemberg.de/en/umweltinformationssystem/nutzungsvereinbarung) ·
[Owner objection procedure](https://www.energieatlas-bw.de/widerspruchsrecht) ·
[Energy Atlas FAQ on UDO export](https://www.energieatlas-bw.de/de/hilfe/faq)

**Installed arrays.** The state viewer's *Bestand* layer reports installed
capacity and counts at municipal, district and regional scales, based on
the Bundesnetzagentur's Marktstammdatenregister. It can provide aggregate
context for Kißlegg. Mapping the physical extent of an installed array
still requires dated aerial imagery or a survey. The atlas's DOP20-based
traces are the appropriate starting point for that layer.
[Energy Atlas rooftop maps](https://www.energieatlas-bw.de/sonne/gebaeude/karten?activeLayer=solarkataster) ·
[MaStR public data export](https://www.marktstammdatenregister.de/MaStRHilfe/subpages/datenexport.html) ·
[Atlas rooftop provenance](../ATTRIBUTION.md)

## Terrain, surface models and point clouds

| Product | Access and coverage | Potential atlas use |
| --- | --- | --- |
| DGM025 | The [Kißlegg tile archive](https://opengeodata.lgl-bw.de/data/dgm025/dgm025_32_565_5292_2_bw.zip) downloaded successfully. It contains four 1 km GeoTIFFs dated 2023, with 25 cm grid spacing. Check the pixel-centre registration when comparing against DGM1. [LGL raster specification](https://www.lgl-bw.de/artikel-detailseite/Erstellung-zukuenftig-ausschliesslich-rasterbasiert/) | Model local slopes, ditch and embankment profiles, pond banks and path grades at close zoom. Verify narrow or engineered edges in the orthophoto before modelling them. |
| DOM1 | Downloadable 1 m GeoTIFF. The [Kißlegg archive](https://opengeodata.lgl-bw.de/data/dom1/dom1_32_565_5292_2_bw.zip) responded with a valid ZIP header. LGL reports ±15 cm on sufficiently large, solid bare surfaces. Uncertainty rises for vegetation and narrow objects. [DOM1 specification](https://www.lgl-bw.de/Produkte/3D-Produkte/Digitale-Oberflaechenmodelle/DOM1/) | Compare with DGM1 to check object heights and larger roof discrepancies. Compare against the atlas's existing imagery-derived nDOM1 near trees. |
| ALS_2 | Statewide 2016–2021 point cloud. The local flight lot `9-1` was scanned on 11–15 March 2017 at 8 points/m². Classified LAZ or LAS with intensity, available by email to LGL. Listed minimum handling charge €60 plus VAT. [ALS_2 product](https://www.lgl-bw.de/Produkte/3D-Produkte/Laserscandaten/ALS_2/) | Historical check on object geometry. |
| ALS_3 | LGL's WFS confirms lot `29-2_2023` over the centre, flown **21–22 March 2023 at 8 points/m²**. Classified returns include vegetation, ground and building points. LGL charges a minimum of €60 plus VAT for provisioning. The raw sample and current delivery extent were unverified. [ALS_3 product and survey map](https://www.lgl-bw.de/Produkte/3D-Produkte/Laserscandaten/ALS_3/) · [LGL flight metadata](https://www.distributions.informationgrid.eu/trefferanzeige?docuuid=c0a5fe7a-9204-bc5e-94e8-a4c5acfbee49) | A later survey for checking roof shapes, clearances and crown heights. March vegetation and the 2025 park works limit its use for current canopy. |
| bDOM | Statewide 20 cm image-matched surface point cloud with colour in LAZ or LAS. LGL offers it as Open Data by email and advertises a €60 service charge. It may have gaps and outliers. [bDOM product](https://www.lgl-bw.de/Produkte/3D-Produkte/Digitale-Oberflaechenmodelle/bDOM/) · [LGL test data](https://www.lgl-bw.de/Produkte/Testdaten/Testdaten-3D-Produkte/) | Candidate for improving dormers, setbacks, large rooftop plant and crown shape after checking a few known landmarks. A 20 cm grid spacing describes sampling, so fine details still need validation. |

LGL data with Open GeoData status use Datenlizenz Deutschland –
Namensnennung 2.0. The LGL asks for the credit
“Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0”. Mark derived and modified
data in the atlas attribution. The ordering charge for custom point
clouds pays for provisioning. [LGL Open GeoData and legal terms](https://www.lgl-bw.de/Produkte/Open-Data/) ·
[Licence text](https://www.govdata.de/dl-de/by-2-0)

## Building detail and texture

**LoD2 and LoD3.** LGL's standard open downloads are LoD1 and LoD2.
Its LoD2 is 2 km × 2 km CityGML and models standardised roof shapes with
about 1 m height precision. Dormers, other rooftop structures and
façade textures sit outside that specification. The official 3D viewer
and Smart Villages platform can use other 3D models, including ones uploaded
for a specific planning project. No downloadable authoritative LoD3,
textured municipal mesh or licensed oblique façade collection for Kißlegg
was confirmed in the LGL product catalogue, the state geoportal or the
municipal pages checked. A local landmark model, if offered, would need
its own permission for processed public reuse.
[LoD2 specification](https://www.lgl-bw.de/Produkte/3D-Produkte/3D-Gebaeudemodelle/LoD2/) ·
[Open GeoData portal](https://opengeodata.lgl-bw.de/) ·
[Baden-Württemberg in 3D](https://www.lgl-bw.de/unsere-themen/Geoinformationssysteme/3D-Anwendungen/Baden-Wuerttemberg-in-3D/) ·
[Smart Villages](https://www.lgl-bw.de/unsere-themen/Geoinformation/Digitalisierungsstrategie/Smart-Villages/)

**Aerial photography and landmarks.** LGL's open 20 cm TrueDOP is suited
to roof colours and visible structures, verges, path edges, surface
patterns and markings. As a vertical orthophoto, its role is overhead
detail. LGL sells oriented aerial photographs and explicitly prohibits
online presentation of its aerial imagery at 10 cm ground resolution
or finer. Check terms before using any derivative of that separate
product. For landmark frontages and small objects, own or explicitly
licensed street-level photographs can inform original models. The
state heritage map helps identify which buildings and ensembles to check.
[LGL DOP20](https://www.lgl-bw.de/Produkte/Luftbildprodukte/DOP20/) ·
[LGL DOP10](https://www.lgl-bw.de/Produkte/Luftbildprodukte/DOP10/) ·
[LGL oriented aerial photographs](https://www.lgl-bw.de/Produkte/Luftbildprodukte/Orientierte-Luftbilder/) ·
[State cultural heritage map](https://www.denkmalpflege-bw.de/denkmale/karte-kulturdenkmale-auf-geoportal-bw)

## Further map details

- **Wetland and shoreline vegetation.** LUBW publishes protected biotope
  polygons as a Shapefile. The municipal Parkstraße planning document
  identifies *Feldgehölz am Schlosspark Kißlegg*
  (`1-8225-436-1399`). The biotope outlines and records could guide
  where wooded margins, reeds and wet grass should look different if
  supported by the local survey. The UIS terms require individual
  permission for commercial use of protected biotope data. Actual
  vegetation in the local polygon has yet to be checked.
  [LUBW biotope metadata](https://rips-metadaten.lubw.de/trefferanzeige?docuuid=e2ae2896-fa00-432b-8ed4-76627b783c01) ·
  [UIS terms](https://www.lubw.baden-wuerttemberg.de/en/umweltinformationssystem/nutzungsvereinbarung) ·
  [Municipal planning document](https://www.kisslegg.de/fileadmin/Dateien/Website/Dateien/Gemeindeinfo-Wirtschaft/Gemeindeentwicklung/2026-03-24_Angaben_Planungserfordernis_BP_Parkstra%C3%9Fe.pdf#page=1)
- **Bus and train stops.** An open GTFS API query for `Kißlegg` returned a
  station and multiple distinct boarding positions at Kißlegg Bahnhof.
  The published journey dataset with line geometry is ODbL. This is
  useful for placing stops or routing an atlas vehicle to the right
  boarding area. Position and furniture can be checked against DOP20
  and ground photos before illustration. MobiData's zebra-crossing
  feed republishes OSM and is useful as a check on the atlas extract.
  [GTFS API](https://api.mobidata-bw.de/) ·
  [GTFS terms and resources](https://mobidata-bw.de/dataset/soll-fahrplandaten-baden-wurttemberg-mit-linienverlauf) ·
  [Zebra-crossing feed](https://mobidata-bw.de/dataset/fgue-bw)

## Suggested checks before changing the atlas

1. Compare the 2024 HeiGIT crowns with the atlas peak method and the
   2025 TrueDOP around the Schlosspark, Schlossstraße and the station
   approach. Evaluate missing crowns, false positives and overlapping
   canopies. The Schlossallee planting plan would help verify young
   trees where the dates differ.
2. Compare DGM025 and DOM1 with the current terrain and roof geometry
   around park banks, the railway and a few conspicuous roofs. Use
   DOP20 and ground photographs for small structural details.
3. Consider a small classified LAZ or bDOM clip if the previous checks
   leave recurring roof or tree-height errors. For LUBW roof facets,
   verify access to a Z-enabled extract and its terms before treating
   it as a build input.

## Tree integration checks

The atlas clips the HeiGIT inventory to its 41 survey tiles. The clip has
48,133 modelled crowns and includes all ten source classes. Each source
polygon in the clip is an axis-aligned bounding rectangle. The atlas
uses the measured height and width to draw an illustrative crown.

Someone independent of the integration marked visible crown centres on
the 20 cm LGL orthophoto of 9 August 2025, before looking at overlays.
The table counts one-to-one matches within five metres. These are
selected positive witnesses over two small areas. The audit measures
neither completeness nor precision across the atlas.

| Area (EPSG:25832 bounds in metres) | Visible witnesses | Previous atlas | HeiGIT alone | Updated atlas |
| --- | ---: | ---: | ---: | ---: |
| Achweg gardens, `566062,5292854,566184,5292950` | 22 | 12 | 15 | 17 |
| Sebastian-Kneipp-Straße woodland edge, `565840,5292745,565966,5292853` | 5 | 3 | 4 | 3 |

Within three metres, Achweg improved from 5 to 9 matches and the
woodland edge improved from 2 to 3. At the woodland edge the updated
atlas has the same number of matches within five metres as the previous
atlas. Some small crowns there still require a better reference.

A separate check found apparent tree peaks on several roofs and in
crop rows. The atlas compares heights and vegetation at the same
location to reduce those errors. It uses a higher minimum for inferred
crowns within mapped farmland. Ground visits and a current municipal
inventory would still help with low saplings, overlapping crowns and
the trees planted after August 2025.
[LGL source imagery](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_565_5292_2_bw.zip) ·
[Atlas tree method](rendering.md#trees)

## DGM025 in the atlas

The four central GeoTIFFs use EPSG:25832 horizontal coordinates and
DHHN2016 heights. Their source records list the same acquisition and
revision dates as DGM1 in this area. Across four million co-located DGM1
posts the mean absolute difference was 0.66 cm. The useful differences
occur across narrow changes in grade.

| Witness | EPSG:25832 east, north | Measured profile |
| --- | --- | --- |
| Western drainage ditch | 565547.328, 5292937.078 | The lowest point in an 8 m cross-section drops by 26 cm. |
| Zellersee shore path | 565877.234, 5293029.565 | The steepest sampled part of a 14 m profile changes from 0.55 to 1.13 m/m. |
| Grass verge below Altes Schloss | 565994.045, 5292840.111 | The surface is 39 cm lower at the break in slope. |

These are local profile measurements. The land survey predates the 2025
Schlosspark renovation. Water surfaces keep their existing mapped bounds
and colour. Elevations inside water are unsuitable for mapping depth.
[Survey archive](https://opengeodata.lgl-bw.de/data/dgm025/dgm025_32_565_5292_2_bw.zip) ·
[Atlas method](rendering.md#close-zoom)

## Reed beds and castle silhouettes

Checked 11 December 2026. A second pass focused on things visitors can
recognise from the fixed camera without another interactive layer.

| Evidence | What it changes | Limit |
| --- | --- | --- |
| [LGL ATKIS Basis-DLM](https://www.lgl-bw.de/Produkte/Landschaftsmodelle/Basis-DLM/index.html), [WFS and reuse terms](https://owsproxy.lgl-bw.de/owsproxy/wfs/WFS_LGL-BW_ATKIS_Basis-DLM?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetCapabilities) | The vegetation layer identifies reed stands, including those on both sides of the Obersee and along the western and southern Zellersee. | Object outlines can contain substantial pockets of water. |
| [LGL DOP20 RGBI](https://opengeodata.lgl-bw.de/) | Near-infrared evidence narrows the painted area within those outlines. | Reflectance alone cannot identify a species, distinguish all floating plants or establish current water levels. |
| [Municipal lake guide](https://www.kisslegg.de/buerger/freizeit-kultur/ausflugsziele/kisslegger-seenplatte) and [district Obersee profile](https://www.seenprogramm.de/seenportraits/m-o/obersee/) | The district records the lake's maximum depth of 15.6 m and aquatic plant surveys. | No open licence for digitising the depth illustration was confirmed on the district profile. Water tints in the atlas describe proximity to the bank. They carry no depth values. |
| [Municipal history of Neues Schloss](https://www.kisslegg.de/buerger/freizeit-kultur/ausflugsziele/neues-schloss) and [Göttingen Academy residence inventory](https://adw-goe.de/digitale-bibliothek/hoefe-und-residenzen-im-spaetmittelalterlichen-reich/id/rf15_IV-4723) | Three storeys and 19 axes on the main wing replace a generic five-row window pattern. | Neither source specifies pane dimensions. |
| [Landesarchiv Baden-Württemberg](https://www.leo-bw.de/en-GB/detail-gis/-/Detail/details/ORT/labw_ortslexikon/19668/Ki%C3%9Flegg%2BRV), LGL DGM1, nDOM1 and DOP20 | The [old castle study](old-castle.md) reconciles the stepped gables, service wings and turret heights with the two simplified LoD2 roof planes. | This is an illustration for one camera. Hidden elevations are incomplete. |

### Shoreline observations

The [committed extract](../data/reed-survey.json) records the exact WFS
query, origin, source geometry checksum and object IDs. Of the 17 reed
objects intersecting the buffered footprint, one splits at the boundary,
leaving 18 parts covering roughly 18.35 ha. They include areas beneath
the cloud fringe. The RGBI check retains about 16.94 ha before the [Lautersee margin review](countryside.md). The revised extent is 16.03 ha. About 1.22 ha of
that overlaps the OSM Zellersee polygon. The corresponding overlap at
the Obersee is only 0.03 ha. Restricting the reeds to open-water polygons
would miss most of the stands.

As a cross-check, the separate colour-infrared WMS sample at EPSG:25832
565025, 5289901 falls within a southern reed outline but shows no infrared
excess over red. The rendered reed boundary stays over 20 m from that
point. The [survey tests](../scripts/map/test_reed_survey.py) also cover
vegetated ground on both lakes and the Ach floodplain.

### Neues Schloss

The DOP20 colour crop at EPSG:25832 bounds 566010,5293150,566110,5293220
(500 × 350 JPEG, SHA-256
`3cc78247f003f2ca46d16514b2b940895798e5f8ea15ccf7af3b9a95afdd361f`)
shows the U-shaped roof, ridge intersections and courtyard. The LoD2
walls of building 845990012 span 15.32 m vertically. Photographs of the
[west façade](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Neues_Schloss_Westfassade.jpg),
[south façade](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Neues_Schloss_von_S%C3%BCden.jpg),
[park side](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Neues_Schloss_Nordfassade.jpg)
and [roof fittings](https://commons.wikimedia.org/wiki/File:Ki%C3%9Flegg_Neues_Schloss_Dach_Details.jpg)
show grey trim against white plaster, a wider arched opening in the
middle storey of the six-bay west wall, chimney groups and a small
two-bell lantern. The painter fits these observations to the surveyed
planes. Spacing, colours and the positions of small roof ornaments are
approximate. The existing stork animation keeps its illustrative perch.
