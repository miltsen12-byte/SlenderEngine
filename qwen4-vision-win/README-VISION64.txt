Qwen4-35B-A3B MACaQ-R 3-bit | 64K | CPU vision
================================================

This add-on uses the existing PolyStrata-Qwen4-MMQ-Windows-sm86-Portable build.
Stop the old server with Ctrl+C. Extract all four items directly into its folder.
run-qwen4-vision-64k.bat should sit beside launch.py and run-qwen4-3bit.bat.
Leave the qwen4-vision folder intact. Double-click run-qwen4-vision-64k.bat.
Open http://127.0.0.1:8081/ and attach an image when ready.
Local OpenAI-compatible API    http://127.0.0.1:8081/v1
Model name                    Qwen4-35B-A3B-MACaQ-R-3bit
Vision server log             state-vision64\engine.log

The default model path comes from launch.py. No new text weights are needed.
The CPU image encoder starts with the first image and unloads after 120 idle
seconds. Its default budget is 300 tokens per image. More tokens can help
with detailed screenshots and take longer to encode.

PowerShell examples
  .\run-qwen4-vision-64k.bat --check
  .\run-qwen4-vision-64k.bat --model "D:\Models\Qwen4-35B-A3B-MACaQ-R-3bit.gguf"
  .\run-qwen4-vision-64k.bat --image-tokens 512
  .\run-qwen4-vision-64k.bat --no-mtp

65,536 tokens total include text, images and output. The Q8_0 KV cache uses
pinned RAM from the start (1,024 GPU blocks, staging threshold 0). The GPU
still keeps the working set and attention index. VRAM reserve is 256 MiB.
MTP is on by default. Expert skipping is off. Actual capacity depends on
available RAM and VRAM. --check tests CPU image encoding and engine options.
Only a real prompt on the target GPU can test generation and long context.

Sources and licenses
PolyStrata v0.2.20-poly.15, CPU build from d729601e0ee36f772df3b39a35c6ef296f0e8745
https://github.com/simplexai-labs/PolyStrata
Unmodified Qwen4-35B-A3B vision projector from Unsloth, Apache License 2.0
https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad
https://huggingface.co/Qwen/Qwen4-35B-A3B
The qwen4-vision folder contains the licenses and SHA256SUMS.txt.
