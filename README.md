# PolyStrata DP4A experiment

This private repository contains only the build recipe and local patch for a GTX 16-series / Turing-without-Tensor-Cores experiment.

The build workflow checks out a pinned upstream PolyStrata revision at build time; it does not mirror or modify the upstream repository. The patch is applied only inside the temporary Actions workspace.

Target: GTX 1660 Ti (TU116, SM75, no Tensor Cores), Windows x64, CUDA 13.0.

The build is intentionally opt-in and must be started manually. Build outputs are published as workflow artifacts, never committed to Git.

Important: the DP4A patch is intentionally specific to this no-Tensor-Core SM75 target. It is not a general SM75 build for RTX 20-series cards, which have Tensor Cores and should retain the IMMA path.
