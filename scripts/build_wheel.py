"""Build a platform wheel from a verified LLVM release archive."""

import argparse
import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from wheel.wheelfile import WheelFile

VERSION = "19.1.3"
ROOT = Path(__file__).resolve().parents[1]
# SHA-256 values from the JSONL attestations attached to llvmorg-19.1.3.
RELEASES = {
    "Linux-X64": (
        "052a5ee117782aab5893dba2cdf2cb97c3d873f7a50ba6b1690594161c75c519",
        "libclang.so",
        "linux_x86_64",
    ),
    "Windows-X64": (
        "1077267ca353a1e236055ed4b57d6a404d09c40b01bd27dc882870395cdc1aae",
        "libclang.dll",
        "win_amd64",
    ),
    "macOS-ARM64": (
        "80a54a467e9e770a76ba9670e89a235224ec47578cc4d4dbd928592813732518",
        "libclang.dylib",
        "macosx_14_0_arm64",
    ),
}


def verify(archive, target):
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != RELEASES[target][0]:
            raise ValueError(f"Unexpected checksum for {archive}")


def extract(archive, target, destination):
    # Only copy regular library files. Never unpack archive-controlled paths or links.
    folder, pattern = {
        "Windows-X64": ("bin", "libclang.dll"),
        "Linux-X64": ("lib", "libclang.so*"),
        "macOS-ARM64": ("lib", "libclang*.dylib"),
    }[target]
    with tarfile.open(archive, "r|xz") as tar:
        for item in tar:
            path = Path(item.name)
            if (
                not item.isfile()
                or path.parent.name != folder
                or not path.match(pattern)
            ):
                continue
            print(path, flush=True)
            with (
                tar.extractfile(item) as source,
                (destination / path.name).open("wb") as out,
            ):
                shutil.copyfileobj(source, out)
            return


def pack(native, platform, output):
    stem = f"xcut_libclang-{VERSION}"
    info = stem + ".dist-info"
    tag = f"py3-none-{platform}"
    output.mkdir(parents=True, exist_ok=True)
    with WheelFile(str(output / f"{stem}-{tag}.whl"), "w") as wheel:
        for file in sorted((ROOT / "python/clang").rglob("*.py")):
            wheel.write(file, file.relative_to(ROOT / "python").as_posix())
        for file in sorted(native.iterdir()):
            wheel.write(file, "clang/native/" + file.name)
        wheel.write(ROOT / "LICENSE.TXT", info + "/licenses/LICENSE.TXT")
        if platform.startswith("linux"):
            wheel.write(ROOT / "LICENSE.zstd", info + "/licenses/LICENSE.zstd")
        wheel.writestr(
            info + "/METADATA",
            f"""Metadata-Version: 2.4
Name: xcut-libclang
Version: {VERSION}
Summary: LLVM Clang Python bindings and bundled native runtime for xcut
Requires-Python: >=3.10
License-Expression: Apache-2.0 WITH LLVM-exception
License-File: LICENSE.TXT
""",
        )
        wheel.writestr(
            info + "/WHEEL",
            f"""Wheel-Version: 1.0
Generator: xcut-libclang
Root-Is-Purelib: false
Tag: {tag}
""",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=RELEASES)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        archive = args.archive
        if archive is None:
            archive = Path(temp) / f"LLVM-{VERSION}-{args.target}.tar.xz"
            url = f"https://github.com/llvm/llvm-project/releases/download/llvmorg-{VERSION}/{archive.name}"
            urllib.request.urlretrieve(url, archive)
        verify(archive, args.target)
        native = Path(temp) / "native"
        native.mkdir()
        extract(archive, args.target, native)
        _, name, platform = RELEASES[args.target]
        candidates = list(native.glob("libclang*"))
        if len(candidates) != 1:
            raise ValueError(f"Expected one libclang library, found {candidates}")
        if candidates[0].name != name:
            candidates[0].rename(native / name)
        if args.target == "Linux-X64":
            raw = Path(temp) / "raw"
            pack(native, platform, raw)
            subprocess.run(
                [
                    "auditwheel",
                    "repair",
                    "--strip",
                    "--plat",
                    "manylinux_2_34_x86_64",
                    "-w",
                    str(args.output),
                    str(next(raw.glob("*.whl"))),
                ],
                check=True,
            )
        else:
            pack(native, platform, args.output)


if __name__ == "__main__":
    main()
