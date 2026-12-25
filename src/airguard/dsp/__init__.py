"""Signal processing: SVD clutter removal, 2D Range-Doppler, and CFAR detection.

Owner: @PasserineVKK.
"""

from airguard.dsp.range_doppler import (
    RangeDopplerMap,
    RangeDopplerSpectrum,
    range_doppler,
    range_doppler_axes,
    range_doppler_spectrum,
)

__all__ = [
    "RangeDopplerMap",
    "RangeDopplerSpectrum",
    "range_doppler",
    "range_doppler_axes",
    "range_doppler_spectrum",
]
