"""Check the portable server package. The remote probe only requests a GGUF header."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

from launch import TERM, NAME, ROOT, configuration, prepare
from serve import server

os.chdir(TERM)
assert (TERM / "serve" / "web" / "index.html").is_file()
opts = argparse.Namespace(host="127.0.0.1", port=8081, no_mtp=False, fast=False)
with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    f = work / "probe.gguf"
    cfg = configuration(f, work, opts)
    assert server.poly_engine(cfg)
    args = server.engine_args(cfg, announce=False)
    print("Default engine args:", args)
    assert "--no-draft" not in args and "--tail-skip" not in args
    assert args[args.index("--max-context") + 1] == "32768"
    url = f"https://huggingface.co/huawei-csl/{NAME}-GGUF/resolve/main/{NAME}.gguf"
    req = urllib.request.Request(url, headers={"Range": "bytes=0-16777215", "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=55) as r:
            length = r.headers.get("Content-Range", "").split("/")[-1]
            body = r.read(16 * 1024 * 1024)
    except (OSError, TimeoutError) as e:
        print("::warning::Hugging Face GGUF header unavailable: " + str(e)[:150])
    else:
        assert body[:4] == b"GGUF", "Unexpected header response"
        f.write_bytes(body)
        prepare(f, work, header_only=True, reported_size=int(length) if length.isdecimal() else None)
        tk = server.load_tokenizer(work / "tokenizer")
        sample = "Write a Python function that sums a list of integers."
        assert tk.decode(tk.encode(sample)) == sample
        print("MACaQ-R tokenizer round trip passed.")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, "-B", "-X", "utf8", "-m", "serve.server",
                          "--engine", "mock", "--host", "127.0.0.1", "--port", str(port)], cwd=TERM)
    try:
        for _ in range(60):
            if p.poll() is not None:
                raise RuntimeError(f"Server exited with {p.returncode}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=3) as response:
                    assert b'"data"' in response.read()
                    print("Portable API test passed using the mock engine.")
                    break
            except urllib.error.URLError:
                time.sleep(.5)
        else:
            raise TimeoutError("API did not respond")
    finally:
        p.terminate()
        p.wait(timeout=10)
