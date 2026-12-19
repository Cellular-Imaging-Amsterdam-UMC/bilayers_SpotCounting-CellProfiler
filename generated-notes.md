# How this repository was generated

Created from the BIAFLOWS workflow
[W_SpotCounting-CellProfiler](https://github.com/TorecLuik/W_SpotCounting-CellProfiler) at tag
**v1.0.1** (commit `eaa2c390776ef8201902badf7f0172c99b80b49e`; BIAFLOWS `descriptor.json` +
`BiaflowsJob` wrapper running a headless CellProfiler pipeline), following the
`create-bilayers-container` skill of
[bilayers-auto-container](https://github.com/NL-BioImaging/bilayers-auto-container) at template tag
**v0.2.0**, then moved to template tag **v0.2.1** (see "Update to template v0.2.1"), with AI
assistance (Claude Code). Refs NL-BioImaging/biomero-workflows#3.

**Licence: GPL-3.0.** The source repository has no licence file (nor has the NEUBIAS template it was
created from, Neubias-WG5/W_NucleiSegmentation-CellProfiler). Its author, Torec Luik (TorecLuik),
confirmed to the user that W_SpotCounting-CellProfiler is GPL-3.0, like his other workflows, and agreed
with this licence determination. So this repository has a `LICENSE` (GPL-3.0 full text), `config.yaml`'s
citation says `GPL-3.0`, and the image label is `org.opencontainers.image.licenses="GPL-3.0"`. (At
v0.2.0 the licence was recorded as unknown / `NOASSERTION`.)

## Update to template v0.2.1

| Change | What it does |
|---|---|
| `Dockerfile`, `requirements-dev.txt` | Template pinned to `v0.2.1` (was `v0.2.0`). The build step that generated `/app/biaflows/descriptor.json` (`bilayers-auto to-biaflows`) is removed: `biaflows_tool` now writes the descriptor itself. Image licence label `GPL-3.0`. The bilayers layer already follows the skill's recipes for old base images (v0.2.1): wheels only with the `openslide-bin` override on glibc 2.27 (`bilayers-overrides.txt`), `PIP_NO_CACHE_DIR` unset for the pip 9 upgrade; uv is installed with pip, as CellProfiler's Python is 3.8 (the uv-binary recipe is for Python 3.7). |
| `config.yaml` | `--descriptor /app/biaflows/descriptor.json` removed from `cli_command` (`biaflows_tool` passes `--descriptor <work folder>/biaflows-descriptor.json`, written from `config.yaml`); citation licence `GPL-3.0`. |
| `wrapper.py` | Plain `biaflows_tool(cli_command)`: no setting of `HOME` (`biaflows_tool` sets it to the work folder for the subprocess). The hand-written `interleave_channels`/`read_yxc` are replaced by `conversion.plain_tiffs(..., channels_last=True)`; for the test data (TIFF and export-like OME-Zarr input) its TIFFs are byte-identical to `interleave_channels`'. What remains is a small check refusing Z stacks / time series (`check_2d`), which `plain_tiffs` does not do. Difference: a 2-channel image was padded to RGB with an empty blue channel (the pipeline then found no nuclei); it now reaches CellProfiler as a 2-sample TIFF, which it cannot read (the run fails instead of giving empty results). Single-channel TIFFs are now also rewritten as `<name>.tif` (they were linked). |
| `tests/test_workflow.py` | Template tag `v0.2.1`; the expected BIAFLOWS command has no `--descriptor` in `cli_command`; new test that the hook writes the descriptor, passes `--descriptor` and sets `HOME`; the hook test runs `tool()` (with `plain_tiffs`). Container tests check result margins, not identity: the overlays through `container_test` (PNG compared as images within `rtol`), the `.txt` tables with `compare_tables` within `rtol` (bilayers_auto compares a `.txt` file as a whole, so they are compared as `.tsv` copies); `MyExpt_Experiment.txt` (timestamp) still not compared. |
| `LICENSE`, `README.md`, `generated-notes.md`, `workflow-outputs` skill | GPL-3.0 (above); input handling described with `plain_tiffs`. |
| `.github/workflows/release.yml`, `.claude/skills/{update,release}-workflow` | The template's v0.2.1 `workflow-files/`, verbatim (`PUBLISH: "true"`). |

## Tasks performed

| Change | What it does |
|---|---|
| `biaflows/wrapper.py`, `biaflows/PLA-dot-counting-with-speckle-enhancement.cppipe` | The source's BIAFLOWS wrapper and pipeline, byte for byte (LF, as committed upstream). The wrapper reads the pipeline from `/app/...cppipe`, so the image puts it there. |
| `descriptor.json` not copied | The Slurm client would prefer it over `config.yaml`. BiaflowsJob still needs one: `biaflows_tool` (template v0.2.1) writes it from `config.yaml` into the run's work folder and passes it with `--descriptor` (at v0.2.0 the image generated it at build time). The source's Docker Hub CI is replaced by CI + the Release workflow; the outdated README (it describes nuclei segmentation) by a new one. |
| `config.yaml` (new) | Drafted from the descriptor, then: one `image` input `--infolder` (format `tiff`, subtype `color`, 2D; red = PLA, blue = DNA), a `measurement` output `--outfolder` (the tab-separated `.txt` tables) and an `image` output for the `*_overlay.png` outline overlays (subtype `color`, format `png`; RGB views, not labels, so no `output_labels_only`), no parameters (the source has none), citations for the workflow (GPL-3.0, see above) and CellProfiler 4.2.5 (BSD-3-Clause, DOI 10.1186/s12859-021-04344-9), `docker_image` `cellularimagingcf/bilayers_spotcounting-cellprofiler:v1.0.0`. `cli_command` is the BIAFLOWS wrapper with Python 3.7, as in the original entrypoint. |
| `wrapper.py` | Template entrypoint with a `tool(ctx)` hook around `biaflows_tool(<cli_command>)` (which writes the descriptor and sets `HOME` to the work folder). Before it: the TIFFs are rewritten as plain 2D, channel-interleaved TIFFs (`conversion.plain_tiffs`, `channels_last=True`; RGB for 3 channels), stacks refused. |
| `Dockerfile` | Template Dockerfile; base `docker.io/cellprofiler/cellprofiler:4.2.5` (see "CellProfiler version"). Tool layer as the original Dockerfile: apt `python3.7 python3.7-dev python3.7-venv libgeos-dev`, pip 23.1.2 (the original image's) and `requirements-tool.txt` with `--no-deps` (numpy and Cython first, as tifffile 0.15.1's sdist needs numpy to build; pip 9 from apt misreads the template's `PIP_NO_CACHE_DIR=1`, so it is unset for the pip upgrade), the source files. The original's copy of the BIAFLOWS utilities' `bin/` (metric-computation tools) is left out: metrics are never computed (`-nmc`). Bilayers layer: own Python 3.12 venv (`uv==0.11.6`) with the template at v0.2.1, wheels only and without `openslide-bin` (`bilayers-overrides.txt`, see below); entrypoint `/opt/bilayers/bin/python /app/wrapper.py`; OCI labels. |
| `requirements-tool.txt` | The packages pip had installed for Python 3.7 in the published original image (`torecluik/w_spotcounting-cellprofiler:v1.0.1`, `pip list`, apt-provided ones left out): Cytomine client v2.7.3 and BIAFLOWS utilities v0.9.1 (Neubias-WG5) at their tag commits, and their dependencies' versions. The rebuilt image's Python 3.7 `pip freeze` equals the original's; its CellProfiler environment equals `cellprofiler/cellprofiler:4.2.5`'s plus `uv`. |
| `bilayers-overrides.txt` | Leaves `openslide-bin` out of the wheels-only resolution (glibc 2.27; see "Template issues", now the skill's recipe). |
| `tests/test_workflow.py`, `pytest.ini`, `tests/make_test_data.py`, `tests/data/` | Spec validation (+ Slurm parser), the Slurm client's arguments -> the exact BIAFLOWS command, Dockerfile rules, pins, no descriptor, the descriptor/`HOME` of the hook, the interleaving hook; `container` tests: the image on the TIFF test input and its export-like OME-Zarr copy, compared with the reference run within margins. |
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
  channel-interleaved TIFFs before the original wrapper runs (`conversion.plain_tiffs`,
  `channels_last=True`); the pipeline is not changed.
- `HOME` is the work folder for the tool (BIAFLOWS helpers create `$HOME/standalone/tmp`;
  CellProfiler/Java write settings to `HOME`); `biaflows_tool` sets it.
- The tables are `.txt` (the pipeline's tab delimiter); the output `format` says `txt`.

### Template issues (found at v0.2.0; 1-3 are the skill's recipes or `biaflows_tool` behaviour in v0.2.1)

1. **Bilayers layer on glibc < 2.28.** The skill's uv recipe fails on CellProfiler 4.2.x images
   (Ubuntu 18.04, glibc 2.27): biomero-converter depends on `openslide-bin` (only manylinux_2_28 wheels,
   no source build), imported only for MIRAX slides. Workaround: resolve with `--only-binary :all:` and an
   override leaving `openslide-bin` out (`bilayers-overrides.txt`), then install with `--no-deps`.
2. **BIAFLOWS hook needs a descriptor.** `BiaflowsJob.from_cli` reads `/app/descriptor.json`, but the skill
   removes `descriptor.json`. Was worked around by generating it in the image; since v0.2.1
   `biaflows_tool` writes it into the work folder and passes `--descriptor` (workaround removed).
3. **Template `PIP_NO_CACHE_DIR=1` breaks pip 9** (old apt pip, as BIAFLOWS images on Ubuntu 18.04 use).
   Workaround: unset it for the pip bootstrap.
4. Minor: `bilayers-auto command` on Windows prints container paths with backslashes (`\data\in`)
   (still so in v0.2.1).
5. (v0.2.1) `compare` checks CSV/TSV tables within `rtol` but other files, the pipeline's tab-separated
   `.txt` tables included, as identical; the tests therefore compare the `.txt` tables with
   `compare_tables` on `.tsv` copies. `bilayers-auto container-test --expected tests/data/expected` still
   compares them as a whole (they are identical, so it passes).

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

**Results** (template v0.2.1; `pytest -m container` checks the margins: tables within `rtol` 1e-3,
overlays as images within `rtol` 1e-3):

| Input | MyExpt_Cells / Image / Nuclei / PLA_dots.txt | synthetic_0/1_overlay.png |
|---|---|---|
| TIFF (`tests/data/in`) | within margins | within margins (max relative error 0) |
| export-like OME-Zarr (converted from it, with the `omero` block) | within margins | within margins (max relative error 0) |

For information: the outputs are also byte-identical to the reference run (tables and overlays, checked
with `cmp` on the kept container-test output and the `run.sh` output), as they were at v0.2.0.

Plausibility against the synthetic ground truth: 4 of 4 nuclei found per image; 50 and 57 of 60 dots
detected (the pipeline discards dots touching the border and outside 2-8 px; not analysed further); 31 and 33 dots counted in cells against 33 and 32 ground-truth
dots within 30 px of a nucleus.

## Verified

At template v0.2.1 (image rebuilt from this repository):

- `bilayers-auto validate config.yaml --slurm`: no issues.
- `bilayers-auto command config.yaml -- --infolder=/data/in --outfolder=/data/out`; the exact BIAFLOWS
  command from the Slurm client's arguments is checked in `test_slurm_arguments_give_the_biaflows_command`.
- `pytest -m "not container"`: 12 passed. `pytest -m container`: 2 passed (table above).
- The run log shows `biaflows_tool`'s call: `... wrapper.py --descriptor /data/bilayers-work-*/biaflows-descriptor.json
  --infolder ... --local -nmc`; the image holds no descriptor; `docker inspect` licence label `GPL-3.0`.
- `bilayers-auto container-test config.yaml --sample <export-like OME-Zarr> --expected tests/data/expected --keep ...`:
  passed; output holds the tables, overlays, RO-Crate (`ro-crate-metadata.json`, preview, `README.md`),
  `config.yaml`, `parameters.yaml` (`{}`); no input copied.
- `./run.sh tests/data/in <out>` (Git Bash, Docker): same outputs, `bilayers-auto compare` OK.
- The rebuilt environments equal the published original's (Python 3.7 `pip freeze`; CellProfiler `/opt/venv`;
  checked at v0.2.0, the tool layer is unchanged since).
- `workflow-outputs` loader and `notebooks/read-outputs.ipynb` executed on the test run's output (again at v0.2.1,
  on the `run.sh` output).

## Still to verify

- Real PLA images and images exported by BIOMERO from OMERO; only synthetic data was used.
- uint16 RGB images and images with other than 3 channels through the container.
- Apptainer/Singularity and a run through BIOMERO on Slurm.
- Release (needs the Docker Hub secrets) and publishing the image.

## Template update v0.3.0 (2026-12-19)

[v0.3.0](https://github.com/NL-BioImaging/bilayers-auto-container/releases/tag/v0.3.0) lets `--params` take an
earlier run's `parameters.yaml` or output folder, to run again with its values (command line arguments still
win; the output folder is the new run's), refuses a params file's unknown keys or invalid options with every
problem listed, and takes bilayers' `secret` parameters only from the environment (this workflow has none).
The tool layer and its results are unchanged.

| What | Change |
|---|---|
| `Dockerfile`, `requirements-dev.txt` | `bilayers-auto-container` pinned to **v0.3.0** (was v0.2.1). |
| `tests/test_workflow.py` | Template tag `v0.3.0`. |
| `run.sh` | `--params` also takes an earlier run's output folder, mounted read-only for the container. |
| `README.md` | No README change: this workflow has no parameters; the container contract link points to v0.3.0. |

Verified: `bilayers-auto validate config.yaml --slurm` and `pytest -m "not container"` pass with v0.3.0. Not
run locally: `pytest -m container` and `run.sh` (Docker was not running); the Release workflow runs the
container test on the rebuilt image before it publishes it.
