"""Download only the pinned official model's dependencies, with LFS verification."""

import base64
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "references" / "simulation"
REPO = "pollen-robotics/reachy_mini"
COMMIT = "44ef44873ed3e8cb8052801771b799dd85522b6a"
PREFIX = "src/reachy_mini/descriptions/reachy_mini/mjcf/"
SOURCES = {
    "LICENSE": "LICENSE",
    "upstream_pyproject.toml": "pyproject.toml",
    "kinematics_data.json": "src/reachy_mini/assets/kinematics_data.json",
    "analytical_kinematics.py": "src/reachy_mini/kinematics/analytical_kinematics.py",
    "backend.py": "src/reachy_mini/daemon/backend/mujoco/backend.py",
    "mjcf/reachy_mini.xml": PREFIX + "reachy_mini.xml",
    "mjcf/scene.xml": PREFIX + "scene.xml",
    "mjcf/scenes/empty.xml": PREFIX + "scenes/empty.xml",
    "mjcf/joints_properties.xml": PREFIX + "joints_properties.xml",
    "mjcf/additional.xml": PREFIX + "additional.xml",
}


def download(local: str, source: str) -> dict:
    api = f"repos/{REPO}/contents/{source}?ref={COMMIT}"
    entry = json.loads(subprocess.check_output(["gh", "api", api]))
    content = base64.b64decode(entry["content"])
    lfs_sha = None
    if content.startswith(b"version https://git-lfs.github.com/spec/v1"):
        lines = content.decode().splitlines()
        lfs_sha = lines[1].split("sha256:")[1]
        size = int(lines[2].split()[1])
        url = f"https://media.githubusercontent.com/media/{REPO}/{COMMIT}/{source}"
        with urllib.request.urlopen(url, timeout=120) as response:
            content = response.read()
        if len(content) != size or hashlib.sha256(content).hexdigest() != lfs_sha:
            raise ValueError(f"LFS content verification failed: {source}")
    else:
        blob = b"blob " + str(len(content)).encode() + b"\0" + content
        if hashlib.sha1(blob).hexdigest() != entry["sha"]:
            raise ValueError(f"Git blob verification failed: {source}")
    path = REFERENCE / local
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return {
        "path": local, "upstream_path": source, "commit": COMMIT,
        "git_blob_sha1": entry["sha"], "lfs_sha256": lfs_sha,
        "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content),
    }


def main() -> None:
    REFERENCE.mkdir(parents=True, exist_ok=True)
    manifest_path = REFERENCE / "provenance.json"
    if manifest_path.exists():
        # On reruns use the original inventory, not a newly inferred asset set.
        manifest = json.loads(manifest_path.read_text())
        if manifest["commit"] != COMMIT:
            raise ValueError("Manifest commit differs from downloader pin")
        sources = {f["path"]: f["upstream_path"] for f in manifest["files"]}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            fetched = list(pool.map(lambda item: download(*item), sources.items()))
        if sorted(fetched, key=lambda f: f["path"]) != manifest["files"]:
            raise ValueError("Downloaded inventory differs from pinned provenance")
    else:
        records = [download(local, source) for local, source in SOURCES.items()]
        xml = ET.parse(REFERENCE / "mjcf/reachy_mini.xml")
        meshes = sorted({mesh.attrib["file"] for mesh in xml.findall(".//asset/mesh")})
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            records.extend(pool.map(
                lambda name: download("mjcf/assets/" + name, PREFIX + "assets/" + name),
                meshes,
            ))
        manifest = {
            "repository": REPO, "commit": COMMIT, "license": "Apache-2.0",
            "classification": "UPSTREAM_REFERENCE_ONLY_NOT_PRINT_OR_PROTOTYPE_READY",
            "attribution": "Pollen Robotics and reachy_mini contributors; see LICENSE",
            "files": sorted(records, key=lambda f: f["path"]),
        }
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"commit": COMMIT, "files": len(manifest["files"]),
                      "bytes": sum(f["bytes"] for f in manifest["files"])}))


if __name__ == "__main__":
    main()
