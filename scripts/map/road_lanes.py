"""Directional access rules shared by through traffic and local destination trips."""

PUBLIC = {"yes", "designated", "permissive", "official"}


def permission(tags, reverse, truck=False):
    """Use the most specific access rule, including travel direction."""
    suffix = "backward" if reverse else "forward"
    if (
        tags.get("bridge", "no") != "no"
        or tags.get("tunnel", "no") != "no"
        or tags.get("ford", "no") != "no"
    ):
        return False
    if tags.get("area") == "yes" or tags.get("junction") in {"roundabout", "circular"}:
        return False
    categories = ["hgv" if truck else "motorcar", "motor_vehicle", "vehicle", "access"]
    for key in tags:
        parts = key.split(":")
        if "conditional" in parts and parts[0] in {*categories, "oneway"}:
            return False
        if truck and parts[0] in {
            "maxweight",
            "maxaxleload",
            "maxheight",
            "maxwidth",
            "maxlength",
        }:
            return False
    oneway = next(
        (
            tags[key]
            for key in (
                "oneway:" + categories[0],
                "oneway:motor_vehicle",
                "oneway:vehicle",
                "oneway",
            )
            if key in tags
        ),
        "no",
    )
    if oneway not in (
        {"no", "0", "false", "-1", "reverse"}
        if reverse
        else {"no", "0", "false", "yes", "1", "true"}
    ):
        return False
    return next(
        (
            tags[k] in PUBLIC
            for cat in categories
            for k in (cat + ":" + suffix, cat)
            if k in tags
        ),
        True,
    )
