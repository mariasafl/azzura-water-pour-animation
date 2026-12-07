# Azzura Water Pour Animation

An original Blender product-style water-pour animation.

## Files

- `azzura_water_pour_muted.mp4` — final 4-second, 640×640, 24 fps H.264 video without audio.
- `azzura_water_pour.png` — still preview.
- `create_azzura_water_pour.py` — Blender scene and render script.

## Re-render

Requires Blender 5.3 or later and FFmpeg.

```sh
blender --background --python create_azzura_water_pour.py
```

The script saves the still image beside itself and the animation frames in `/tmp/azzura_water_pour_frames/`. To encode a silent MP4:

```sh
ffmpeg -framerate 24 -i /tmp/azzura_water_pour_frames/frame_%04d.png \
  -c:v libx264 -crf 18 -pix_fmt yuv420p -an azzura_water_pour_muted.mp4
```
