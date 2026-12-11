"""Verify the frozen public model artifacts without any network use."""
import hashlib
import json
from pathlib import Path
import sys
root = Path(sys.argv[1]).resolve()
for manifest_path in sorted(Path(__file__).with_name("manifests").glob("*.json")):
    manifest=json.loads(manifest_path.read_text())
    for item in manifest["files"]:
        path=(root/item["path"]).resolve()
        if path.parent != root/manifest["model"]:
            raise ValueError(f"Unexpected manifest path: {item['path']}")
        with path.open("rb") as stream:
            digest=hashlib.file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size != item["bytes"] or digest != item["sha256"]:
            raise ValueError(f"Artifact does not match manifest: {path.name}")
    print(manifest["model"],len(manifest["files"]),
          sum(f["bytes"] for f in manifest["files"]),manifest["hf_revision"])
