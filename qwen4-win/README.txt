PolyStrata for Qwen4-35B-A3B MACaQ-R 3-bit
==========================================

Windows x64 / GeForce RTX 3050 Laptop 4 GB (sm_86) / CUDA 13.3
PolyStrata v0.2.20-poly.15 / d729601e0ee36f772df3b39a35c6ef296f0e8745

Extract the entire ZIP into its own writable directory, such as D:\PolyStrata-Qwen4.
Keep your single model at D:\Models\Qwen4-35B-A3B-MACaQ-R-3bit.gguf.
Double-click run-qwen4-3bit.bat. An NVIDIA driver that supports CUDA 13 is required.
The runtime is included. The launcher extracts the tokenizer locally on first use.
Do not move just the executable into another installation.

API for Pi Agent    http://127.0.0.1:8081/v1
Model ID            Qwen4-35B-A3B-MACaQ-R-3bit
Browser             http://127.0.0.1:8081/
Stop                Ctrl+C in the console
Diagnostics         state\engine.log

The default bind is 0.0.0.0 on port 8081. This can allow other devices on the network to use the API.
For local access only, use run-qwen4-3bit.bat --host 127.0.0.1.
For authenticated network access set STRATA_API_KEY before starting and use that key in the client.
No other server is stopped automatically.

Optional commands in a terminal opened in the extracted directory
  .\run-qwen4-3bit.bat --check
  .\run-qwen4-3bit.bat --no-mtp
  .\run-qwen4-3bit.bat --fast
  .\run-qwen4-3bit.bat --model "D:\Models\Qwen4-35B-A3B-MACaQ-R-3bit.gguf" --port 8081

Default generation uses embedded MTP, 32,768 context, Q8 KV, a 1,024-block cache,
staging above 1,024 tokens, 384 MiB VRAM reserve and all available experts mapped
to system memory. Only --fast requests tail skipping and approximate deferral.
These can change answers and tool calls. No measured speed is promised.

--check verifies packaged startup and engine options. It does not use model weights
or exercise GPU inference. A real prompt on the target GPU is the inference test.
Source https://github.com/simplexai-labs/PolyStrata
Model https://huggingface.co/huawei-csl/Qwen4-35B-A3B-MACaQ-R-3bit-GGUF
