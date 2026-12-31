"""99c, one small anchored cabin boat across the open channel.

An optional source for the private Voyager study. Use the same EYE, START,
LENS and sea99.height_at on each chunk. See Company.md for chart uncertainty.
"""
from importlib.util import module_from_spec, spec_from_file_location

from . import near101, vessels


# One fixed layout in the House survey frame. The lens does not move the boat.
_BOAT = dict(kind="weekender", x=260., y=-117., heading=146.,
             role="company", variant=1, phase=2.17)


def _farm_corner(x, y, length):
    """Small inset on the blue side of the Farm Cove buoy turn, for artwork."""
    margin = min(x-225., 305.-x, y+183., -83.-y)
    if length <= 15. and margin >= 16. + .54*length:
        return "Farm Cove | west corner, chart estimate", margin
    return None, None


def build(eye, aim, lens, *, height_at, studio, light_scale=.54):
    """Build once after sea99. Registers the body and the k/24 studio tick."""
    near101._voyager()
    if not callable(height_at):
        raise TypeError("Pass the active sea99.height_at sampler")

    # vessels owns a module-level fleet. Give this single chart patch its own
    # copy so the station checks and near101 retain their original functions.
    # Only the placement polygon differs. Use the usual locked replay, boat
    # size, sea bounds, geometry, fixtures, rigid motion and sightline report.
    spec = spec_from_file_location(__name__+"._west", vessels.__file__)
    fleet = module_from_spec(spec)
    spec.loader.exec_module(fleet)
    fleet._zone = _farm_corner
    row = _BOAT.copy()
    loa = vessels._TYPES[row["kind"]].length
    earlier = vessels._zone(row["x"], row["y"], loa)
    report = fleet.build(eye, aim, lens, layout=[row], height_at=height_at,
                         studio=studio, start_frame=0., fps=24.,
                         light_scale=light_scale, practicals=False)
    report["original_inset"] = list(earlier)
    report["notes"].append(
        "Western Farm Cove by eye from NSW-NYE26-study.jpg. Outside the "
        "earlier fleet's small inset. No surveyed placement or clearance.")
    for sightline in report["initial"]:
        p = sightline["projection"]
        if (not p or not p["visible"] or not p["clear"]
                or p["rect"][2] > .24 or p["mast"][0] > .24):
            report["notes"].append(
                "Check framing before use. The hull or pole may leave the left margin.")
    return report
