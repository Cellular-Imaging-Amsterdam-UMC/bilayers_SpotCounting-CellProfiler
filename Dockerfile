# Fully qualified, so engines without short-name resolution (Podman) build it as Docker does.
# CellProfiler 4.2.5: the original Dockerfile used the unpinned cellprofiler/cellprofiler; its published image
# (torecluik/w_spotcounting-cellprofiler:v1.0.1, 2023-06-29) was built on cellprofiler/cellprofiler:4.2.5
# (same base layers, same CellProfiler environment). Ubuntu 18.04, CellProfiler in /opt/venv (Python 3.8).
FROM docker.io/cellprofiler/cellprofiler:4.2.5

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

# >>> tool layer: install the wrapped workflow, pinned (filled in per workflow)
# As in the original Dockerfile: Python 3.7 (apt) for the BIAFLOWS wrapper, GEOS for Shapely, then the
# wrapper's dependencies (Cytomine client, BIAFLOWS utilities) pinned to the versions of the published image
RUN apt-get update && apt-get install -y --no-install-recommends python3.7 python3.7-dev python3.7-venv libgeos-dev \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-tool.txt /app/biaflows/requirements-tool.txt
# (pip 9 from apt misreads PIP_NO_CACHE_DIR=1, so it is unset for the pip upgrade; numpy and Cython first,
# as some old source packages, e.g. tifffile 0.15.1, need numpy installed to build)
RUN env -u PIP_NO_CACHE_DIR python3.7 -m pip install --no-cache-dir pip==23.1.2 \
    && python3.7 -m pip install --no-deps $(grep -E "^(numpy|Cython)==" /app/biaflows/requirements-tool.txt) \
    && python3.7 -m pip install --no-deps -r /app/biaflows/requirements-tool.txt
# W_SpotCounting-CellProfiler v1.0.1, unchanged; its wrapper reads the pipeline from /app
COPY biaflows/wrapper.py /app/biaflows/wrapper.py
COPY biaflows/PLA-dot-counting-with-speckle-enhancement.cppipe /app/PLA-dot-counting-with-speckle-enhancement.cppipe
# <<< tool layer

# --- bilayers layer: spec parsing, OME-Zarr conversion, RO-Crate ---
# CellProfiler's image has Python 3.8: bilayers_auto gets its own Python 3.12 environment. Its base has
# glibc 2.27, so only wheels that run on it are installed (see bilayers-overrides.txt); resolved with
# wheels only, then installed (the template and bilayers-schema, pure Python from git, are built).
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python
COPY bilayers-overrides.txt /opt/bilayers-overrides.txt
RUN python -m pip install uv==0.11.6 && uv venv /opt/bilayers --python 3.12 \
    && echo "bilayers-auto-container @ git+https://github.com/NL-BioImaging/bilayers-auto-container.git@v0.2.0" \
       | uv pip compile --no-cache --python /opt/bilayers/bin/python --only-binary :all: --override /opt/bilayers-overrides.txt \
         -o /opt/bilayers-requirements.txt - \
    && uv pip install --no-cache --python /opt/bilayers/bin/python --no-deps -r /opt/bilayers-requirements.txt \
    && chmod -R a+rX /opt/bilayers /opt/uv-python

# folder (in the build context) holding this workflow's config.yaml
ARG WORKFLOW_DIR=.
COPY ${WORKFLOW_DIR}/config.yaml wrapper.py /app/
# The BIAFLOWS wrapper reads its parameters from a descriptor (BiaflowsJob); generated from config.yaml,
# inside the image only (a descriptor.json in the repository would make the Slurm client ignore config.yaml)
RUN /opt/bilayers/bin/bilayers-auto to-biaflows /app/config.yaml -o /app/biaflows/descriptor.json
RUN mkdir -p /data/in /data/out
WORKDIR /app
LABEL org.opencontainers.image.title="bilayers_SpotCounting-CellProfiler" \
      org.opencontainers.image.description="bilayers workflow container for SpotCounting-CellProfiler (CellProfiler 4.2.5), generated using bilayers-auto-container (https://github.com/NL-BioImaging/bilayers-auto-container)" \
      org.opencontainers.image.source="https://github.com/Cellular-Imaging-Amsterdam-UMC/bilayers_SpotCounting-CellProfiler" \
      org.opencontainers.image.licenses="NOASSERTION"
ENTRYPOINT ["/opt/bilayers/bin/python", "/app/wrapper.py"]
