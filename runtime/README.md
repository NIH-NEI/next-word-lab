# Runtime assets are prepared locally

The heavyweight files under `tiny/` and `uveitis-adapter/` are intentionally kept out of Git history. Run `python3 scripts/prepare_runtime.py` from the repository root to extract their exact, SHA-256-verified files from the immutable published Docker image. This does not start the application or fetch the original SmolLM2 base.

To check already-prepared files without Docker or network access, run `python3 scripts/prepare_runtime.py --verify-only`. `data/runtime-assets.json` lists every expected file and its hash. Source publication PDFs and full article texts are not part of this runtime.
