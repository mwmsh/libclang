# xcut-libclang 19.1.3

Python bindings from [sighingnow/libclang](https://github.com/sighingnow/libclang/tree/4fb1d602b96d607e90c1050db290933631d83c6e)
with the matching native library from the [LLVM 19.1.3 release](https://github.com/llvm/llvm-project/releases/tag/llvmorg-19.1.3).
LLVM 19 provides spelling locations for references inside macro bodies.

## Install a wheel

Use a fresh environment. The distributions `clang`, `libclang` and `xcut-libclang` all own the
`clang` Python namespace. Install only one of them in an environment.

```sh
python -m venv .venv
.venv/bin/python -m pip install --no-index --find-links dist xcut-libclang==19.1.3
.venv/bin/python -I scripts/check_wheel.py
```

On Windows x64, use 64-bit Python and the [Microsoft Visual C++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe). In PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links dist xcut-libclang==19.1.3
.\.venv\Scripts\python.exe -I scripts\check_wheel.py
```

The check loads the packaged library and verifies the spelling of a nested macro reference.
The wheel supplies libclang for parsing. Compiling and linking C programs still requires a toolchain.

## Build

Use Python 3.11 or newer for the build. From the repository root on Linux x86-64:

```sh
python -m pip install wheel==0.48.0 auditwheel==6.8.2 patchelf==0.19.3.0
python scripts/build_wheel.py Linux-X64
auditwheel show dist/*manylinux*.whl
```

Linux wheels target glibc 2.34 or newer. The LLVM binary includes LLVM code.
Auditwheel bundles zstd and checks dependencies against the manylinux policy.
For macOS on Apple Silicon:

```sh
python -m pip install wheel==0.48.0
python scripts/build_wheel.py macOS-ARM64
```

For Windows x64:

```powershell
py -3.14 -m pip install wheel==0.48.0
py -3.14 scripts\build_wheel.py Windows-X64
```

Use `--archive PATH` to reuse the target's official LLVM tar.xz archive. The builder verifies
SHA-256 against the pinned release attestation digest before extracting the shared library.
Builds produce wheels in `dist/`. GitHub Actions tests each wheel in a fresh environment on Linux x86-64, macOS ARM64 and Windows x64 and
uploads each as a separate artifact. Pushing the v19.1.3 tag on mwmsh/libclang publishes the tested wheels and SHA256SUMS to GitHub Releases.

## Licensing

LLVM and its bindings are distributed under Apache-2.0 WITH LLVM-exception (LICENSE.TXT).
The bundled Linux zstd runtime uses the BSD license (LICENSE.zstd).
