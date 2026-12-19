"""CPU image input for the portable Windows PolyStrata Qwen4 MMQ package."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from launch import DEFAULT_MODEL, ENGINE, EXE, NAME, ROOT, TERM, prepare
from serve import server

VISION = ROOT / "qwen4-vision"
READER = VISION / "strata-vision.exe"
PROJECTOR = VISION / "mmproj-BF16.gguf"
DIGEST = "db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e"
STATE = ROOT / "state-vision64"
CONFIG = TERM / "strata-qwen4-vision64.json"


def configuration(model, opts):
    args = ["--model", str(model), "--max-context", "65536",
            "--expert-profile", str(STATE / "expert-profile.txt"),
            "--ram-experts-mib", "-1", "--conversation-cache-mib", "0",
            "--kv", "q8_0", "--kv-block-cache", "1024",
            "--kv-block-stage-above", "0", "--vram-reserve-mib", "256",
            "--prompt-batch", "512"]
    if opts.no_mtp:
        args.append("--no-draft")
    return dict(exe=str(EXE), args=args, cwd=str(TERM), lib_dirs=[str(ENGINE)],
                tokenizer=str(STATE / "tokenizer"), arch="qwen4exp", model_name=NAME,
                display_name=NAME, port=opts.port, host="127.0.0.1", parallel=1,
                log=str(STATE / "engine.log"), drafting="off" if opts.no_mtp else "mtp",
                vision=dict(exe=str(READER), mmproj=str(PROJECTOR), model=str(model),
                            gpu=False, threads=max(1, (os.cpu_count() or 8) // 2),
                            max_tokens=opts.image_tokens, elastic=True, elastic_idle_s=120))


def validate(cfg):
    for path in (EXE, READER, PROJECTOR):
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}. Extract the full add-on beside launch.py.")
    if PROJECTOR.stat().st_size != 902822144:
        raise ValueError("Unexpected projector length. Re-extract the add-on.")
    with PROJECTOR.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError("Projector checksum failed. Re-extract the add-on.")
    actual = server.engine_args(cfg, announce=False)
    flags = ("--max-context", "--kv", "--kv-block-cache", "--kv-block-stage-above",
             "--vram-reserve-mib", "--ram-experts-mib")
    for flag in flags:
        if actual.count(flag) != 1 or actual[actual.index(flag)+1] != cfg["args"][cfg["args"].index(flag)+1]:
            raise RuntimeError(f"Server changed the requested setting for {flag}")
    if any(k in actual for k in ("--kv-whole", "--batch", "--basinkv", "--tail-skip", "--defer-rank")):
        raise RuntimeError("Conflicting cache or routing settings detected.")
    if ("--no-draft" in actual) != (cfg["drafting"] == "off"):
        raise RuntimeError("Unexpected MTP setting.")


def check(cfg):
    from PIL import Image
    out = subprocess.run([str(EXE), "--help"], capture_output=True, timeout=45)
    usage = out.stdout + out.stderr
    if out.returncode not in (0, 2) or b"qwen4exp" not in usage or not server.poly_engine(cfg):
        raise RuntimeError("Expected the portable Qwen4 engine.")
    for flag in cfg["args"]:
        if flag.startswith("--") and flag.encode() not in usage:
            raise RuntimeError("Unsupported engine option " + flag)
    print("Engine arguments verified", server.engine_args(cfg, announce=False))
    reader = server.Vision(cfg["vision"], env=server.vision_env(cfg, os.environ.copy()))
    try:
        if not reader.cpu_only or not reader.elastic:
            raise RuntimeError("Expected the on-demand CPU encoder.")
        reader.restart()
        buf = io.BytesIO()
        im = Image.new("RGB", (320, 256), "navy")
        im.paste("yellow", (48, 40, 200, 180))
        im.save(buf, format="PNG")
        entry, tokens = reader.encode(buf.getvalue())
        size = entry.stat().st_size if isinstance(entry, Path) else entry.nbytes
        if tokens < 1 or size <= 0:
            raise RuntimeError("Empty image encoding.")
        print(f"CPU vision passed. {tokens} image tokens, {size} bytes of embeddings.")
    finally:
        reader.shutdown()
    print("This check does not run CUDA inference.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--image-tokens", type=int, default=300, help="Image token budget (default 300)")
    ap.add_argument("--no-mtp", action="store_true")
    ap.add_argument("--check", action="store_true", help="Test actual CPU image encoding without the GPU")
    opts = ap.parse_args()
    if not (1 <= opts.port <= 65535 and 64 <= opts.image_tokens <= 4096):
        ap.error("Use a port from 1 to 65535 and an image token budget from 64 to 4096.")
    model = opts.model.resolve()
    os.chdir(TERM)
    os.environ["PATH"] = str(ENGINE) + os.pathsep + os.environ.get("PATH", "")
    cfg = configuration(model, opts)
    print(f"Qwen4 64K | RAM-backed Q8 KV from start | CPU vision | MTP {'off' if opts.no_mtp else 'on'}")
    validate(cfg)
    if opts.check:
        if model.is_file():
            prepare(model, STATE)
        else:
            print("Local model absent. Checking the image encoder and engine options only.")
        check(cfg)
        return 0
    if not model.is_file():
        raise FileNotFoundError(f"Expected {model}. Pass --model with your GGUF path.")
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind((cfg["host"], opts.port))
        except OSError as e:
            raise OSError(f"Port {opts.port} unavailable. Stop the previous server or use --port.") from e
    prepare(model, STATE)
    CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"Open http://127.0.0.1:{opts.port}/ when ready. The CPU encoder loads on the first picture.")
    return server.main(["--engine", "strata", "--config", str(CONFIG),
                        "--port", str(opts.port), "--host", cfg["host"]])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        sys.exit(f"Qwen4 vision startup failed: {e}")
