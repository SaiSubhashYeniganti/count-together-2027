"""Two lighting adjustments to the 166 New York proof, with the same camera."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fac166 as scene
from mathutils import Vector


class Square(scene.Square):
    def __init__(self):
        super().__init__()
        # Feather the existing west area light across the near shoulder.
        # The office wall is now behind its emitting plane. Keep reflection
        # visibility on for both the mast and the separate practicals.
        west = self.rim[0][0]
        target = Vector((0.,-1.846,3.413))
        west.rotation_euler = (target-west.location).to_track_quat('-Z','Y').to_euler()


class Lamps(scene.Lamps):
    def step(self,j):
        # The original circuit adds held glints and the count *after* this
        # dimmer. Only the outer fill eases down during Seven.
        old = self.fixed
        try:
            self.fixed = old*(1.-.267*scene.st.e(j,96.,110.)*self.shoulder)
            return super().step(j)
        finally:
            self.fixed = old


if __name__=='__main__':
    scene.JOBS = dict(fac166polish=[109],fac166a=list(range(72,96)),
                      fac166b=list(range(96,120)))
    scene.Square = Square
    scene.Lamps = Lamps
    scene.main()
