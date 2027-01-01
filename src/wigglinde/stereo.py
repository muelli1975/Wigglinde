"""Rectified stereo geometry, with signed disparity in source-image pixels.

Convention: d = x_left - x_right. The right map contains the SAME signed
quantity at right-image coordinates; it is not a reversed optical-flow vector.
Larger disparities are closer, including when a convergence shift makes them
negative. No metric camera calibration is needed for interpolation on this line.
"""
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps


def working_rgb(source):
    """Use one sRGB conversion for diagnosis and inference, without changing geometry."""
    from PIL import ImageCms
    import io
    if getattr(source, "n_frames", 1) != 1:
        raise ValueError("Ein Einzelbild wählen. / Select a still image.")
    profile = source.info.get("icc_profile")
    image = ImageOps.exif_transpose(source)
    if image.mode.startswith("I;16"):
        image = image.convert("I").point(lambda v: v * (1.0 / 257) + 0.5).convert("L")
    if image.mode not in ("RGB", "RGBA", "L", "LA", "P", "1"):
        raise ValueError("RGB oder Graustufen erforderlich. / RGB or grayscale required.")
    # RGB16 PNG/TIFF samples are decoded by Pillow using their high bytes.
    if "A" in image.getbands() or "transparency" in image.info:
        rgba = image.convert("RGBA")
        image = Image.new("RGB", rgba.size, "white")
        image.paste(rgba, mask=rgba.getchannel("A"))
    else:
        image = image.convert("RGB")
    if profile:
        image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                          ImageCms.createProfile("sRGB"), outputMode="RGB")
    return image


@dataclass
class StereoScene:
    left: np.ndarray
    right: np.ndarray
    left_disparity: np.ndarray
    right_disparity: np.ndarray

    def __post_init__(self):
        if self.left.shape != self.right.shape or self.left.ndim != 3 or self.left.shape[2] != 3:
            raise ValueError("Zwei gleich große RGB-Halbbilder erforderlich.")
        if self.left.dtype != np.uint8 or self.right.dtype != np.uint8:
            raise ValueError("RGB-Bilder mit 8 Bit pro Kanal erforderlich.")
        if self.left_disparity.shape != self.left.shape[:2] or self.right_disparity.shape != self.left.shape[:2]:
            raise ValueError("Disparitätskarten müssen zur unskalierten Bildgröße passen.")
        self.left_disparity = self.left_disparity.astype(np.float32, copy=False)
        self.right_disparity = self.right_disparity.astype(np.float32, copy=False)

    def save(self, path):
        np.savez_compressed(path, left=self.left, right=self.right,
                            left_disparity=self.left_disparity, right_disparity=self.right_disparity)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            return cls(**{key: data[key] for key in ("left", "right", "left_disparity", "right_disparity")})
