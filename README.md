# bilayers_SpotCounting-CellProfiler

> 🧩 **Standalone tool, also integrated in <img src="https://raw.githubusercontent.com/NL-BioImaging/OMERO.biomero/refs/tags/v1.2.1/webapp/src/img/biomero-logo.svg" alt="BIOMERO" height="16" style="height:16px; width:auto; vertical-align:middle;"> BIOMERO 2.0** — Use it on its own (see below), or as part of a complete FAIR infrastructure: see the [**NL-BIOMERO Documentation**](https://nl-bioimaging.github.io/NL-BIOMERO/) 📖

> This bilayers workflow container was generated with AI assistance (Claude Code, using the
> `create-bilayers-container` skill) using
> [bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container) from
> [W_SpotCounting-CellProfiler](https://github.com/TorecLuik/W_SpotCounting-CellProfiler) (v1.0.1).
> It runs on Slurm, is described by a [bilayers](https://github.com/bilayer-containers/bilayers)
> spec (`config.yaml`), and adds OME-Zarr conversion and RO-Crate metadata. See
> [generated-notes.md](generated-notes.md) for how it was made.

> **Licence: GPL-3.0** ([LICENSE](LICENSE)). The source repository has no licence file; its author,
> Torec Luik, confirmed (to the maintainers of this repository) that W_SpotCounting-CellProfiler is
> GPL-3.0, like his other workflows. The original pipeline and wrapper are in `biaflows/`, unchanged.

PLA (proximity ligation assay) dot counting with **CellProfiler 4.2.5**. The headless pipeline
`PLA-dot-counting-with-speckle-enhancement.cppipe` takes RGB images with PLA dots in the red channel
and nuclei (DNA) in the blue channel, finds the nuclei, grows each by 30 pixels into a cell, enhances
the speckles in the red channel, detects the PLA dots and counts the dots per cell. It writes
tab-separated tables and an outline overlay per image.

The original BIAFLOWS workflow runs unchanged inside the container (`biaflows/`).

## Inputs

One folder of 2D RGB images (OME-Zarr or TIFF, as the Slurm client exports them), one image per
file or store:

- **red (first) channel**: PLA dots, 2-8 pixels in diameter;
- **green**: not used;
- **blue (third) channel**: nuclei, 30-80 pixels in diameter.

OME-Zarr is converted to TIFF for CellProfiler; the TIFFs are then written as plain 2D TIFFs with
interleaved channels (RGB), the form the pipeline reads as one colour image (see
[generated-notes.md](generated-notes.md)). One Z plane and one time point per image (stacks are
refused).

## Parameters

None: every setting (object diameters, thresholds, the 30-pixel growth of nuclei into cells) is
fixed in the pipeline, as in the original workflow.

## Outputs

| File | Contents |
|---|---|
| `MyExpt_Cells.txt` | One row per cell: `ImageNumber`, `ObjectNumber`, `Children_PLA_dots_Count` (PLA dots in the cell) |
| `MyExpt_Image.txt` | One row per image: file name, mean and standard deviation of the dots per cell |
| `MyExpt_Nuclei.txt`, `MyExpt_PLA_dots.txt` | One row per nucleus / dot (`ImageNumber`, `ObjectNumber`) |
| `MyExpt_Experiment.txt` | Run metadata (CellProfiler version, pipeline, timestamp) |
| `<image>_overlay.png` | The image with the outlines of cells (red), nuclei (green) and dots (blue) |
| `ro-crate-metadata.json`, `ro-crate-preview.html`, `README.md`, `config.yaml`, `parameters.yaml` | RO-Crate provenance: the run, the workflow spec and this run's values |

The tables are tab-separated (`pandas.read_csv(path, sep="\t")`) despite the `.txt` name; on OMERO
they are attached as files, the overlays imported as images. The `workflow-outputs` skill
(`.claude/skills/workflow-outputs/SKILL.md`) describes every output; `notebooks/read-outputs.ipynb`
loads a run's output folder.

## Run it yourself

**Get the image**: the image is published to Docker Hub by the Release workflow:

```
docker pull cellularimagingcf/bilayers_spotcounting-cellprofiler:v1.0.0
```

(until the first release, build it: `docker build -t cellularimagingcf/bilayers_spotcounting-cellprofiler:v1.0.0 .`,
the name `run.sh` reads from `config.yaml`).

**With the script** (Linux/macOS, or Git Bash on Windows):

```
./run.sh <input folder> <output folder>
RUNTIME=apptainer ./run.sh <input folder> <output folder>          # or podman, singularity
RUNTIME=apptainer IMAGE=spotcounting.sif ./run.sh <input folder> <output folder>
```

`./run.sh --help` lists the options.

**Without the script**, the commands it runs:

```
docker run --rm -v <in>:/data/in -v <out>:/data/out cellularimagingcf/bilayers_spotcounting-cellprofiler:v1.0.0 \
    --infolder=/data/in --outfolder=/data/out
apptainer run --bind <in>:/data/in,<out>:/data/out docker://cellularimagingcf/bilayers_spotcounting-cellprofiler:v1.0.0 \
    --infolder=/data/in --outfolder=/data/out
```

(Podman as Docker; add `:Z` to the volumes on SELinux hosts.) There are no parameters, so no
`--params` file is needed.

**Settings** (environment, e.g. `ZIP_OUTPUT=true ./run.sh ...`, or `-e NAME=value` with
Docker/Podman, `--env NAME=value` with Apptainer):

| Variable | Default | Effect |
|---|---|---|
| `ZIP_OUTPUT` | `false` | replace the output by one uncompressed `SpotCounting-CellProfiler.zip` |
| `RO_CRATE` | `true` | write the RO-Crate metadata |
| `RO_CRATE_INPUT` | `reference` | `copy` puts the input images into the output folder |
| `CONVERT_INPUTS` | `true` | convert OME-Zarr inputs to TIFF for CellProfiler |
| `OUTPUT_FORMAT`, `OMEZARR_VERSION` | `auto` | image output conversion (the PNG overlays are never converted) |

On Slurm, BIOMERO runs the image with `--infolder` and `--outfolder`.

## Development and release

- `pip install -r requirements-dev.txt`, then `bilayers-auto validate config.yaml --slurm`,
  `pytest -m "not container"` and, with Docker running, `pytest -m container` (builds the image and
  compares its output on `tests/data` with a reference run of the original container).
  The `update-workflow` skill (`.claude/skills/update-workflow`) describes changing and verifying it.
- **Release**: run the Release workflow (Actions > Release, or
  `gh workflow run release.yml -f version=vX.Y.Z`); it sets `docker_image.tag`, tests, builds and
  pushes `cellularimagingcf/bilayers_spotcounting-cellprofiler:vX.Y.Z` to Docker Hub (needs the
  repository secrets `DOCKERHUB_USERNAME`/`DOCKERHUB_TOKEN` or `REGISTRY_USERNAME`/`REGISTRY_TOKEN`),
  then tags and creates the GitHub release. See the `release-workflow` skill.

## Credits

- Workflow: [W_SpotCounting-CellProfiler](https://github.com/TorecLuik/W_SpotCounting-CellProfiler)
  v1.0.1 by Torec Luik (pipeline and BIAFLOWS wrapper, in `biaflows/`), made from the NEUBIAS template
  [W_NucleiSegmentation-CellProfiler](https://github.com/Neubias-WG5/W_NucleiSegmentation-CellProfiler).
  **GPL-3.0**, as confirmed by the author (the source repository has no licence file).
- [CellProfiler](https://cellprofiler.org) 4.2.5 (BSD-3-Clause): Stirling DR, Swain-Bowden MJ, Lucas AM,
  Carpenter AE, Cimini BA, Goodman A. *CellProfiler 4: improvements in speed, utility and usability.*
  BMC Bioinformatics 22, 433 (2021). https://doi.org/10.1186/s12859-021-04344-9
- [BIAFLOWS utilities](https://github.com/Neubias-WG5/biaflows-utilities) v0.9.1 and the
  [Cytomine Python client](https://github.com/cytomine-uliege/Cytomine-python-client) v2.7.3, used by
  the original wrapper.
