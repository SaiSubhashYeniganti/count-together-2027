# Count Together · New Year 2027

**[Watch the 18-second film on X](https://x.com/saiyeniganti/status/2138326612328538321)** · [Make your own version](PROMPT.md) · [Explore the production code](production/) · [Film credits](CREDITS.md)

*The film contains flashing lights and a bright transition.*

What makes you join a countdown halfway through? You hear someone say eight, and you already know your next line.

I made this short with GPT-6.3 Astra, Python and Blender. The camera starts on Sydney Harbour. By the time you hear four, you're looking up between apartment balconies. The crowd gets closer with every cut.

## Try it with a coding agent

> Read [PROMPT.md](PROMPT.md) in https://github.com/SaiSubhashYeniganti/count-together-2027. Help me make a countdown that starts somewhere the world recognises and ends somewhere I recognise. Ask me about those two places, then show me how the camera gets from one to the other.

## How do you put an 8 on a moving sphere?

The Times Square Ball gets two seconds of screen time. It has **5,280 individually controlled crystal positions**. Imagine shining a stencil onto the front of the ball. At each crystal, sample how much of that stencil covers it. Store the answer on the crystal. Now you can lower the ball and the number travels with it.

[**countdown.py**](countdown.py) gives you the coordinates and the strokes for both digits. Run it with Python 3.10+ to count how many crystals cross half brightness. No packages or accounts needed.

```sh
python3 countdown.py
```

[**study.py**](study.py) builds an editable Blender study using the same coordinates. From a fresh clone, with Blender 5.3.1 on your path, run

```sh
blender -b --factory-startup --python-exit-code 1 -P study.py
```

This example has been syntax-checked but has not yet been run in Blender. It creates a project file without rendering a movie.

Open `countdown.blend`, choose the **Eight into seven** scene, switch to camera view and Material Preview, then scrub from frame 24 to 25. Try changing the width of the 7 in `distance()`. Move the old blend file before building again. The example uses flat discs, a fixed front view and one sample per disc. The production model uses optical assemblies and samples each crystal 41 times.

## Follow the film through the code

Times are elapsed seconds. Frame numbers start at zero. The first four seconds let the harbour settle before the first voice.

| Time | Frames | What to look for | Start here |
|---|---|---|---|
| 0–5 | 0–119 | Sydney · 10 lands on the sails | [Harbour](production/lab/landmarks/native167/bay/rail167.py) · [Water](production/lab/landmarks/sails/finish166/water166.py) |
| 5–6 | 120–143 | Dubai · 9 climbs into the skyline | [Tower and light](production/lab/landmarks/native167/dune/dubai.py) |
| 6–8 | 144–191 | New York · 8 and 7 travel with the ball | [Crystal coverage](production/lab/landmarks/square/shot/drum02.py) · [Light levels](production/lab/landmarks/square/shot/fac166.py) |
| 8–10 | 192–239 | London · 6 and 5 through an opening window | [Wheel](production/lab/landmarks/hungerford/wheel.py) · [Window](production/lab/landmarks/native167/london/burnish167.py) |
| 10–14 | 240–335 | Courtyard · 4 to 1, a party horn and an upward tilt | [Seven setups](production/lab/landmarks/native167/court/plan.py) · [Wall finish](production/lab/landmarks/native167/court/plaster168.py) |
| 14–18 | 336–431 | The sky opens up for 2027 | [Reveal](production/lab/landmarks/native167/sky/reveal.py) · [Lettering](production/lab/landmarks/native167/sky/lettering.py) |

### Three things to borrow

1. **Give the cut a direction.** Watch the edge of the London window as the panel slides. The opening in the courtyard finishes the gesture. Try cutting three frames earlier and watch where your eye goes.
2. **Let a mistake belong to the crowd.** At two, a party horn arrives early. Focus leaves the number for a moment. During that focus pull, an earlier plaster treatment used to show through. Compare the wall on three with the wall on two. This is why material checks need motion.
3. **Give strangers the same beat.** Start with one voice you can pick out. Let the others arrive with slightly different attacks. Keep a one-second pulse across the changes in distance. Read [how the opening was mixed](production/lab/landmarks/arrival/wake10.py) and [how one sound was removed](production/lab/landmarks/arrival/clean167.py).

## What you can rebuild

The two scripts at the top are self-contained with the included layout. The [production directory](production/README.md) is a source study covering all six sequences, the sound edit and final assembly. The original cloud jobs depended on external assets, archived frame sequences and worker configuration. A fresh clone cannot render the complete film on its own.

[MIT license](LICENSE) for the original code. The film and third-party materials retain their separate rights.
