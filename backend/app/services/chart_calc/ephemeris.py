"""Loads the JPL ephemeris kernel and timescale once per process.

Loading a .bsp kernel is expensive (tens of ms of disk I/O + parsing) —
every other chart_calc module depends on this being a singleton, never
re-loaded per request.
"""

from functools import lru_cache
from pathlib import Path

from skyfield.api import Loader
from skyfield.jpllib import SpiceKernel
from skyfield.timelib import Timescale

from app.core.config import get_settings


@lru_cache
def _loader() -> Loader:
    settings = get_settings()
    data_dir = Path(settings.chart.ephemeris_data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    return Loader(str(data_dir), verbose=False)


@lru_cache
def get_ephemeris() -> SpiceKernel:
    settings = get_settings()
    return _loader()(settings.chart.ephemeris_kernel)


@lru_cache
def get_timescale() -> Timescale:
    return _loader().timescale()
