"""Check archive selection before downloading the LLVM toolchain."""

import io
import tarfile
import tempfile
import unittest
from pathlib import Path

from build_wheel import extract


class ArchiveTests(unittest.TestCase):
    def test_macos_selects_c_api_even_when_cpp_library_comes_first(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "llvm.tar.xz"
            with tarfile.open(archive, "w:xz") as tar:
                for name in ("libclang-cpp.dylib", "libclang.dylib"):
                    item = tarfile.TarInfo("LLVM/lib/" + name)
                    item.size = len(name)
                    tar.addfile(item, io.BytesIO(name.encode()))
            extract(archive, "macOS-ARM64", root)
            self.assertEqual((root / "libclang.dylib").read_bytes(), b"libclang.dylib")
            self.assertFalse((root / "libclang-cpp.dylib").exists())


if __name__ == "__main__":
    unittest.main()
