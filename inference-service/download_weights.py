"""Fetch the model weights (about 2 GB) into WEIGHTS_DIR. Safe to run again: finished files are kept."""

import os
from pathlib import Path

from huggingface_hub import hf_hub_download

weights = Path(os.environ.get("WEIGHTS_DIR", "/weights"))
hf_hub_download("fashn-ai/fashn-vton-1.5", "model.safetensors", local_dir=weights)
for name in ("yolox_l.onnx", "dw-ll_ucoco_384.onnx"):
    hf_hub_download("fashn-ai/DWPose", name, local_dir=weights / "dwpose")
print(f"Weights ready in {weights}")
