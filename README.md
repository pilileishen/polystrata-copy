# PolyStrata DP4A experiment

This private repository contains only the build recipe and local patch for a GTX 16-series / Turing-without-Tensor-Cores experiment.

The build workflow checks out a pinned upstream PolyStrata revision at build time; it does not mirror or modify the upstream repository. The patch is applied only inside the temporary Actions workspace.

Target: GTX 1660 Ti (TU116, SM75, no Tensor Cores), Windows x64, CUDA 13.0.

The build is intentionally opt-in and must be started manually. Build outputs are published as workflow artifacts, never committed to Git.

Important: the DP4A patch is intentionally specific to this no-Tensor-Core SM75 target. It is not a general SM75 build for RTX 20-series cards, which have Tensor Cores and should retain the IMMA path.

## Start the cloud build

1. Open the repository's **Actions** tab.
2. Select **Build DP4A SM75 Windows engine**.
3. Click **Run workflow** on branch `main`.

The workflow checks out the pinned PolyStrata v0.2.20-poly.18 source, applies the local two-point MMQ patch in the temporary runner, builds a Windows CUDA 13 / SM75 executable, checks the generated SASS for DP4A instructions, and uploads an artifact. No model files or build outputs are committed to this repository.

The artifact is named `strata-poly-dp4a-sm75-windows-cuda13`. Keep the current engine untouched; test the artifact in a separate copy of the engine folder first.

The published GTX 1660 Ti result in PolyStrata issue #340 is a useful reference, not a speed guarantee for a different model, OS, driver, or build. This patch is a local GTX 16-series experiment, not a general SM75 optimization.
