"""A front-facing cut through the film's crystal layout. Standard Python 3.10+."""
import json
from math import hypot, sin, pi
from pathlib import Path

LAYOUT = Path(__file__).resolve().parent / "production/lab/landmarks/skyshot/positions.json"
FPS = 24
CUT = 24


def distance(x, y, digit):
    """Negative inside a stroke. Coordinates are in ball radii, positive y up."""
    if digit == 8:
        top = abs(hypot(.953*x, y-.231)-.232)-.098
        bottom = abs(hypot(.922*x, y+.237)-.247)-.100
        return min(top, bottom)
    if digit == 7:
        cap = max(abs(x+.014)-.363, abs(y-.442)-.105)
        h = max(0, min(1, (.419-y)/.975))
        spine = .218-.427*h-.031*sin(pi*h)
        leg = max(abs(x-spine)-(.118-.012*h), y-.442, -.552-y)
        return min(cap, leg)
    raise ValueError("Choose 8 or 7")


def cells():
    layout = json.loads(LAYOUT.read_text(encoding="utf8"))
    radius = layout["radius"]
    for x, depth, z, size, section in layout["cells"]:
        def power(digit):
            if -depth/radius <= .5:
                return 0.
            d = distance(x/radius, z/radius, digit)
            return min(1., max(0., .5-d/.0175))
        yield (x, depth, z), size, power(8), power(7)


if __name__ == "__main__":
    table = list(cells())
    assert len(table) == 5280
    assert all(0 <= a <= 1 and 0 <= b <= 1 for _, _, a, b in table)
    for index, digit in enumerate((8, 7), start=2):
        count = sum(cell[index] > .5 for cell in table)
        assert 0 < count < len(table)//2
        print(f"{digit} uses {count} crystals above half power")
    print("First frame of 7 in the film:", 144 + CUT)
