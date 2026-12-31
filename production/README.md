# Reading the production source

Start in [native167](lab/landmarks/native167/), the native 1920 × 1080 print. Each folder is a scene. The numbers on modules identify production passes. A later pass often imports the earlier camera or geometry and changes only the light.

- **The clock.** The edit runs at 24 fps. For seconds 4 through 13, the digit is `14 - frame // 24`. The reveal starts at frame 336. Several scenes keep their original local clocks. For instance, [the New York driver](lab/landmarks/native167/square/expose.py) subtracts 72 from the film frame before setting the scene frame.
- **The model.** [positions.json](lab/landmarks/skyshot/positions.json) stores metres. Each cell holds x, y, z, size index and section. [cells05.py](lab/landmarks/square/cells05.py) builds the three optical sizes. Read [assembly03.py](lab/landmarks/square/assembly03.py) for instancing, then look for `coverage` in [drum02.py](lab/landmarks/square/shot/drum02.py). The two masks are computed once from the camera direction near the middle of the shot.
- **The courtyard and reveal.** The original workers unpacked separate snapshots. [The stage index](stages/index.json) maps each setup's imports to source files here. Identical modules share one copy. Start with the method names in [plan.py](lab/landmarks/native167/court/plan.py). The last setup is `assembled02`, with entry point `nextstreet.run`.
- **The sound.** [roof09.py](roof09.py) describes the later mix. The opening uses the [arrival scripts](lab/landmarks/arrival/). At 48 kHz each picture spans 2,000 stereo sample pairs. A changed voice can be checked against exact picture boundaries.
- **The finish.** [master167.py](lab/landmarks/print167/master167.py) assembles the parallel renders. [patch168.py](lab/landmarks/print167/patch168.py) replaces the affected segments after the wall correction.

These are working production modules preserved for reading. Importing some starts a worker task or checks for specific hardware. They assume Blender 5.3.1, Cycles, a configured cloud GPU, project-relative paths and exact asset checksums. The map extracts, texture maps, audio files, simulation caches, source archives, checksummed render inputs and orchestration environment are external. Use the [editable study](../study.py) to experiment independently.

The worker launchers adapted provider checks at staging time. Some raw source files still refer to different providers. The production modules are for tracing the implementation. Neither top-level example uses those launchers.
