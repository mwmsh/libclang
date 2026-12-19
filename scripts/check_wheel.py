"""Run in a new environment after installing only the built wheel."""

import ctypes
from importlib.metadata import version
from pathlib import Path

from clang import cindex

assert version("xcut-libclang") == "19.1.3"
lib = cindex.conf.lib
path = Path(lib._name).resolve()
assert path.parent == Path(cindex.__file__).resolve().parent / "native", path
source = "int target;\n#define INNER (target + 1)\n#define OUTER INNER\nint f(void) { return OUTER; }\n"
unit = cindex.Index.create().parse("smoke.c", unsaved_files=[("smoke.c", source)])
assert not list(unit.diagnostics), list(unit.diagnostics)
(use,) = (
    c for c in unit.cursor.walk_preorder() if c.kind == cindex.CursorKind.DECL_REF_EXPR
)
assert use.referenced.spelling == "target"
offset = ctypes.c_uint()
lib.clang_getSpellingLocation(use.location, None, None, None, ctypes.byref(offset))
assert offset.value == source.index("target +"), offset.value
if Path("/proc/self/maps").exists():
    for line in Path("/proc/self/maps").read_text().splitlines():
        if "/libLLVM" in line or "/libclang" in line:
            assert (
                Path(cindex.__file__).resolve().parent.parent
                in Path(line.split()[-1]).parents
            ), line
print(f"Verified nested macro spelling with {path}")
