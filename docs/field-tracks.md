# Field tracks

Two narrow wheel paths let the surrounding meadow, crop or hay show through
on 82 stretches of 67 OpenStreetMap ways, about 10.79 km in total. The
[painter](../scripts/map/roads.py) keeps the original centreline, 2.5 m
traffic corridor, access tags and connections. It draws gravel on mapped
gravel and compacted ways and a muted earth tone on natural tracks. A
three-metre taper leads into the ordinary full bed at junctions, yards and
other changes of surface. The shared ground artwork needs no new browser
requests or moving parts.

## Evidence and limits

The [survey](../scripts/map/track_survey.py) checks the 305 `highway=track`
ways intersecting the illustrated footprint in the
[30 November 2026 extract](../data/osm/region.json.gz). LGL DOP20
[colour](../data/orthophoto-sources.json) and
[colour-infrared](../data/orthophoto-cir-sources.json) images cover the
same 58 kilometre squares from the 9 August 2025 flight. The half-metre
colour samples are averaged to the one-metre infrared and
[nDOM1](../data/region-survey.json) grid. Images stay in the local archive.
See the [source credits](../ATTRIBUTION.md) for providers and licences.

Every metre along the way, the survey looks for low vegetation on the
axis and on both sides within 3 m. Both visible colour and near-infrared
reflectance must support it. Tall cover and broad neutral surfaces count
against it. Six of eleven neighbouring stations must qualify. Runs must
extend at least 36 m and retain direct support over at least 55% of their
length. Brief interruptions can join across open ground. Other roads,
railways, mapped watercourses, hardstanding and protected land uses break
the run. Bridges, fords, tunnels and paved ways keep their ordinary finish.
At [Schornreute](https://www.openstreetmap.org/way/34254211),
[Waffenried](https://www.openstreetmap.org/way/103909034),
[Kaibach](https://www.openstreetmap.org/way/141609189) and beside the railway
at [Pfaffenweiler](https://www.openstreetmap.org/way/112716857), a pale lane
is offset from the line. Grass beside it cannot establish a grass centre.

In the [visual comparison](ground-checks.md#dates-and-reference-material),
both services show wheel tracks through grass south of the continuous
riverside lane near [Bachmühle](https://www.openstreetmap.org/way/973549847).
Along the railway at Pfaffenweiler the distinction is less clear, with
faint parallel marks in parts of the narrow strip on Google Maps. We
kept the existing surface there. Neither view supplied a capture date.

The imagery supports a vegetated corridor in one season. It cannot resolve
individual tyre widths, current use or rights of way. Some routes leave
little visible wear. The paired strokes keep them legible, including the
[Arrisried hiking trail](https://www.openstreetmap.org/relation/18583949)
and [Immenried ski route](https://www.openstreetmap.org/relation/2628590).

## Scale and checks

Wheel centres are 1.50 m apart. Illustrated widths of 0.38 m on earth
and 0.44 m on gravel leave 1.12 m and 1.06 m of open ground respectively.
The table gives one stroke across the track using both projected endpoints
and the regional terrain. A 1.80 m upright walker spans 5.39 pixels at
zoom 3 and 43 CSS pixels at zoom 6.

| Way and distance from first point | Native map centre | Stroke at zoom 3 / 6 |
| --- | --- | --- |
| [Berghof](https://www.openstreetmap.org/way/105932308), 123 m | `9980,3613` | 1.51 / 12.1 px |
| [Emmelhofen](https://www.openstreetmap.org/way/778628912), 70 m | `3675,-1691` | 1.21 / 9.7 px |
| [Bachmühle](https://www.openstreetmap.org/way/973549847), 285 m | `689,10534` | 0.88 / 7.0 px |

The [register](../data/field-tracks.json) stores way IDs, hashes of the
full axes, start and end distances in metres and sparse distances at changes
of slope. These keep long straights on the existing DGM1 surface. The same
axes in the [town extract](../data/osm/centre.json) match in either direction
even without IDs. Normal bakes read the register directly.

After updating source data, run
`.venv/bin/python scripts/map/track_survey.py` before the
[scenery bakes](rendering.md). It verifies the pinned archives and writes
the register. Then run
`.venv/bin/python -m unittest discover -s scripts/map -p test_track_survey.py`.
The tests cover the first 59 m of full gravel at Berghof, the branch on
[way 80294770](https://www.openstreetmap.org/way/80294770), wheel continuity,
town and regional WebP tiles, and the clipped paths in the geometry packs.
