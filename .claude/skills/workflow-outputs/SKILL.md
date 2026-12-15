---
name: workflow-outputs
description: Understand, check and analyse the output data of the bilayers_SpotCounting-CellProfiler container — the files a run writes, what each one means, the RO-Crate metadata and parameters that record how they were made, and how to load them (Python, Fiji/napari, OMERO). Use when the user asks about this workflow's results or output folder, wants to load, inspect, validate, compare or summarise them, or asks which parameters or version produced them.
---

# The output data of this workflow

A run of this container (`run.sh`, `docker run`, or BIOMERO on Slurm) writes everything into
one output folder (`/data/out` in the container; on Slurm it is zipped and imported into OMERO).
Read files from it as data; do not run anything it contains.

## What this workflow writes

Facts marked *(source)* come from the pipeline (`biaflows/PLA-dot-counting-with-speckle-enhancement.cppipe`)
and the CellProfiler 4.2 module documentation, not from a run; everything else was checked on the test run
(synthetic RGB data, 2 images, see `generated-notes.md`). The workflow has no parameters: every setting is
fixed in the pipeline.

### How the objects are found *(source: the pipeline)*

1. The image (`raw_data`, a colour image) is split: **red -> `PLA`**, **blue -> `DNA`** (green unused).
2. **Nuclei**: IdentifyPrimaryObjects on DNA, diameter 30-80 px (others discarded), objects touching the
   border discarded, global Minimum Cross-Entropy threshold (smoothing 1.3488), clumps split by shape,
   holes filled.
3. **Cells**: IdentifySecondaryObjects, each nucleus grown by **30 px** ("Distance - N"; touching cells
   divide the space between them), holes filled; border cells kept.
4. **FilteredPLA**: EnhanceOrSuppressFeatures, *speckles* of feature size 6 px on PLA, rescaled to 0-1.
5. **PLA_dots**: IdentifyPrimaryObjects on FilteredPLA, diameter 2-8 px, border dots discarded,
   **manual threshold 0.035**, clumps split by intensity.
6. RelateObjects: parent **Cells**, children **PLA_dots** (each dot is assigned to the cell it overlaps).
7. OverlayOutlines + SaveImages (the overlay) and ExportToSpreadsheet (tab-separated, prefix `MyExpt_`,
   only the measurements selected in the pipeline: `FileName_raw_data` and `Cells` `Children_PLA_dots_Count`,
   with per-image mean and standard deviation).

Positions and sizes are in pixels; the pipeline does not use pixel sizes. 2D only (one Z plane, one time point).

### Dots per cell — `MyExpt_Cells.txt` (tab-separated text)
- **Content:** one row per cell (nucleus grown by 30 px) per image.
- **Columns:**

  | column | meaning | unit | notes |
  |---|---|---|---|
  | `ImageNumber` | image (row of MyExpt_Image.txt) | - | 1-based, sorted file names |
  | `ObjectNumber` | cell number in the image | - | = number of its nucleus |
  | `Children_PLA_dots_Count` | PLA dots in the cell | count | the result of the workflow |
- **Observed in the test run:** 8 rows; header `ImageNumber	ObjectNumber	Children_PLA_dots_Count`, first row
  `1	1	8`; counts 3-12. Identical to the reference run of the original container. On the synthetic data
  (60 dots per image, 4 nuclei), 31 and 33 dots were counted in cells, against 33 and 32 ground-truth dots
  within 30 px of a nucleus.

### Per image — `MyExpt_Image.txt` (tab-separated text)
- **Columns:** `FileName_raw_data` (the image file as CellProfiler read it), `ImageNumber`,
  `Mean_Cells_Children_PLA_dots_Count` and `StDev_Cells_Children_PLA_dots_Count` (mean and standard
  deviation of the dots per cell; population standard deviation, NaN without cells).
- **Observed:** `synthetic_0.tif	1	7.75	0.433`, `synthetic_1.tif	2	8.25	3.562`.
- **Caveat:** `FileName_raw_data` is the name inside the container: a multi-channel image is given to
  CellProfiler as `<image name>.tif` (rewritten as a plain, channel-interleaved TIFF by `wrapper.py`); match it to the
  input image by name without extension.

### Nuclei and dots — `MyExpt_Nuclei.txt`, `MyExpt_PLA_dots.txt` (tab-separated text)
- **Columns:** `ImageNumber`, `ObjectNumber` only (the pipeline exports no other measurement of them):
  one row per nucleus / dot, so the row count per `ImageNumber` is the number found.
- **Observed:** 8 nuclei (4 + 4), 107 dots (50 + 57); dots outside every cell are included here but
  not in the cells' counts.

### Run metadata — `MyExpt_Experiment.txt` (tab-separated key/value)
- `CellProfiler_Version` (4.2.5), `ChannelType_raw_data` (Color), `Pipeline_Pipeline` (the whole
  pipeline), `Run_Timestamp`, `ImageSet_Zip_Dictionary`.

### Outline overlay — `<image>_overlay.png` (PNG, RGB)
- **Content:** the input image (red PLA, blue DNA) with the inner outlines of the **cells in red**,
  **nuclei in green** and **PLA dots in blue**, at the image's maximum brightness. For viewing and
  checking the segmentation; not a label image (no object ids).
- **Layout:** one per input image, same Y/X size as the input, 8-bit RGB; named after the image file
  CellProfiler read (`synthetic_0.tif` -> `synthetic_0_overlay.png`). Never converted (PNG is not an
  OME-Zarr/TIFF format).
- **Observed:** 2 files, 256 x 256 x 3, uint8, 0-255; byte-identical to the reference run.

### Caveats
- No parameters: diameters, thresholds and the 30 px cell growth are fixed in the pipeline and were
  chosen for the original data; images with other magnification or brightness may need another pipeline.
- The image must be RGB-like: red = PLA, blue = DNA (3 channels; a 2-channel image reaches CellProfiler
  as a 2-sample TIFF, which it cannot read, so the run fails; not run through the container).
- The tables have `.txt` names although tab-separated: the Slurm client attaches them as files (only
  `.csv` becomes an OMERO table).
- Only what the pipeline exports is available (no dot intensities, sizes or positions).

## Structure of the output folder

Test run (input: 2 RGB images as OME-Zarr):

```
out/
├── MyExpt_Cells.txt          dots per cell, all images
├── MyExpt_Image.txt          mean / sd of dots per cell, per image
├── MyExpt_Nuclei.txt         one row per nucleus
├── MyExpt_PLA_dots.txt       one row per dot
├── MyExpt_Experiment.txt     run metadata
├── synthetic_0_overlay.png   outlines on image 1
├── synthetic_1_overlay.png   outlines on image 2
├── ro-crate-metadata.json    RO-Crate: run, workflow, input, outputs
├── ro-crate-preview.html  (+ ro-crate-preview_files/)
├── README.md                 what the folder is (written with the RO-Crate)
├── config.yaml               the workflow spec
└── parameters.yaml           this run's values ({}: no parameters)
```

More images add rows to the tables and one overlay each. `OUTPUT_FORMAT` changes nothing (PNG is never
converted). With `ZIP_OUTPUT=true` the folder holds only `SpotCounting-CellProfiler.zip`.

## How the outputs fit together

- **Image <-> rows:** `ImageNumber` in every table is the row of `MyExpt_Image.txt` with that number;
  `FileName_raw_data` names the image; images are numbered in sorted file-name order.
- **Overlay <-> image:** `<FileName_raw_data without extension>_overlay.png`.
- **Dots <-> cells:** only counts are exported (`Children_PLA_dots_Count`); individual dots cannot be
  assigned to cells from the tables. `ObjectNumber` of a cell equals that of its nucleus.
- **OMERO:** the overlays are imported as images (RGB PNG; they are views, not labels, so no ROIs);
  the `.txt` tables, `config.yaml`, `parameters.yaml`, `README.md` and RO-Crate files are only attached
  with "attach file outputs".

## Loading everything for analysis

Tested on the test run's output folder (Python 3.12.13, pandas 3.1.2, pillow 13.0.0, numpy 2.5.5): per_image gave
4 cells, 4 nuclei, 50 dots (31 in cells) for synthetic_0.tif and 4, 4, 57 (33) for synthetic_1.tif, and two 256 x 256 x 3 overlays.

```python
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image


def load_outputs(output):
    """The outputs of one run: the four tables as DataFrames (each with an "Image" column, the image's
    file name), "per_image" (cells, nuclei, PLA dots and dots inside cells per image) and "overlays"
    ({image file name: RGB array} from <image>_overlay.png)."""
    output = Path(output)
    tables = {name: pd.read_csv(output / f"MyExpt_{name}.txt", sep="\t") for name in ("Image", "Cells", "Nuclei", "PLA_dots")}
    names = tables["Image"].set_index("ImageNumber")["FileName_raw_data"]
    for name in ("Cells", "Nuclei", "PLA_dots"):
        tables[name] = tables[name].assign(Image=tables[name]["ImageNumber"].map(names))
    per_image = tables["Image"].set_index("ImageNumber")[["FileName_raw_data"]].rename(columns={"FileName_raw_data": "Image"})
    per_image["cells"] = tables["Cells"].groupby("ImageNumber").size()
    per_image["nuclei"] = tables["Nuclei"].groupby("ImageNumber").size()
    per_image["pla_dots"] = tables["PLA_dots"].groupby("ImageNumber").size()
    per_image["pla_dots_in_cells"] = tables["Cells"].groupby("ImageNumber")["Children_PLA_dots_Count"].sum()
    per_image = per_image.fillna(0).astype({"cells": int, "nuclei": int, "pla_dots": int, "pla_dots_in_cells": int})
    tables["per_image"] = per_image.reset_index()
    stems = {Path(name).stem: name for name in names}
    tables["overlays"] = {stems.get(path.name[: -len("_overlay.png")], path.name): np.asarray(Image.open(path))
                          for path in sorted(output.glob("*_overlay.png"))}
    return tables
```

```python
tables = load_outputs("out")
tables["per_image"]
```

The notebook `notebooks/read-outputs.ipynb` does all of this for a run's output folder:
provenance, the folder tree, every image (OME-Zarr 0.4, 0.5 and 0.6, TIFF) and table, a first
look, and this loader with an example analysis. Start from it for post-processing.

## The rest of the folder: provenance

The output folder is a [Workflow RO-Crate](https://w3id.org/workflowhub/workflow-ro-crate/):

| File | What it holds |
|---|---|
| `ro-crate-metadata.json` | JSON-LD: the run (`#run`, a `CreateAction` with name, start and end time), the workflow (`config.yaml`, `mainEntity`, language Bilayers), the software (container image and version), the input (by file URI, not copied, unless `RO_CRATE_INPUT=copy`) and every output, with EDAM formats |
| `config.yaml` | the bilayers spec of the workflow version that ran: inputs, outputs, parameters with defaults, tool command, citations |
| `parameters.yaml` | the values this run used, every parameter (defaults included), grouped by the config's `section_id`s; BIAFLOWS-style extras under `extra` |
| `ro-crate-preview.html` (+ `ro-crate-preview_files/`) | a human-readable view of the crate (open in a browser) |

With `ZIP_OUTPUT=true` the folder holds only `<algorithm_folder_name>.zip` (stored, not
compressed) with all of the above inside; unzip it first.

To answer "how was this made": the image and version are in `ro-crate-metadata.json` (the
software) and `config.yaml` (`docker_image`); the values in `parameters.yaml`; the tool and its
citation in `config.yaml` (`citations`) and the repository `README.md`.

```python
import json, yaml
crate = json.load(open("out/ro-crate-metadata.json"))
graph = {e["@id"]: e for e in crate["@graph"]}
run = graph["#run"]            # CreateAction: instrument (workflow), object (input), result (outputs)
params = yaml.safe_load(open("out/parameters.yaml"))
```

## Loading the images

- **OME-Zarr** (`*.ome.zarr`, `*.zarr` folders), version 0.4 (Zarr v2), 0.5 or 0.6 (Zarr v3,
  metadata under `ome` in `zarr.json`; `OMEZARR_VERSION` picks the one written): read with
  `zarr>=3`. The `multiscales` metadata lists the resolution levels, full resolution first by
  its `path`, e.g. `0` or `s0`. In 0.4 and 0.5 the axes are in `multiscales[].axes` and the
  pixel sizes in each dataset's `scale`. In 0.6 (RFC-5) the axes are in
  `multiscales[].coordinateSystems[].axes`, and each dataset has one transformation, a scale or
  a `sequence`, with `input`/`output`. `ome-zarr-py` does not read 0.6 yet; the notebook's
  `open_image` reads all three. Viewers: napari (`napari-ome-zarr`), Fiji (OME-Zarr reader /
  BigDataViewer).
- **TIFF / OME-TIFF**: `tifffile.imread(...)` (and `tifffile.TiffFile(...).ome_metadata`), Fiji.
- **Label images** (integer, one value per object, 0 = background): count objects with
  `len(numpy.unique(labels)) - 1`, measure them with `skimage.measure.regionprops_table`.
- Images keep the input's pixel sizes and axes where the tool keeps them; check before
  measuring in physical units.

## Checking results

- Every output listed above is present and non-empty; image outputs have the input's
  dimensions (unless the workflow changes them) and the declared format.
- Compare with expected results: `bilayers-auto compare <output folder> <expected folder>`
  (from `requirements-dev.txt`): label images by foreground Dice and object count, other
  images and CSV/TSV numbers within a relative tolerance, other files identical.
- Results that look wrong: first compare `parameters.yaml` with what was intended, and the
  image version with the one tested; then see the `update-workflow` skill.
