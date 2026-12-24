"""Python agent interface. pframes handles integrations, Blood compares pixels."""
import ctypes as ct
from functools import lru_cache
import os
import subprocess

import numpy as np
import pframes
from pframes import (
    Config, MODEL_TIERS, Observation, ObservationRecord, Region, SYSTEM_PROMPT,
    cache_breakpoint, config_hash, image_tokens, resized_size, text_tokens,
)

__all__ = [
    "Config", "Encoder", "MODEL_TIERS", "Observation", "ObservationRecord", "Region",
    "SYSTEM_PROMPT", "cache_breakpoint", "config_hash", "image_tokens", "resized_size",
    "text_tokens", "install",
]


@lru_cache(maxsize=1)
def _kernel(path):
    lib = ct.CDLL(path)
    fn = lib.platelet_mask
    fn.argtypes = [ct.c_void_p, ct.c_size_t] * 3 + [ct.c_uint64] * 4 + [ct.c_double, ct.c_uint64]
    fn.restype = ct.c_uint8
    return fn


def _mask(self, cur, ref=None):
    config = self.cfg
    ref = self.belief if ref is None else ref
    if cur.ndim != 3 or ref is None or ref.shape != cur.shape or cur.shape[2] != 3 or cur.dtype != np.uint8 or ref.dtype != np.uint8:
        raise ValueError("Platelet requires equally sized RGB8 frames")
    height, width, _ = cur.shape
    legacy = config.detector == "legacy"
    options = [width, height, config.tile, config.pixel_threshold if legacy else config.belief_max_err,
               config.belief_tile_mean_err, config.min_changed_pixels if legacy else 0]
    rows = (height + config.tile - 1) // config.tile
    cols = (width + config.tile - 1) // config.tile
    library = os.environ.get("PLATELET_LIBRARY")
    if library:
        previous, current = np.ascontiguousarray(ref), np.ascontiguousarray(cur)
        output = np.empty((rows, cols), dtype=np.bool_)
        ok = _kernel(library)(previous.ctypes.data, previous.nbytes, current.ctypes.data,
                              current.nbytes, output.ctypes.data, output.nbytes, *options)
        if ok != 1:
            raise ValueError("Platelet rejected detector inputs")
        return output
    exe = os.environ.get("PLATELET_BIN", "platelet")
    result = subprocess.run(
        [exe, "tiles", *map(str, options)], input=ref.tobytes() + cur.tobytes(),
        capture_output=True, check=True,
    )
    return np.frombuffer(result.stdout, dtype=np.bool_).reshape(rows, cols).copy()


class Encoder(pframes.Encoder):
    """Use the native Blood detector with pframes' public encoder interface."""
    _changed_tiles = _mask


def install():
    """Opt in to native detection for all pframes clients in this Python process."""
    if pframes.__version__ != "0.2.0":
        raise RuntimeError("The Platelet adapter requires pframes 0.2.0")
    pframes.Encoder._changed_tiles = _mask


def main():
    from pframes.cli import main as cli
    install()
    cli()
