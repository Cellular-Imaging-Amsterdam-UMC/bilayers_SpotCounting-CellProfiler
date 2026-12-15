"""Generate the test input in tests/data/in (run once; the files are committed).

The source repository has no test data, so the input is synthetic, made with bilayers_auto's
generator (``bilayers_auto.sample_data``, as ``bilayers-auto synthetic``): per image an RGB-like
3-channel uint8 OME-TIFF as the pipeline expects it, with PLA dots (small spots) in the red channel,
nothing in green and nuclei in the blue channel, on a noisy background. The ground-truth labels of
the dots and nuclei are written to tests/data/ground-truth (for a plausibility check only); the
expected output in tests/data/expected comes from a reference run of the original container (see
generated-notes.md).

The original pipeline reads the image as a colour image; ``--reference <folder>`` also writes the
same pixels as a channel-interleaved RGB TIFF, the input of the reference run.

    python tests/make_test_data.py [--reference <folder>]
"""
import argparse
from pathlib import Path

import numpy as np
import tifffile

from bilayers_auto.sample_data import Synthetic, synthetic_image

SIZE = 256
DOTS = Synthetic(size=SIZE, objects=60, radius=2, noise=8.0, dtype="uint8")       # red: PLA dots
NUCLEI = Synthetic(size=SIZE, objects=4, radius=22, noise=8.0, dtype="uint8")     # blue: nuclei
IMAGES = 2
DATA = Path(__file__).parent / "data"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference", type=Path, help="also write the reference-run input (RGB TIFFs) here")
    args = parser.parse_args()
    folder, truth = DATA / "in", DATA / "ground-truth"
    folder.mkdir(parents=True, exist_ok=True)
    truth.mkdir(parents=True, exist_ok=True)
    for index in range(IMAGES):
        dots, dot_labels = synthetic_image(DOTS, seed=index)
        nuclei, nucleus_labels = synthetic_image(NUCLEI, seed=100 + index)
        image = np.zeros((1, 3, 1, SIZE, SIZE), dtype=np.uint8)
        image[:, 0], image[:, 2] = dots[:, 0], nuclei[:, 0]
        stem = f"synthetic_{index}"
        tifffile.imwrite(folder / f"{stem}.ome.tif", image, ome=True, metadata={"axes": "TCZYX", "Name": stem})
        tifffile.imwrite(truth / f"{stem}_dots.tif", dot_labels.squeeze(), photometric="minisblack", compression="zlib")
        tifffile.imwrite(truth / f"{stem}_nuclei.tif", nucleus_labels.squeeze(), photometric="minisblack", compression="zlib")
        print(stem, image.shape, "dots:", int(dot_labels.max()), "nuclei:", int(nucleus_labels.max()))
        if args.reference:
            args.reference.mkdir(parents=True, exist_ok=True)
            tifffile.imwrite(args.reference / f"{stem}.tif", np.moveaxis(image[0, :, 0], 0, -1), photometric="rgb")


if __name__ == "__main__":
    main()
