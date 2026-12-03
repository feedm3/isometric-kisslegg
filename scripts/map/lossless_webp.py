"""Lossless atlas artwork, including RGB samples beneath fully transparent pixels."""


def save_lossless_webp(image, path):
    if image.mode != "RGBA":
        image = image.convert("RGBA")
    image.save(path, format="WEBP", lossless=True, exact=True, method=6)
