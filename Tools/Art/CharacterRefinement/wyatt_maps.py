"""Convert Wyatt's Blender maps for the project's M_Hunk_Cel instances (NumPy, OpenCV)."""

import json
from pathlib import Path

import cv2
import numpy as np

root = Path(__file__).resolve().parents[3] / "SourceArt/Generated/Wyatt"
data = json.loads((root / "model.json").read_text())
outputs = {}


def save(region, key, pixels):
    name = f"T_Wyatt_{region}_{key}"
    if not cv2.imwrite(str(root / (name + ".png")), pixels):
        raise OSError(f"Could not write {name}")
    outputs.setdefault(region, {})[key] = name


def resize(img, size):
    return cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)


for source, region in data["maps"].items():
    surface, strength = {
        "Cloth": ("Weft.png", 0.8),
        "Face": ("Wyatt - Face Surface.png", 1.2),
        "Cable": ("Loom - Surface.png", 1.45),
        "Hair": ("Wyatt - Hair Surface.png", 1.0),
    }[region]
    base = cv2.imread(str(root / source))
    # Preserve face and clothing detail. The scalar response can use a smaller mip.
    save(region, "BaseColor", resize(base, 2048) if region == "Hair" else base)
    metal, height, rough = cv2.split(cv2.imread(str(root / surface)))
    save(region, "Roughness", resize(rough, 1024))
    if metal.max():
        save(region, "Metallic", resize(metal, 1024))
    z = resize(height, 2048).astype(np.float32) / 255
    # Unreal tangent space uses a downward texture V axis.
    y, x = np.gradient(-strength * z)
    xyz = np.stack([np.ones_like(z), y, x], axis=-1)
    xyz /= np.linalg.norm(xyz, axis=-1, keepdims=True)
    save(region, "Normal", np.rint(127.5 + 127.5 * xyz).astype("uint8"))

tile = np.zeros((8, 8, 5))
for i, rgba in enumerate(data["palette"].values()):
    tile[7 - i // 8, i % 8] = rgba
rgb = tile[:, :, 2::-1]
tile[:, :, :3] = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
atlas = np.rint(tile.repeat(32, 0).repeat(32, 1).clip(0, 1) * 255).astype("uint8")
save("Trim", "BaseColor", atlas[:, :, :3])
save("Trim", "Roughness", atlas[:, :, 3])
save("Trim", "Metallic", atlas[:, :, 4])
(root / "textures.json").write_text(json.dumps(outputs, indent=2))
