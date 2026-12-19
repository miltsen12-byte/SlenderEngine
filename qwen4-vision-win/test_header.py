"""CI only. Validate the model's image markers without downloading the weights."""
import tempfile
import urllib.request
from pathlib import Path
from launch import NAME, prepare
from serve import server

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    f = folder / "header.gguf"
    url = f"https://huggingface.co/huawei-csl/{NAME}-GGUF/resolve/main/{NAME}.gguf"
    request = urllib.request.Request(url, headers={"Range": "bytes=0-16777215", "Accept-Encoding": "identity"})
    with urllib.request.urlopen(request, timeout=65) as response:
        length = response.headers.get("Content-Range", "").split("/")[-1]
        f.write_bytes(response.read(16 * 1024 * 1024))
    prepare(f, folder, header_only=True, reported_size=int(length) if length.isdecimal() else None)
    tok = server.load_tokenizer(folder / "tokenizer")
    markers = ["<|vision_start|>", "<|image_pad|>", "<|vision_end|>"]
    ids = [tok.encode(text, parse_special=True) for text in markers]
    print("Vision markers", dict(zip(markers, ids)))
    assert all(len(x) == 1 for x in ids) and len({x[0] for x in ids}) == 3
