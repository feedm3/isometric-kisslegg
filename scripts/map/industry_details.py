"""Site-specific additions to the surveyed works in Kißlegg."""

from industry_dairy import dairy
from industry_machinery import administration, assembly, fabrication, toolmaking
from industry_motor import dealership, forecourt, petrol_shop
from industry_retail import cycle_shop, electrical, outlet
from industry_roastery import roastery, south_bay
from industry_timber import loading_shed, office, production, workshop
from industry_water import mineral_water

REPLACEMENTS = {1074961743: forecourt}

# Preserve the LoD2 envelopes, their materials and existing roof observations.
BUILDINGS = {
    3509131870: dairy,
    40120915: office,
    2153405118: workshop,
    2074175130: production,
    2618903453: loading_shed,
    1449068784: assembly,
    1377642420: administration,
    3430527511: fabrication,
    1790108224: toolmaking,
    3289681722: roastery,
    410702174: south_bay,
    926998520: mineral_water,
    1982063067: outlet,
    1620910875: cycle_shop,
    3551315054: dealership,
    175467429: petrol_shop,
    574047497: electrical,
}
