"""Carry an edit made on a reduced picture onto the full-size photo (the owner's PhotoLab engine).

OpenCV is an optional extra: importing this package never imports it; `run` does, on use.
"""

import importlib.util


def available() -> bool:
    """True when OpenCV can be imported (checked without importing it)."""
    return importlib.util.find_spec("cv2") is not None


def run(original, reference, out, *, generated_details=True, preview=None) -> dict:
    """Fit `reference` (the edited, usually smaller picture) onto `original`, write `out`.

    Needs: two image files Pillow can open (PNG or JPEG here; an embedded ICC profile is converted
    to sRGB, anything else is read as sRGB; EXIF rotation is applied; at most MAX_PIXELS in
    ai_transfer_v2_common); `out` (and `preview`) must end in .png/.jpg/.jpeg, must not exist yet
    and must differ from the inputs (FileExistsError / ValueError otherwise). The output is 8-bit
    sRGB at the original's pixel size. No audit file and no mask .npz are needed. A pair whose
    scenes do not match is refused with ValueError. Returns transfer()'s record dict.
    """
    from . import ai_transfer_v2
    return ai_transfer_v2.transfer(original, reference, out, preview,
                                   generated_details=generated_details)
