# Altes Schloss

The [Landesarchiv Baden-Württemberg entry for Kißlegg](https://www.leo-bw.de/en-GB/detail-gis/-/Detail/details/ORT/labw_ortslexikon/19668/Ki%C3%9Flegg%2BRV)
identifies the asymmetrical stepped gables and round corner towers. The
[municipality's aerial photograph](https://www.kisslegg.de/gaeste/erleben-entdecken/schloesser-kirchen-museen/altes-schloss)
shows the courtyard, stepped parapets, two chimneys and contrasting roofs
of the service buildings. A [south view on Komoot](https://www.komoot.com/highlight/280779)
shows the white gable, grey window surrounds, ochre cone roofs and the round
opening near the top of the southeast tower. The visible side has different
window trim from the courtyard. No photographs are redistributed.

## Survey evidence

In the pinned LGL LoD2 tile 32/565/5292 the building `DEBW_001000dhiHI`
has one ground footprint with three circular sections. Only two roof
polygons cover the entire complex. Their high edge reaches 667.16 m,
about nine metres below the ridge observed in the surface survey.
The [illustration](../scripts/map/old_castle.py) keeps the measured corner
positions and gives the main house, northwest extension, two service wings
and three turrets separate roofs. It uses the same faces for the foreground
and the ground shadow. The original ground survey still constrains planting.

The LGL [DOP20 RGB service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities)
was checked on 11 December 2026 using the WMS 1.1.1 GetMap parameters from
`scripts/map/orthophotos.py`. The EPSG:25832 bounds were
`565960,5292860,566030,5292940` at 350 × 400 pixels. The JPEG SHA-256 was
`a20ccb97c6ab5c9eca46285aaf224f1a384ccaf52f969aecb98f028e544a8cca`.
The image confirms the ridge direction, east and west service wings and
positions of the three conical roofs. The low wing along the street has
a darker covering.

Add the DGM1 and nDOM1 samples at the same grid centre to recover approximate
roof elevations. The following sample points come from the pinned archives
in `scripts/map/sources.py`. They are independent checks on the depth painted
in the atlas camera. The [regression test](../scripts/map/test_old_castle.py)
uses the local origin (566000, 5293000, 640 m) and allows 1.5 m for the grid
spacing, steep slopes and the simplified shapes.

| Surface | East (m) | North (m) | Elevation (m) |
| --- | ---: | ---: | ---: |
| Near the main ridge | 565995.5 | 5292881.5 | 675.86 |
| West service roof | 565973.5 | 5292888.5 | 659.22 |
| East service roof | 566012.5 | 5292917.5 | 653.32 |
| Southeast turret roof | 566008.5 | 5292874.5 | 664.11 |

The model is composed for the fixed atlas camera. Window counts, recesses,
step dimensions, chimney heights and colours are illustrative. Small offsets
in the cadastral outline are simplified and hidden walls are omitted. The
[LGL attribution and reuse terms](../ATTRIBUTION.md) apply.
