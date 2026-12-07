Interactive abstraction bridge: open index.html directly. No network needed.
Real recordings from five prompts, two tiny checkpoints and the SmolLM2 base.
Initial data extraction requires existing local model Python environments; see
01_extract_tiny.py and 02_extract_larger.py. Rebuild HTML: python3 03_build_bridge.py.
The supplied draft is preserved as source-content.txt. Numerical placeholders
were replaced with real values; corrected counts/caching/expressivity are noted
in the document. Only the print summary is shown by the Print button.

PORTABLE PUBLIC REBUILD
The HTML and visual PDF rebuild from their supplied recordings without models.
For optional new recordings, use normal Python/model dependencies and set:
NEXT_WORD_APP_DIR: repository app directory containing our_model.py.
NEXT_WORD_TINY_DIR: runtime/tiny (tokenizer and selected checkpoint files).
SMOLLM_BASE_DIR: previously downloaded pinned SmolLM2-360M base directory.
SMOLLM_ADAPTER_DIR: runtime/uveitis-adapter.
No author home folder or model directory is assumed. The extractors do not
download models or fine-tune. Existing recordings retain their original hashes
and are not replaced during the revised instructor-kit build.
