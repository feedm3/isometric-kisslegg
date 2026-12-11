# Three moments in village life

The [miniatures](../scripts/map/village_scenes.py) are fictional. The sources establish the settings. The people, clothes, furniture and mishaps are illustrations. The page, petals and ice cream are slightly enlarged for readability.

- **Die fliegenden Noten.** A gust carries a loose page from the music stand onto the tuba player's face. The [Musikverein](https://www.mv-kisslegg.de/%C3%BCber-uns/unser-vereinsheim/) identifies its clubhouse and outdoor space at Robert-Bosch-Straße 22 in Zaisenhofen. The [rehearsal information](https://www.mv-kisslegg.de/%C3%BCber-uns/schnupperprobe/) documents indoor rehearsals. The trio playing outside is imagined. The aerial view shows open paving southeast of the clubhouse (LoD2 `DEBW_001000dhiXR`), clear of [Robert-Bosch-Straße](https://www.openstreetmap.org/way/351949977).
- **Opa blüht auf.** A flower child showers the grandparents with petals while the couple poses for a photograph nearby. The [venue](https://heimat-baerenweiler.de/dein-veranstaltungsort/heiraten) describes outdoor weddings near the [Spitalkirche](https://heimat-baerenweiler.de/dein-veranstaltungsort/heiraten/spitalkirche). The guests stand on low vegetation between the [church](https://www.openstreetmap.org/way/290565271) (LoD2 `DEBW_001000dhj6H`) and the [drive](https://www.openstreetmap.org/way/42381168). The imagery and vegetation survey establish grass here. They cannot establish an event layout or permission to scatter petals.
- **Eine Nase voll Erdbeereis.** A child offers a taste and leaves a pink dab on a nose. The [municipal café listing](https://www.kisslegg.de/gaeste/planen-buchen/gastronomie/14/eiscafe-dolomiti) confirms ice cream and coffee at [Dolomiti](https://www.openstreetmap.org/node/2296487546), Schlossstraße 3. The scene is about 12 m from that building (LoD2 `DEBW_001000dhifA`), on the paved eastern side of the [pedestrian street](https://www.openstreetmap.org/way/36959355). Parasols and outdoor seating are visible nearby in the aerial view. The operator and exact furniture positions are unverified.

## Survey and clearance

North-up [LGL DOP20](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities) RGB JPEGs use the [WMS parameters](../scripts/map/orthophotos.py) at five pixels per metre in EPSG:25832. Anchors are east/north metres relative to (566000, 5293000). Only observations and checksums are retained.

| Scene | Anchor | Image bounds | JPEG SHA-256 |
| --- | --- | --- | --- |
| notenflug | 1045.4, −1326.3 | 566995,5291645,567070,5291705 | `ba81c8b8fd9e54108a4991d5683ee0954cbd5518b56a1881a150b8e9aaa9c03a` |
| bluetenregen | −990, −1322 | 564980,5291650,565070,5291740 | `f3592f6a0e9fe497ce57b844d75be8734140dec1405ea98cd6f489efb8c7b42a` |
| eisnase | 15.5, 150.78 | 566000,5293115,566075,5293175 | `f50b3344319301b3a245ad70c21b37122ab9df5ab32db0cd123f6c59973e8a42` |

The [tests](../scripts/map/test_village_scenes.py) project the artwork near ground level back to the survey, including shoes, shadows, furniture and scattered petals. The closest edges of mapped roads or paths are 12.6, 8.5 and 0.9 m away respectively. All 144 frames retain the full artwork after the foreground check.

The placement review compared resident and encounter bounds, gardens, pedestrian poses, vehicle routes, venue activity, railway lines and the glider track. The clubhouse break remains 18.5 native pixels from the trio. The wedding photograph is 37.2 pixels from the guests. The nearest passing walker stays 43.2 pixels from the ice cream scene and the nearest moving car stays 51.2 pixels away. Distances are between anchors.
