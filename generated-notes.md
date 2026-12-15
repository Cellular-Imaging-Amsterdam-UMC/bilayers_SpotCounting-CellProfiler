# How this repository was generated

Created from the BIAFLOWS workflow
[W_SpotCounting-CellProfiler](https://github.com/TorecLuik/W_SpotCounting-CellProfiler) at tag
**v1.0.1** (commit `eaa2c390776ef8201902badf7f0172c99b80b49e`; BIAFLOWS `descriptor.json` +
`BiaflowsJob` wrapper running a headless CellProfiler pipeline), following the
`create-bilayers-container` skill of
[bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container) at template tag
**v0.2.0**, with AI assistance (Claude Code). Refs NL-BioImaging/biomero-workflows#3.

**Licence: unknown.** Neither the source repository nor the NEUBIAS template it was created from
(Neubias-WG5/W_NucleiSegmentation-CellProfiler) has a licence file (GitHub reports none). No licence
was invented: `config.yaml` and the README say it is unknown, the image label is `NOASSERTION`, and
this repository has no `LICENSE`. The user/author must decide.

## Tasks performed

| Change | What it does |
|---|---|
| `biaflows/wrapper.py`, `biaflows/PLA-dot-counting-with-speckle-enhancement.cppipe` | The source's BIAFLOWS wrapper and pipeline, byte for byte (LF, as committed upstream). The wrapper reads the pipeline from `/app/...cppipe`, so the image puts it there. |
| `descriptor.json` not copied | The Slurm client would prefer it over `config.yaml`. BiaflowsJob still needs one, so the image generates it from `config.yaml` at build time (`bilayers-auto to-biaflows` -> `/app/biaflows/descriptor.json`, passed with `--descriptor`). The source's Docker Hub CI is replaced by CI + the Release workflow; the outdated README (it describes nuclei segmentation) by a new one. |
| `config.yaml` (new) | Drafted from the descriptor, then: one `image` input `--infolder` (format `tiff`, subtype `color`, 2D; red = PLA, blue = DNA), a `measurement` output `--outfolder` (the tab-separated `.txt` tables) and an `image` output for the `*_overlay.png` outline overlays (subtype `color`, format `png`; RGB views, not labels, so no `output_labels_only`), no parameters (the source has none), citations for the workflow (licence unknown) and CellProfiler 4.2.5 (BSD-3-Clause, DOI 10.1186/s12859-021-04344-9), `docker_image` `cellularimagingcf/bilayers_spotcounting-cellprofiler:v1.0.0`. `cli_command` is the BIAFLOWS wrapper with Python 3.7, as in the original entrypoint. |
| `wrapper.py` | Template entrypoint with a `tool(ctx)` hook around `biaflows_tool(<cli_command>)`. Before it: multi-channel images are rewritten as channel-interleaved TIFFs (`interleave_channels`, RGB for 3 channels), and `HOME` is set to the run's work folder. |
| `Dockerfile` | Template Dockerfile; base `docker.io/cellprofiler/cellprofiler:4.2.5` (see "CellProfiler version"). Tool layer as the original Dockerfile: apt `python3.7 python3.7-dev python3.7-venv libgeos-dev`, pip 23.1.2 (the original image's) and `requirements-tool.txt` with `--no-deps` (numpy and Cython first, as tifffile 0.15.1's sdist needs numpy to build; pip 9 from apt misreads the template's `PIP_NO_CACHE_DIR=1`, so it is unset for the pip upgrade), the source files. The original's copy of the BIAFLOWS utilities' `bin/` (metric-computation tools) is left out: metrics are never computed (`-nmc`). Bilayers layer: own Python 3.12 venv (`uv==0.11.6`) with the template at v0.2.0, wheels only and without `openslide-bin` (`bilayers-overrides.txt`, see below); entrypoint `/opt/bilayers/bin/python /app/wrapper.py`; OCI labels. |
| `requirements-tool.txt` | The packages pip had installed for Python 3.7 in the published original image (`torecluik/w_spotcounting-cellprofiler:v1.0.1`, `pip list`, apt-provided ones left out): Cytomine client v2.7.3 and BIAFLOWS utilities v0.9.1 (Neubias-WG5) at their tag commits, and their dependencies' versions. The rebuilt image's Python 3.7 `pip freeze` equals the original's; its CellProfiler environment equals `cellprofiler/cellprofiler:4.2.5`'s plus `uv`. |
| `bilayers-overrides.txt` | See "Template issues". |
| `tests/test_workflow.py`, `pytest.ini`, `tests/make_test_data.py`, `tests/data/` | Spec validation (+ Slurm parser), the Slurm client's arguments -> the exact BIAFLOWS command, Dockerfile rules, pins, no descriptor, the interleaving hook; `container` tests: the image on the TIFF test input and its export-like OME-Zarr copy, compared with the reference run. |
| `run.sh`, `.gitattributes` | From the skill's reference, flags `--infolder`/`--outfolder`; LF kept for it and `biaflows/`, test data stored byte for byte. |
| `.github/workflows/ci.yml` | Validate + `pytest -m "not container"`. |
| `.github/workflows/release.yml`, `.claude/skills/{update,release}-workflow` | The template's `workflow-files/`, verbatim; `PUBLISH: "true"` (Docker Hub `cellularimagingcf`). |
| `.claude/skills/workflow-outputs/SKILL.md` | What every output holds, the folder structure, how outputs join, and a loader tested on the test run's output. |
| `notebooks/read-outputs.ipynb` | The template notebook with that loader and an example analysis (dots-per-cell histogram, overlays); executed on the test run's output, committed without outputs. |
| `README.md`, `.gitignore`, `.dockerignore`, `requirements-dev.txt` | Docs (generated-with notice, licence warning, inputs, outputs, Run it yourself, release, credits). |

### CellProfiler version

The source's Dockerfile has an unpinned `FROM cellprofiler/cellprofiler`. Pinned to **4.2.5** because:

- the published image of this tag, `torecluik/w_spotcounting-cellprofiler:v1.0.1` (built 2023-06-29,
  digest `sha256:b305a7d1...`), contains CellProfiler 4.2.5 (`pip show cellprofiler`), its first 11 layers
  are exactly those of `cellprofiler/cellprofiler:4.2.5`, and its CellProfiler environment (`pip freeze`
  of `/opt/venv`) is identical to that image's;
- 4.2.5 was the newest CellProfiler image at that date (4.2.6 was published in September 2023);
- the pipeline itself was saved by CellProfiler 4.2.4 (`DateRevision:424`), which 4.2.5 reads unchanged.

### Choices and findings

- **Multi-channel images must be channel-interleaved for this pipeline.** It loads the image as a
  CellProfiler *Color image* and splits red/blue. On a planar 3-channel TIFF (what OME-Zarr converts to,
  and the synthetic OME-TIFF) the original container itself finds **no nuclei and no dots** (all counts
  NaN); on the same pixels as an RGB TIFF it works. So `wrapper.py` writes multi-channel images as
  channel-interleaved TIFFs before the original wrapper runs; the pipeline is not changed.
- `HOME` is set to the work folder for the tool (BIAFLOWS helpers create `$HOME/standalone/tmp`;
  CellProfiler/Java write settings to `HOME`).
- The tables are `.txt` (the pipeline's tab delimiter); the output `format` says `txt`.

### Template issues (worked around here, template unchanged)

1. **Bilayers layer on glibc < 2.28.** The skill's uv recipe fails on CellProfiler 4.2.x images
   (Ubuntu 18.04, glibc 2.27): biomero-converter depends on `openslide-bin` (only manylinux_2_28 wheels,
   no source build), imported only for MIRAX slides. Workaround: resolve with `--only-binary :all:` and an
   override leaving `openslide-bin` out (`bilayers-overrides.txt`), then install with `--no-deps`.
2. **BIAFLOWS hook needs a descriptor.** `BiaflowsJob.from_cli` reads `/app/descriptor.json`, but the skill
   removes `descriptor.json`. Workaround: generate it in the image (`bilayers-auto to-biaflows`) and pass
   `--descriptor`.
3. **Template `PIP_NO_CACHE_DIR=1` breaks pip 9** (old apt pip, as BIAFLOWS images on Ubuntu 18.04 use).
   Workaround: unset it for the pip bootstrap.
4. Minor: `bilayers-auto command` on Windows prints container paths with backslashes (`\data\in`).

## Test data

The source has no test or example data, so the input is **synthetic**, generated with
`bilayers_auto.sample_data` (`tests/make_test_data.py`): per image a 256 x 256 3-channel uint8 OME-TIFF,
red = 60 spots (`Synthetic(size=256, objects=60, radius=2, noise=8, dtype=uint8)`, seed i), green empty,
blue = 4 nuclei (`Synthetic(size=256, objects=4, radius=22, noise=8, dtype=uint8)`, seed 100+i), 2 images.
Stored in `tests/data/in` (392 KB), their ground-truth labels in `tests/data/ground-truth` (20 KB);
generated here, no licence restrictions.

**Expected output: a reference run of the original published container**
`torecluik/w_spotcounting-cellprofiler:v1.0.1` (digest
`sha256:b305a7d161a87349c9a48e0937bea1810a0646984b10e25265e3faba62cdb652`), BIAFLOWS-style as BIOMERO
called it, on the same pixels as RGB TIFFs (`python tests/make_test_data.py --reference <folder>`):

```
docker run --rm -v <ref>/in:/data/in -v <ref>/out:/data/out -v <ref>/gt:/data/gt \
  torecluik/w_spotcounting-cellprofiler:v1.0.1 --infolder /data/in --outfolder /data/out --gtfolder /data/gt --local -nmc
```

Stored: `tests/data/expected` (the four tables and both overlays), `tests/data/reference/`
(`MyExpt_Experiment.txt`, which holds the run's timestamp, and the run log). Two reference runs gave
identical files apart from `MyExpt_Experiment.txt`.

**Results** (`bilayers-auto container-test` / `pytest -m container`):

| Input | MyExpt_Cells / Image / Nuclei / PLA_dots.txt | synthetic_0/1_overlay.png |
|---|---|---|
| TIFF (`tests/data/in`) | identical | identical |
| export-like OME-Zarr (converted from it, with the `omero` block) | identical | identical |

Plausibility against the synthetic ground truth: 4 of 4 nuclei found per image; 50 and 57 of 60 dots
detected (the pipeline discards dots touching the border and outside 2-8 px; not analysed further); 31 and 33 dots counted in cells against 33 and 32 ground-truth
dots within 30 px of a nucleus.

## Verified

- `bilayers-auto validate config.yaml --slurm`: no issues.
- `bilayers-auto command config.yaml -- --infolder=/data/in --outfolder=/data/out`; the exact BIAFLOWS
  command from the Slurm client's arguments is checked in `test_slurm_arguments_give_the_biaflows_command`.
- `pytest -m "not container"`: 11 passed. `pytest -m container`: 2 passed (table above).
- `bilayers-auto container-test config.yaml --sample <export-like OME-Zarr> --expected tests/data/expected --keep ...`:
  passed; output holds the tables, overlays, RO-Crate, `config.yaml`, `parameters.yaml` (`{}`); no input copied.
- `./run.sh tests/data/in <out>` (Git Bash, Docker): same outputs, `bilayers-auto compare` OK.
- The rebuilt environments equal the published original's (Python 3.7 `pip freeze`; CellProfiler `/opt/venv`).
- `workflow-outputs` loader and `notebooks/read-outputs.ipynb` executed on the test run's output.

## Still to verify

- Real PLA images and images exported by BIOMERO from OMERO; only synthetic data was used.
- uint16 RGB images and images with other than 3 channels through the container.
- Apptainer/Singularity and a run through BIOMERO on Slurm.
- The licence (see above), then release (needs the Docker Hub secrets) and publishing the image.
