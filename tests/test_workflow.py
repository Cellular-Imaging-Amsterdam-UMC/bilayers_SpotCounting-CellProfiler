"""Checks of this workflow: the bilayers spec, the Slurm client's arguments, the Dockerfile, the tool
hook, and (marker ``container``) the container on the test data, compared with a reference run of
the original container (tests/data, see generated-notes.md)."""
import importlib.util
import re
import shutil
from pathlib import Path

import numpy as np
import pytest
import tifffile

from bilayers_auto import BilayersSpec
from bilayers_auto.biaflows import biaflows_args, biaflows_tool
from bilayers_auto.cli import main as bilayers_auto
from bilayers_auto.contract import add_omero_metadata, slurm_argv
from bilayers_auto.runner import RunContext

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config.yaml"
DOCKERFILE = ROOT / "Dockerfile"
DATA = Path(__file__).parent / "data"
TEMPLATE_TAG = "v0.3.0"
TABLES = ["MyExpt_Cells.txt", "MyExpt_Image.txt", "MyExpt_Nuclei.txt", "MyExpt_PLA_dots.txt", "MyExpt_Experiment.txt"]
OVERLAYS = ["synthetic_0_overlay.png", "synthetic_1_overlay.png"]


def load_wrapper():
    spec = importlib.util.spec_from_file_location("workflow_wrapper", ROOT / "wrapper.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def instructions(keyword: str) -> list[str]:
    return [line.split(None, 1)[1] for line in DOCKERFILE.read_text().splitlines() if line.upper().startswith(keyword + " ")]


# --- spec and arguments -------------------------------------------------------------------------

def test_config_is_valid_for_bilayers_and_slurm():
    assert bilayers_auto(["validate", str(CONFIG), "--slurm"]) == 0


def test_slurm_arguments_give_the_biaflows_command(tmp_path):
    """The arguments the Slurm client sends resolve to the folders, and the tool hook calls the original
    BIAFLOWS wrapper with them, as BIOMERO called the original workflow (it has no parameters)."""
    spec = BilayersSpec(CONFIG)
    argv = slurm_argv(CONFIG, tmp_path)
    assert argv == [f"--infolder={tmp_path.as_posix()}/data/in", f"--outfolder={tmp_path.as_posix()}/data/out"]
    values = spec.parse_args(argv)
    assert values.inputs["infolder"] == tmp_path / "data" / "in"
    assert values.outputs["outfolder"] == tmp_path / "data" / "out"
    assert values.params == {}
    ctx = RunContext(spec=spec, values=values, inputs=dict(values.inputs), outputs=dict(values.outputs), workdir=tmp_path / "work")
    assert spec.cli_command.split() + biaflows_args(ctx) == [
        "/usr/bin/python3.7", "/app/biaflows/wrapper.py",
        "--infolder", str(tmp_path / "data" / "in"), "--outfolder", str(tmp_path / "data" / "out"),
        "--gtfolder", str(tmp_path / "work" / "gt"), "--local", "-nmc"]


def test_hook_passes_a_descriptor_and_home(tmp_path, monkeypatch):
    """biaflows_tool writes the descriptor BiaflowsJob reads from config.yaml (none in the repository
    or the image), passes it with --descriptor and runs the wrapper with HOME in the work folder."""
    import json
    import subprocess

    calls = []
    monkeypatch.setattr(subprocess, "run", lambda argv, **kwargs: calls.append((argv, kwargs)))
    spec = BilayersSpec(CONFIG)
    values = spec.parse_args(slurm_argv(CONFIG, tmp_path))
    work = tmp_path / "work"
    work.mkdir()
    ctx = RunContext(spec=spec, values=values, inputs=dict(values.inputs), outputs=dict(values.outputs), workdir=work)
    biaflows_tool(spec.cli_command)(ctx)
    (argv, kwargs), = calls
    descriptor = work / "biaflows-descriptor.json"
    assert argv[:4] == ["/usr/bin/python3.7", "/app/biaflows/wrapper.py", "--descriptor", str(descriptor)]
    assert json.loads(descriptor.read_text())["inputs"] == []
    assert kwargs["env"]["HOME"] == str(work / "home")


def test_no_label_outputs():
    """The overlays are RGB outline images, not label images: no label output, no output_labels_only."""
    spec = BilayersSpec(CONFIG)
    assert all("label" not in (item.get("subtype") or []) for item in spec.outputs.values())
    assert "output_labels_only" not in spec.parameters


def test_no_descriptor_shadows_config():
    """The Slurm client reads descriptor.json/descriptor.yaml before config.yaml."""
    assert not [name for name in ("descriptor.json", "descriptor.yaml") if (ROOT / name).exists()]


# --- Dockerfile ---------------------------------------------------------------------------------

def test_dockerfile_entrypoint_is_wrapper():
    assert "wrapper.py" in instructions("ENTRYPOINT")[-1]


def test_base_images_are_fully_qualified():
    for base in instructions("FROM"):
        assert "." in base.split()[0].split("/")[0], base


def test_no_user_switch():
    assert instructions("USER") == []


def test_template_is_pinned_to_one_tag():
    pins = re.findall(r"bilayers-auto-container\.git@([^\s\"]+)", DOCKERFILE.read_text() + (ROOT / "requirements-dev.txt").read_text())
    assert pins and set(pins) == {TEMPLATE_TAG}


def test_tool_is_pinned():
    assert instructions("FROM")[0].split()[0] == "docker.io/cellprofiler/cellprofiler:4.2.5"
    for line in (ROOT / "requirements-tool.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            assert "==" in line or re.search(r"@[0-9a-f]{40}$", line), line


# --- tool hook ----------------------------------------------------------------------------------

def test_multichannel_images_are_interleaved(tmp_path):
    """The hook gives CellProfiler channel-interleaved RGB TIFFs (conversion.plain_tiffs, channels_last)."""
    wrapper = load_wrapper()
    source = tmp_path / "in"
    source.mkdir()
    image = np.arange(3 * 8 * 8, dtype=np.uint8).reshape(1, 3, 1, 8, 8)
    tifffile.imwrite(source / "a.ome.tiff", image, ome=True, metadata={"axes": "TCZYX"})
    tifffile.imwrite(source / "b.tif", image[0, 0, 0])
    calls = []
    wrapper.BIAFLOWS = lambda ctx: calls.append(dict(ctx.inputs))
    ctx = RunContext(spec=BilayersSpec(CONFIG), values=None, inputs={"infolder": source}, outputs={}, workdir=tmp_path / "work")
    wrapper.tool(ctx)
    dest = calls[0]["infolder"]
    assert sorted(path.name for path in dest.iterdir()) == ["a.tif", "b.tif"]
    with tifffile.TiffFile(dest / "a.tif") as tif:
        assert tif.pages[0].photometric == tifffile.PHOTOMETRIC.RGB
        assert np.array_equal(tif.asarray(), np.moveaxis(image[0, :, 0], 0, -1))


def test_stacks_are_refused(tmp_path):
    wrapper = load_wrapper()
    tifffile.imwrite(tmp_path / "t.ome.tiff", np.zeros((2, 3, 1, 8, 8), np.uint8), ome=True, metadata={"axes": "TCZYX"})
    with pytest.raises(ValueError, match="2D"):
        wrapper.check_2d(tmp_path)


# --- the container on the test data -------------------------------------------------------------

def export_like(folder: Path, dest: Path) -> Path:
    """The test input as the Slurm client exports it from OMERO: OME-Zarr images (with the omero block)."""
    from bilayers_auto.conversion import ZARR, convert

    for image in sorted(folder.iterdir()):
        for store in convert(image, dest, ZARR):
            add_omero_metadata(store, channels=3)
    return dest


def assert_tables_within_margins(output: Path, expected: Path, workdir: Path, rtol: float = 1e-3):
    """The tab-separated .txt tables within the template's table margins (same shape, text equal, numbers
    within rtol), with bilayers_auto's compare_tables on .tsv copies (it compares other files, .txt
    included, as a whole)."""
    from bilayers_auto.compare import compare_tables

    for table in sorted(expected.glob("*.txt")):
        actual, wanted = workdir / "actual" / f"{table.stem}.tsv", workdir / "expected" / f"{table.stem}.tsv"
        actual.parent.mkdir(parents=True, exist_ok=True)
        wanted.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(output / table.name, actual)
        shutil.copyfile(table, wanted)
        ok, detail = compare_tables(actual, wanted, rtol)
        assert ok, f"{table.name}: {detail}"


@pytest.mark.container
@pytest.mark.parametrize("layout", ["tiff", "ome-zarr"])
def test_container_reproduces_reference_run(tmp_path, layout):
    """Tables and overlays within the margins of the reference run: tables (numbers within rtol),
    overlays as images within rtol (MyExpt_Experiment.txt, the run's metadata and timestamp, not compared)."""
    from bilayers_auto.container_test import container_test

    sample = DATA / "in" if layout == "tiff" else export_like(DATA / "in", tmp_path / "zarr")
    job, overlays = tmp_path / "job", tmp_path / "expected-overlays"
    overlays.mkdir()
    for name in OVERLAYS:
        shutil.copyfile(DATA / "expected" / name, overlays / name)
    outputs = container_test(CONFIG, sample=sample, expected=overlays, keep=job)
    names = {path.name for path in outputs}
    assert {*TABLES, *OVERLAYS, "ro-crate-metadata.json"} <= names
    assert_tables_within_margins(job / "data" / "out", DATA / "expected", tmp_path / "tables")
    assert not any(name.endswith((".zarr", ".tif", ".tiff")) for name in names), "no input copied into the output"
    shutil.rmtree(job, ignore_errors=True)
