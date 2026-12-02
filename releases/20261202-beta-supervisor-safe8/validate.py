"""Verify that the BETA proposal promotes only the exact DEV Supervisor."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DEV_RELEASE = "releases/20261127-dev-supervisor-safe8/manifest.json"
EXPECTED_CHANGES = {
    "beta.json",
    ".github/workflows/validate-release-20261113.yaml",
    Path(__file__).resolve().relative_to(ROOT).as_posix(),
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def file_at(revision, path):
    return git("show", f"{revision}:{path}")


def main(base):
    receipt = json.loads(file_at(base, DEV_RELEASE))
    previous = receipt["previous_supervisor"]
    candidate = receipt["supervisor"]
    assert (previous, candidate) == ("2026.11.0.6", "2026.11.0.8")
    assert set(receipt["images"]) == {"aarch64", "amd64"}
    for channel in ("dev", "stable"):
        path = f"{channel}.json"
        assert file_at("HEAD", path) == file_at(base, path), f"{path} changed"
    dev = json.loads(file_at(base, "dev.json"))
    assert dev["supervisor"] == candidate

    before = file_at(base, "beta.json")
    beta = json.loads(before)
    assert beta["channel"] == "beta" and beta["supervisor"] == previous
    assert beta["images"]["supervisor"] == dev["images"]["supervisor"]
    old_line = f'"supervisor": "{previous}"'.encode()
    new_line = f'"supervisor": "{candidate}"'.encode()
    assert before.count(old_line) == 1
    assert file_at("HEAD", "beta.json") == before.replace(old_line, new_line, 1)

    changed = set(git("diff", "--name-only", base, "HEAD").decode().splitlines())
    assert changed == EXPECTED_CHANGES, changed
    print("PASS: BETA changes only Supervisor to the published DEV version.")


if __name__ == "__main__":
    main(sys.argv[1])
