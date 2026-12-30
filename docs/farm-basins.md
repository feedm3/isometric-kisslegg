# Low circular farm structures

The [survey](../data/region-survey.json) gives eleven round structures
uniform heights of 6 or 9 m. The [basin models](../scripts/map/farm_basins.py)
keep their full LoD2 rings. Six have flat tops in the aerial views. Five
have visible inside walls and recessed surfaces.

## Evidence

The [LGL DOP20 colour cells](../data/orthophoto-sources.json) at 0.5 m per
sample show two flat circles at [Ried](https://www.openstreetmap.org/way/347205753)
near Weilers (562–5290), the low cover beside
the barn at Waffenried and three open basins at Unterhorgen (566–5289).
The pale edges at Au (564–5290) and at [Feld](https://www.openstreetmap.org/way/105808477)
near Wallmusried (565–5288) stand
above darker recessed centres. The survey does not establish contents,
construction below ground or the purpose of individual covers.

In Unterriedgarten the [2025 LGL archive](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_563_5292_2_bw.zip)
at 20 cm per sample resolves two pale disks in the yard. One abuts the
red barn. The second lies southwest of the bright dome, separate from the
higher vessel to its east. A greyer disk is visible on the grass west of
the solar roof. The archive SHA-256 is
`c6d0703b0a4c994dc7a1669a8d921ba76ea60026c3acc47b939fee3c40d25233`.
The member `dop20rgb_32_563_5292_1_bw_2025.tif` has SHA-256
`5c93261dd802632c01aa86cb855aa3ed59889d5c3a796f4df843539bedf9e5b1`.
The imagery is a visual reference only.

The table gives the 90th percentile of nDOM1 samples at least 0.45 m
inside each ring. We compared the median DGM1 + nDOM1 elevation at least
1.5 m inside the rim with edge samples in a 1 m wide strip centred on
the ring to estimate the visible recess. Nearby trees and roofs can
raise edge samples. The model keeps its low outer edge at least 11 cm
above the coarser terrain grid so it stays visible uphill. The 14 cm
cover borders and 24 cm basin rims are illustrative.

## Scale and camera checks

Sizes in CSS pixels come from painting each object alone on its actual
grade, excluding cast shadows. Zoom 3 uses two samples per native pixel,
zoom 6 uses sixteen. At those scales a standing 1.80 m person spans
5.39 and 43.1 CSS pixels vertically. The camera column gives native
coordinates for `?view=x,y,6`.

| Nearby place | Survey seed | Diameter, m | Old height, m | nDOM1 p90, m | Zoom 3 | Zoom 6 | Camera |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Unterriedgarten | 2163610896 | 12.4 | 9 | 0.2 | 47 × 29 | 378 × 231.5 | -5807,6177 |
| Unterriedgarten | 2275135753 | 12.4 | 9 | 0.1 | 47 × 29 | 377.5 × 231.5 | -5735,6115 |
| Unterriedgarten | 1861776444 | 12.3 | 6 | 0.2 | 47 × 30.5 | 374.5 × 243.5 | -6458,6372 |
| Ried | 960997232 | 12.5 | 6 | 1.8 | 47 × 30.5 | 379 × 244 | -5485,9660 |
| Ried | 2689529546 | 12.3 | 6 | 0.3 | 47 × 28.5 | 374 × 227.5 | -5441,9676 |
| Waffenried | 637348664 | 9.4 | 9 | 0.0 | 35.5 × 22.5 | 284.5 × 179.5 | 7151,8246 |
| Au | 3256042166 | 16.5 | 9 | 1.0 | 63 × 43.5 | 501.5 × 349 | -128,9487 |
| Unterhorgen | 1594144562 | 16.3 | 9 | 0.8 | 62 × 42 | 495.5 × 336 | 9555,7939 |
| Unterhorgen | 3244302993 | 14.5 | 9 | 1.6 | 55.5 × 39 | 441.5 × 310 | 9505,7968 |
| Unterhorgen | 3060208135 | 12.5 | 9 | 1.2 | 47.5 × 31 | 380 × 248 | 9545,7989 |
| Feld | 4239528588 | 14.5 | 9 | 1.1 | 55 × 38 | 440 × 304 | 6041,12248 |

The regional survey keeps the original roof footprints for tree clearance.
The low meshes and their shorter shadows feed the existing regional,
detail, inspection and vector exports. No new runtime files are needed.
After a fresh regional bake the [tests](../scripts/map/test_farm_basins.py)
sample all eleven delivered surfaces and four rear rims. At Ried the
nearby tree hides the centre of the northern disk, so the test samples
its visible eastern side.
