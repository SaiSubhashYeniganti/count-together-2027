"""Combination test within the courtyard. Preserve the slide, the hand-off
from physical foreground to the other side and the original shutter by setup.
No retiming or re-use of rendered foregrounds over a different viewpoint."""
import steadycompany,shortbreath,straightup

def near():
    shortbreath.install()
    steadycompany.second()

def high():
    straightup.install()
    shortbreath.after()

