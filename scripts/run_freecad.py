"""Run a Python CAD script using FreeCAD's isolated, bundled interpreter."""

import argparse
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--freecad-app",
        type=Path,
        default=Path("/Applications/FreeCAD.app"),
    )
    parser.add_argument("script", type=Path)
    parser.add_argument("script_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    resources = args.freecad_app.resolve() / "Contents" / "Resources"
    interpreter = resources / "bin" / "python"
    library = resources / "lib"
    script = args.script.resolve()
    if not interpreter.is_file() or not (library / "FreeCAD.so").is_file():
        parser.error(f"FreeCAD's bundled Python/API were not found in {resources}")
    if not script.is_file():
        parser.error(f"CAD script does not exist: {script}")

    environment = os.environ.copy()
    environment.pop("PYTHONHOME", None)
    environment.pop("PYTHONPATH", None)
    bootstrap = (
        "import runpy, sys; from pathlib import Path; "
        "library, script, *arguments = sys.argv[1:]; "
        "sys.path.insert(0, library); "
        "sys.path.insert(1, str(Path(script).parent)); "
        "sys.argv = [script, *arguments]; "
        "runpy.run_path(script, run_name='__main__')"
    )
    result = subprocess.run(
        [str(interpreter), "-I", "-c", bootstrap, str(library), str(script),
         *args.script_args],
        env=environment,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
