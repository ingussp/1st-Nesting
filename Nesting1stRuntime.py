"""Executable selection and immutable geometry for a nesting job."""

import os
import sys


def find_executable():
    """Return the path to the CLI-nesting executable.

    Prefer the binary bundled in the `clinesting` PyPI package. Fall back to a
    manually placed binary in the workbench folder.
    """
    try:
        from clinesting import binary_path
        return str(binary_path())
    except (ImportError, FileNotFoundError):
        pass
    name = "clinesting.exe" if sys.platform == "win32" else "clinesting"
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
    if os.path.isfile(local):
        return local
    return None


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
