"""Assemble a single LaTeX manuscript and bibliography for a Springer project."""

import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PAPER = Path(__file__).resolve().parents[1] / "paper"
INCLUDE = re.compile(r"\\input(?:\{([\w.-]+)\}| +([\w.-]+))")


def expand(name, stack=()):
    path = (PAPER / name).with_suffix(".tex")
    if path in stack or path.parent != PAPER:
        raise ValueError(f"Invalid include {name}")

    def inline(m):
        return expand(m[1] or m[2], (*stack, path)).rstrip("\n")

    return INCLUDE.sub(inline, path.read_text(encoding="utf-8"))


def bundle(output):
    tex = expand("paper_ethics").replace(
        r"\bibliography{esem,ethics}", r"\bibliography{references}"
    )
    if r"\input" in tex or tex.count(r"\bibliography{references}") != 1:
        raise ValueError("Check input and bibliography directives")
    bib = "\n".join(
        (PAPER / f"{name}.bib").read_text(encoding="utf-8")
        for name in ("esem", "ethics")
    )
    with ZipFile(output, "w") as archive:
        for name, data in [("main.tex", tex), ("references.bib", bib)]:
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    bundle(sys.argv[1])
