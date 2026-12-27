"""Regression tests for placed source geometry and partial nesting results."""
import itertools
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from freecad_bridges import App, Part, QtGui, rectangle
from PySide import QtCore
from Nesting1stGui import NestingTaskPanel
from Nesting1stPreviewDoc import PreviewDocManager
from Nesting1stRelayout import NestingRelayoutManager
from Nesting1stResult import NestingResultImporter
from Nesting1stResultDXF import result_parts


class PreviewTests(unittest.TestCase):
    def tearDown(self):
        for name in list(App.listDocuments()):
            App.closeDocument(name)

    def test_alignment_preserves_existing_rotation_and_drilled_side(self):
        doc = App.newDocument()
        obj = doc.addObject('Part::Feature', 'Solid')
        # The local thickness axis is X. A blind bore opens on the +X side.
        obj.Shape = Part.makeBox(18, 1800, 350).cut(
            Part.makeCylinder(5, 10, App.Vector(10, 50, 50), App.Vector(1, 0, 0)))
        for angle in (-90, 90, 27):
            for manager in (PreviewDocManager(None), NestingRelayoutManager()):
                obj.Placement = App.Placement(App.Vector(90, 40, 35),
                                              App.Rotation(App.Vector(0, 1, 0), angle))
                rot = manager.align_to_largest_face(obj)
                obj.Placement = App.Placement(App.Vector(), rot)
                self.assertAlmostEqual(obj.Shape.BoundBox.ZLength, 18)
                top = max(obj.Shape.Faces, key=lambda face: face.CenterOfMass.z)
                self.assertEqual(len(top.Wires), 2)

    def test_unplaced_copies_retain_solid_and_select_source_row(self):
        shape = Part.makeBox(150, 40, 8).cut(Part.makeCylinder(5, 8, App.Vector(20, 20, 0)))
        source = dict(part_id='part_0', source_part_index=0, label='Board',
                      preview_object_name='Solid015', source_type='3d',
                      shape_brep=shape.exportBrepToString(), normalization_offset=[0, 0, 0],
                      points=rectangle(0, 0, 150, 40))
        data = dict(sheets=[dict(width=200, height=60, sheet_instance_index=0)],
                    sourceParts=[source], unplaced=[dict(source_part_index=0)] * 3,
                    placements=[dict(source_part_index=0, instance_index=0,
                                     sheet_instance_index=0, x=5, y=5)])
        table = QtGui.QTableWidget(2, 1)
        item = QtGui.QTableWidgetItem('Different label')
        item.setData(QtCore.Qt.UserRole, 'Solid015')
        table.setItem(1, 0, item)
        panel = SimpleNamespace(table=table, control_rows=0, _suppress_selection_update=False,
                                display_units='mm', preview_doc_name='Nesting_Preview')
        importer = NestingResultImporter(panel)
        with patch.object(importer, '_make_annotation', return_value=None) as annotate:
            self.assertTrue(importer.import_result(data, show_summary=False))
        _, position, size = annotate.call_args.args
        self.assertEqual(size, 3 * annotate.call_args_list[0].args[2])
        self.assertAlmostEqual(position.y, -3 * 50)
        doc = importer.result_doc
        parts = [o for o in doc.Unplaced_parts.Group if hasattr(o, 'NestingPreviewName')]
        self.assertEqual(len(parts), 3)
        self.assertEqual(len(result_parts(doc)), 1)
        border = doc.Unplaced_border.Shape.BoundBox
        self.assertAlmostEqual(border.YMax, -3 * (50 + 1.6 * 12))
        for obj in parts:
            self.assertAlmostEqual(obj.Shape.Volume, shape.Volume)
            box = obj.Shape.BoundBox
            self.assertTrue(border.XMin < box.XMin < box.XMax < border.XMax)
            self.assertTrue(border.YMin < box.YMin < box.YMax < border.YMax < 0)
        for a, b in itertools.combinations(parts, 2):
            self.assertFalse(a.Shape.BoundBox.intersect(b.Shape.BoundBox))
        observer = NestingTaskPanel._SelectionObserver(panel)
        observer.addSelection(doc.Name, parts[1].Name, 'Face1')
        self.assertEqual([r.row() for r in table.selectionModel().selectedRows()], [1])


if __name__ == '__main__':
    unittest.main()
