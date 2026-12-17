"""Start a self-contained PolyStrata server with the original single-file GGUF."""
import argparse
import json
import os
import shutil
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TERM = ROOT / "terminal"
ENGINE = ROOT / "engine-poly"
EXE = ENGINE / "strata-poly.exe"
DEFAULT_MODEL = Path(r"D:\Models\Qwen4-35B-A3B-MACaQ-R-3bit.gguf")
NAME = "Qwen4-35B-A3B-MACaQ-R-3bit"
PROFILE = TERM / "data" / "expert-profile-qwen4.txt"
sys.path[:0] = [str(TERM), str(TERM / "tools")]


def configuration(model, state, opts):
    args = ["--model", str(model), "--max-context", "32768",
            "--expert-profile", str(state / "expert-profile.txt"),
            "--ram-experts-mib", "-1", "--conversation-cache-mib", "0",
            "--kv", "q8_0", "--kv-block-cache", "1024",
            "--kv-block-stage-above", "1024", "--vram-reserve-mib", "384",
            "--prompt-batch", "512"]
    if opts.fast:
        args.extend(["--tail-skip", "4", "--defer-rank", "4"])
    if opts.no_mtp:
        args.append("--no-draft")
    return dict(exe=str(EXE), args=args, cwd=str(TERM), lib_dirs=[str(ENGINE)],
                tokenizer=str(state / "tokenizer"), arch="qwen4exp",
                model_name=NAME, display_name=NAME, port=opts.port, host=opts.host,
                log=str(state / "engine.log"), parallel=1,
                drafting="off" if opts.no_mtp else "mtp")


def prepare(model, state, header_only=False, reported_size=None):
    from gguf_reader import GGUFFile
    import strata_tokenizer
    gg = GGUFFile(model)
    meta = gg.metadata
    if meta.get("general.architecture") != "qwen4exp" or meta.get("qwen4exp.embedding_length") != 2048:
        raise ValueError("Expected the Qwen4-35B-A3B q4_lite GGUF.")
    if not any(t.name.startswith("blk.40.nextn.") for t in gg.tensors):
        raise ValueError("Embedded MTP tensors missing. Check the MACaQ-R GGUF.")
    lower_bound = gg.data_start + max(t.offset + (t.expected_bytes() or 1) for t in gg.tensors)
    size = reported_size if header_only else model.stat().st_size
    if size is not None and size < lower_bound:
        raise ValueError("The GGUF appears incomplete. Finish the download first.")
    print(f"Tensor data extends to byte {lower_bound:,}. Reported file size: {size}.")
    state.mkdir(exist_ok=True, parents=True)
    sig = str((str(model), model.stat().st_size, model.stat().st_mtime_ns))
    marker = state / "model.txt"
    tok = state / "tokenizer"
    if not (tok / "vocab.json").exists() or not marker.exists() or marker.read_text("utf-8") != sig:
        print("Extracting tokenizer from GGUF metadata...")
        strata_tokenizer.extract(model, state)
        marker.write_text(sig, encoding="utf-8")
    if not (state / "expert-profile.txt").exists():
        shutil.copyfile(PROFILE, state / "expert-profile.txt")
    print(f"Qwen4 GGUF header, embedded MTP and tokenizer checked ({len(gg.tensors)} tensors).")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--fast", action="store_true", help="Approximate expert skipping and deferral")
    ap.add_argument("--no-mtp", action="store_true")
    ap.add_argument("--check", action="store_true", help="Test package integrity without loading weights")
    opts = ap.parse_args()
    model = opts.model.resolve()
    os.chdir(TERM)
    os.environ["PATH"] = str(ENGINE) + os.pathsep + os.environ.get("PATH", "")
    for path in (EXE, PROFILE, TERM / "serve" / "web" / "index.html"):
        if not path.is_file():
            raise FileNotFoundError(f"Incomplete extraction. Missing {path}")
    from serve import server
    import gguf_reader, strata_tokenizer
    state = ROOT / "state"
    cfg = configuration(model, state, opts)
    if opts.check:
        import subprocess
        proc = subprocess.run([str(EXE), "--help"], capture_output=True, timeout=45)
        info = proc.stdout + proc.stderr
        if proc.returncode not in (0, 2) or b"qwen4exp" not in info:
            raise RuntimeError(f"Engine CLI failed (exit {proc.returncode})")
        if not server.poly_engine(cfg):
            raise RuntimeError("Server failed to identify the PolyStrata executable.")
        for arg in cfg["args"]:
            if arg.startswith("--") and arg.encode() not in info:
                raise ValueError("Unknown engine option " + arg)
        if model.is_file():
            prepare(model, state)
        else:
            print("Local GGUF check skipped. No file at", model)
        print("Engine startup, server imports and command options passed. No GPU inference tested.")
        return 0
    if not model.is_file():
        raise FileNotFoundError(f"Expected {model}\nUse --model with the path to your GGUF.")
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind((opts.host, opts.port))
        except OSError as e:
            raise OSError(f"Cannot bind to {opts.host}:{opts.port}. Other servers were left running. {e}") from e
    prepare(model, state)
    config_path = TERM / "strata-qwen4-macaqr.json"
    config_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"{NAME}  |  32K  |  Q8 KV  |  MTP {'off' if opts.no_mtp else 'on'}")
    if opts.fast:
        print("Fast mode uses approximate routing. Check structured outputs before using them.")
    if opts.host == "0.0.0.0" and not os.environ.get("STRATA_API_KEY"):
        print("LAN access enabled without a key. Use --host 127.0.0.1 for local access only.")
    print(f"API when ready: http://127.0.0.1:{opts.port}/v1")
    return server.main(["--engine", "strata", "--config", str(config_path),
                        "--port", str(opts.port), "--host", opts.host])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except (OSError, RuntimeError, ValueError) as e:
        sys.exit(f"Qwen4 startup failed: {e}")
