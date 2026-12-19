# Windows RTX 3050 Vision Build

This package contains the CUDA slenderengine.exe build with the in-process strata_vision encoder, plus the Python Web UI/API required for image chat.

## Files to place

Put the Qwen4-35B-A3B model GGUF shard(s) and its Qwen4-compatible Qwen3-VL mmproj GGUF under D:\Models\. The launcher searches recursively in that directory. It prefers mmproj-F16, then mmproj-BF16, then any file containing mmproj in its name.

The model should be a Qwen4-35B-A3B GGUF. For a split model, pass the first shard (00001-of-...gguf) to the launcher if automatic discovery does not find it.

## Launch

Double-click run-qwen4-vision.bat or run:

    run-qwen4-vision.bat

Optional explicit paths:

    run-qwen4-vision.bat "D:\Models\your-qwen4-model-00001-of-00002.gguf" "D:\Models\mmproj-F16.gguf"

The first run offers to create a local .venv and install only the Python server dependencies. The C++ engine and CUDA runtime DLLs are already included in the package.

Open http://127.0.0.1:8081 once the model has started. The Web UI supports image attachments and the server exposes the OpenAI-compatible API.

## RTX 3050 memory settings

The launcher sets a 65,536-token context, int8 KV, and a 4,096-token GPU-resident KV window. On the 4 GB RTX 3050, SlenderEngine's automatic low-VRAM profile backs the remaining KV allocation with host RAM and uses lazy chunk allocation. The mmproj is staged in pinned host memory and the vision encoder streams it only while encoding an image; it does not reserve a permanent 2 GiB VRAM block.

If a folder contains several different Qwen4 model variants, pass the exact first shard as argument 1 instead of relying on automatic selection. Use the matching Qwen4 projector only; a projector for another model family is not interchangeable.
