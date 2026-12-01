"""Static scenery pages share the map camera and contain only their painted rectangle."""


def save_tile(image, out, left, top, density):
    crop = image.getbbox()
    if not crop:
        return None
    out.mkdir(exist_ok=True)
    file = f"{left}_{top}.webp"
    image.crop(crop).save(out / file, lossless=True, method=4)
    return {
        "path": f"{out.name}/{file}",
        "left": left + crop[0] / density,
        "top": top + crop[1] / density,
        "width": (crop[2] - crop[0]) / density,
        "height": (crop[3] - crop[1]) / density,
    }
