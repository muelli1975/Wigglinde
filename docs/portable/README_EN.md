# Wigglinde 1.2

[Deutsch](README_DE.md)

Convert aligned full SBS images to wiggle animations or numbered frame sequences.

## Requirements and startup

Extract the entire package into a writable folder. On Windows, run `Wigglinde.exe`. On macOS open the app in the extracted folder. On Linux run `./Wigglinde`.

## First steps

1. Select a single image or an image folder. Only images directly inside the
   selected folder are processed; subfolders are ignored.
2. Use an output folder beside the input or select a custom output folder.
3. Choose format, size, frame rate and cycle duration.
4. Choose **LAS2-H** (default) or **IGEV++ Middlebury**.
5. Optionally enable **Also save depth maps**.
6. Choose CPU or a graphics adapter and click **Start**.

Input must be Full-SBS: the normal-width left half followed by the right half.
Wigglinde does not align images, swap views, crop the source or adjust convergence.
Still images can be JPEG, PNG, TIFF, BMP, WebP or AVIF. The model uses an 8-bit
working copy of 16-bit PNG and TIFF sources. Transparency is composited on white. EXIF orientation and embedded colour profiles are respected.

First-launch defaults: **LAS2-H, MP4, 720p, 30 fps, two-second cycle and CPU**.
Smaller inputs are not enlarged. Aspect ratio and full image borders are preserved;
images are reduced with Lanczos before depth estimation.

## Controls

### Animation output

| Format | Maximum size | Frame rate | Playback |
| --- | --- | --- | --- |
| MP4 | 720 / 1080 / 1440 / 2160 pixels high | 30 / 60 fps | Selectable cycle count (default: 5) |
| AVIF | 720 / 1080 / 1440 / 2160 pixels high | 30 / 60 fps | Infinite loop; quality 60, 4:2:0 |
| GIF | 512 / 640 / 800 / 1024 pixels on the long edge | 10 / 15 / 20 / 25 fps | Infinite loop |
| PNG sequence | 720 / 1080 / 1440 / 2160 pixels high | 30 / 60 fps | One numbered cycle |

Size and frame rate are remembered separately for each format; cycle duration is shared.
Cycle duration is adjustable from 0.5 to 30 seconds. Motion is sinusoidal, without
a duplicated final endpoint. The return path and repeated cycles reuse the same
rendered views. MP4 uses H.264 CRF 18/slow; GIF uses a shared palette for the whole
cycle. Odd MP4 dimensions are padded by at most one black row/column, without cropping.

LAS2-H is the established default and uses four fixed iterations. IGEV++ Middlebury
uses sixteen fixed iterations and is a slower alternative for difficult structures,
such as railings. Results depend on the photograph; neither model is always better.
CPU uses Float32; GPU uses a separate mixed Float16/Float32
model, retaining selected normalization, probability, summation and sampling operations
in Float32. **RVS renders on CPU in both modes**, using Precision 1, RGB and
Simple blending with factor 5. Independent views run in parallel within CPU and memory limits.

Large images require more memory. Mixed precision does not guarantee that 2160p fits
on every GPU. Memory errors do not silently change the selected device, model,
resolution or precision. Fine structures, occlusions, glass and reflections can
still produce doubled contours or transition artifacts.

AVIF defaults to 720p at 30 fps and loops continuously.

## Input and output

For Full-SBS photos with an odd width, only the center column is omitted. Both views keep their outer edges and have equal widths.

### Output and depth maps

The default destination is `output` beside the selected image or inside the selected
image folder. A custom destination can be used instead.

| Folder | Contents |
| --- | --- |
| `wiggle` | MP4, GIF, AVIF or a folder for each PNG sequence |
| `depth_maps` | Optional left/right 16-bit PNG depth maps and scale metadata |
| `_temp` | Temporary working files, removed after processing |

Names retain the original stem, for example `Image_wiggle_30fps_720p_las2-h.mp4`, without
source-folder prefixes. Suffixes are lowercase. The fixed model suffix is `las2-h` or `igev-middlebury`,
including GIFs, PNG-sequence folders and depth maps, so both model results can coexist.
For example: `Image_depth_720p_igev-middlebury_left.png`.
Finished animations are replaced
only after a successful export. **Cancel** stops processing; completed files remain.
Originals are never changed. An empty `_temp` folder is removed as well.

**Also save depth maps** uses the already calculated maps, without another model run.
Each map belongs to its corresponding left/right image half at the processing size.
Both share a linear scale: white is near, black is far. They contain **relative
disparity, not distance in metres**. A JSON companion records the scale, decoding formula, model, iteration count,
precision and processing device. No lenticular print preparation is included.

## Models and downloads

LAS2-H and IGEV++ Middlebury process the two views. After switching models, compare depth maps and motion along object boundaries.

## Settings and data

Personal settings are stored in `settings.json`. Videos and animations are saved in `wiggle/`, with one folder ending in `_png` per PNG sequence. Keep each pair of depth maps and its JSON file together in `depth_maps/`. Processing uses `_temp/`.

## Keyboard shortcuts

Use Tab and Shift+Tab to move between controls. Space toggles a focused checkbox.

## Troubleshooting

If output is missing, check the destination path and free space first. If edges are displaced, check that both views are full width and in the correct order.

## Licenses and sources

The original program code and documentation use the [MIT license](LICENSE.txt). Third-party components and models retain their respective terms.

See `licenses/` for notices.

[Project page](https://github.com/muelli1975/Wigglinde)
