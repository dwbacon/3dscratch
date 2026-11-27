"""Asset loading: costumes, sounds, and compile-time texture data.

Dependency-free on purpose (no Pillow): a small PNG decoder covers textures and
bitmap costumes, SVG sizes are read from the root element, and WAV headers give
sound metadata.
"""

import hashlib
import re
import struct
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .errors import CompileError


# ---------------------------------------------------------------------------
# PNG
# ---------------------------------------------------------------------------

class Image:
    """Decoded RGBA8 image, rows top-to-bottom."""

    def __init__(self, width: int, height: int, rgba: bytearray):
        self.width = width
        self.height = height
        self.rgba = rgba

    def pixel(self, x: int, y: int) -> Tuple[int, int, int, int]:
        i = (y * self.width + x) * 4
        return self.rgba[i], self.rgba[i + 1], self.rgba[i + 2], self.rgba[i + 3]

    def resized(self, width: int, height: int) -> "Image":
        """Nearest-neighbour resize (keeps hard pixel-art edges)."""
        out = bytearray(width * height * 4)
        for y in range(height):
            sy = min(self.height - 1, (y * self.height) // height)
            for x in range(width):
                sx = min(self.width - 1, (x * self.width) // width)
                si = (sy * self.width + sx) * 4
                di = (y * width + x) * 4
                out[di:di + 4] = self.rgba[si:si + 4]
        return Image(width, height, out)

    def crop(self, x: int, y: int, width: int, height: int) -> "Image":
        if x < 0 or y < 0 or x + width > self.width or y + height > self.height:
            raise CompileError(f"crop {x},{y} {width}x{height} is outside the {self.width}x{self.height} image")
        out = bytearray(width * height * 4)
        for row in range(height):
            si = ((y + row) * self.width + x) * 4
            out[row * width * 4:(row + 1) * width * 4] = self.rgba[si:si + width * 4]
        return Image(width, height, out)


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def decode_png(data: bytes) -> Image:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise CompileError("not a PNG file")
    pos = 8
    width = height = bit_depth = color_type = interlace = None
    palette = b""
    trns = b""
    idat = bytearray()
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"PLTE":
            palette = chunk
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
    if width is None:
        raise CompileError("PNG has no IHDR chunk")
    if interlace:
        raise CompileError("interlaced PNGs are not supported; re-save without interlacing")
    if bit_depth != 8 and not (color_type == 3 and bit_depth in (1, 2, 4)):
        raise CompileError(f"PNG bit depth {bit_depth} is not supported (use 8-bit)")

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise CompileError(f"PNG color type {color_type} is not supported")
    raw = zlib.decompress(bytes(idat))

    if color_type == 3 and bit_depth < 8:
        stride = (width * bit_depth + 7) // 8
        bpp = 1
    else:
        stride = width * channels
        bpp = channels

    rows: List[bytearray] = []
    prev = bytearray(stride)
    i = 0
    for _ in range(height):
        ftype = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        if ftype == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 0xFF
        elif ftype == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif ftype == 3:
            for x in range(stride):
                left = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif ftype == 4:
            for x in range(stride):
                left = line[x - bpp] if x >= bpp else 0
                up_left = prev[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + _paeth(left, prev[x], up_left)) & 0xFF
        elif ftype != 0:
            raise CompileError(f"bad PNG filter type {ftype}")
        rows.append(line)
        prev = line

    out = bytearray(width * height * 4)
    for y, line in enumerate(rows):
        for x in range(width):
            o = (y * width + x) * 4
            if color_type == 6:
                out[o:o + 4] = line[x * 4:x * 4 + 4]
            elif color_type == 2:
                out[o:o + 3] = line[x * 3:x * 3 + 3]
                out[o + 3] = 255
            elif color_type == 0:
                g = line[x]
                out[o:o + 4] = bytes((g, g, g, 255))
            elif color_type == 4:
                g, a = line[x * 2], line[x * 2 + 1]
                out[o:o + 4] = bytes((g, g, g, a))
            else:  # palette
                if bit_depth == 8:
                    idx = line[x]
                else:
                    per_byte = 8 // bit_depth
                    byte = line[x // per_byte]
                    shift = (per_byte - 1 - x % per_byte) * bit_depth
                    idx = (byte >> shift) & ((1 << bit_depth) - 1)
                r, g, b = palette[idx * 3:idx * 3 + 3]
                a = trns[idx] if idx < len(trns) else 255
                out[o:o + 4] = bytes((r, g, b, a))
    return Image(width, height, out)


def encode_png(image: Image) -> bytes:
    raw = bytearray()
    for y in range(image.height):
        raw.append(0)
        raw += image.rgba[y * image.width * 4:(y + 1) * image.width * 4]

    def chunk(ctype: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + ctype + body + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", image.width, image.height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def png_size(data: bytes) -> Tuple[int, int]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise CompileError("not a PNG file")
    return struct.unpack(">II", data[16:24])


# ---------------------------------------------------------------------------
# SVG / WAV metadata
# ---------------------------------------------------------------------------

_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def svg_size(data: bytes) -> Tuple[float, float]:
    text = data[:4096].decode("utf-8", "replace")
    m = re.search(r"<svg\b[^>]*>", text, re.S)
    if not m:
        return (96.0, 100.0)
    tag = m.group(0)

    def attr(name: str) -> Optional[float]:
        am = re.search(rf'\b{name}\s*=\s*["\']\s*({_NUM})(?:px)?\s*["\']', tag)
        return float(am.group(1)) if am else None

    w, h = attr("width"), attr("height")
    if w is not None and h is not None:
        return (w, h)
    vb = re.search(r'viewBox\s*=\s*["\']([^"\']+)["\']', tag)
    if vb:
        parts = [float(p) for p in re.findall(_NUM, vb.group(1))]
        if len(parts) == 4:
            return (parts[2], parts[3])
    return (96.0, 100.0)


def wav_info(data: bytes) -> Tuple[int, int]:
    """Return (sample_rate, sample_count) for a PCM/ADPCM WAV."""
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise CompileError("not a WAV file")
    pos = 12
    rate = 22050
    block_align = 2
    channels = 1
    bits = 16
    frames = 0
    while pos + 8 <= len(data):
        cid = data[pos:pos + 4]
        (size,) = struct.unpack("<I", data[pos + 4:pos + 8])
        body = data[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            _fmt, channels, rate, _byte_rate, block_align, bits = struct.unpack("<HHIIHH", body[:16])
        elif cid == b"data":
            frames = size // max(1, block_align)
        pos += 8 + size + (size & 1)
    return rate, frames


# ---------------------------------------------------------------------------
# Asset store
# ---------------------------------------------------------------------------

class AssetStore:
    """Resolves asset paths and keeps the bytes that go into the .sb3."""

    def __init__(self, search_dirs: List[Path]):
        self.search_dirs = search_dirs
        self.files: Dict[str, bytes] = {}  # md5ext -> bytes
        self._image_cache: Dict[Path, Image] = {}

    def resolve(self, path: str, node=None) -> Path:
        p = Path(path)
        if p.is_absolute():
            if p.exists():
                return p
        else:
            for base in self.search_dirs:
                candidate = (base / p)
                if candidate.exists():
                    return candidate.resolve()
        searched = ", ".join(str(d) for d in self.search_dirs)
        raise CompileError(f"asset not found: {path!r} (searched {searched})", node)

    def add(self, content: bytes, ext: str) -> Tuple[str, str]:
        asset_id = hashlib.md5(content).hexdigest()
        md5ext = f"{asset_id}.{ext}"
        self.files[md5ext] = content
        return asset_id, md5ext

    def costume(self, path: Path, name: str, center: Optional[Tuple[float, float]] = None) -> dict:
        content = path.read_bytes()
        ext = path.suffix.lower().lstrip(".")
        if ext == "svg":
            w, h = svg_size(content)
            resolution = 1
        elif ext == "png":
            w, h = png_size(content)
            # Scratch 3 bitmaps are stored at 2x; a resolution-1 PNG is drawn at
            # full pixel size which is what pixel-art authors expect.
            resolution = 1
        elif ext in ("jpg", "jpeg"):
            raise CompileError(f"{path.name}: JPEG costumes are not supported; convert to PNG")
        else:
            raise CompileError(f"{path.name}: unsupported costume type .{ext} (use .svg or .png)")
        if center is None:
            center = (w / 2, h / 2)
        asset_id, md5ext = self.add(content, ext)
        return {
            "name": name,
            "bitmapResolution": resolution,
            "dataFormat": ext,
            "assetId": asset_id,
            "md5ext": md5ext,
            "rotationCenterX": center[0],
            "rotationCenterY": center[1],
        }

    def sound(self, path: Path, name: str) -> dict:
        content = path.read_bytes()
        ext = path.suffix.lower().lstrip(".")
        if ext == "wav":
            rate, count = wav_info(content)
        elif ext == "mp3":
            rate, count = 44100, 0  # the VM decodes MP3 itself; these are hints only
        else:
            raise CompileError(f"{path.name}: unsupported sound type .{ext} (use .wav or .mp3)")
        asset_id, md5ext = self.add(content, ext)
        return {
            "name": name,
            "assetId": asset_id,
            "dataFormat": ext,
            "format": "",
            "rate": rate,
            "sampleCount": count,
            "md5ext": md5ext,
        }

    def image(self, path: Path) -> Image:
        if path not in self._image_cache:
            ext = path.suffix.lower()
            if ext != ".png":
                raise CompileError(f"{path.name}: textures must be PNG files")
            self._image_cache[path] = decode_png(path.read_bytes())
        return self._image_cache[path]


def rgb_int(r: int, g: int, b: int) -> int:
    return (r << 16) | (g << 8) | b


def image_to_colors(image: Image, transparent: int = -1, alpha_cutoff: int = 128) -> List[int]:
    """Flatten to 0xRRGGBB ints, row-major from the top-left pixel.

    Pixels whose alpha is below `alpha_cutoff` become `transparent` so engines
    can skip them (useful for sprite sheets drawn with pen).
    """
    out = []
    data = image.rgba
    for i in range(0, len(data), 4):
        if data[i + 3] < alpha_cutoff:
            out.append(transparent)
        else:
            out.append((data[i] << 16) | (data[i + 1] << 8) | data[i + 2])
    return out
