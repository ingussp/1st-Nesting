"""Executable selection and immutable geometry for a nesting job."""

import os
import re
import subprocess
import sys


def _engine_paths():
    """Local first, so an equal release keeps a workbench-specific build."""
    name = "clinesting.exe" if sys.platform == "win32" else "clinesting"
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    if os.path.isfile(local):
        yield local
    try:
        from clinesting import binary_path
        bundled = os.path.abspath(os.fspath(binary_path()))
    except (ImportError, OSError):
        return
    if os.path.isfile(bundled) and not (os.path.isfile(local) and os.path.samefile(local, bundled)):
        yield bundled


def _engine_version(path):
    result = subprocess.run(
        [path, "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=3,
        check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    match = re.search(r"(?im)^[ \t]*(?:clinesting[ \t]+)?v?([0-9]+(?:\.[0-9]+)+)[ \t]*$",
                      result.stdout)
    if not match:
        raise ValueError("Unrecognized output from clinesting --version")
    return match.group(1)


def find_engine(cancelled=None):
    """Probe fresh binaries for every run. Return (path, display version) or None."""
    best = best_key = None
    failures = []
    for path in _engine_paths():
        if cancelled is not None and cancelled.is_set():
            return None
        try:
            version = _engine_version(path)
            # Compare components numerically, treating 1.04 and 1.4.0 as equal.
            key = [int(component) for component in version.split(".")]
            while len(key) > 1 and key[-1] == 0:
                key.pop()
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            failures.append(f"{path}: {exc}")
            continue
        if best_key is None or key > best_key:
            best, best_key = (path, version), key
    if best is None and failures:
        raise RuntimeError("\n".join(failures))
    return best


def find_executable():
    """Keep the original path-only interface for callers that do not need a version."""
    engine = find_engine()
    return engine[0] if engine else None


def snapshot_part(obj, deflection, candidates=None):
    """Capture the visible shape with its existing Placement and face orientation.

    BREP includes curved geometry and the displayed top/bottom orientation.
    Never derive the result from a later, mutable preview object.
    """
    from Nesting1stExport import _extract_part_candidate_wires, _points_min_xy
    if candidates is None:
        candidates = _extract_part_candidate_wires(obj, deflection)
    ox, oy = _points_min_xy(candidates[0])
    record = {
        "shape_brep": obj.Shape.exportBrepToString(),
        "normalization_offset": [ox, oy, obj.Shape.BoundBox.ZMin],
        "display": {},
    }
    try:
        view = obj.ViewObject
        record["display"] = {
            "shape_color": list(view.ShapeColor),
            "line_color": list(view.LineColor),
            "transparency": view.Transparency,
            "face_colors": [list(color) for color in view.DiffuseColor],
        }
    except (AttributeError, TypeError):
        pass
    return record
