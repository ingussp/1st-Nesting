"""Regression tests for placed source geometry and partial nesting results."""
import itertools
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from freecad_bridges import App, Part, QtGui, rectangle
from PySide import QtCore
from Nesting1stGui import NestingTaskPanel
from Nesting1stExport import (_extract_part_contours, _straight_panel_cap,
                              current_selected_holes, remember_hole_selection)
from Nesting1stPreviewDoc import PreviewDocManager
from Nesting1stRelayout import NestingRelayoutManager
from Nesting1stResult import NestingResultImporter
from Nesting1stResultDXF import result_parts


class PreviewTests(unittest.TestCase):
    def tearDown(self):
        for name in list(App.listDocuments()):
            App.closeDocument(name)

    def test_ring_with_offset_bore_preserves_both_through_holes(self):
        doc = App.newDocument()
        obj = doc.addObject('Part::Feature', 'Ring')
        ring = Part.makeCylinder(75, 10).cut(Part.makeCylinder(62.5, 10))
        obj.Shape = ring.cut(Part.makeCylinder(2.5, 10, App.Vector(-68.75, 0, 0)))
        obj.Placement = App.Placement(App.Vector(75, 125, 0), App.Rotation(App.Vector(0, 0, 1), 17))
        caps = [face for face in obj.Shape.Faces if face.BoundBox.ZLength < 1e-7]
        self.assertIsNotNone(_straight_panel_cap(obj.Shape, caps))
        _, holes, contours = _extract_part_contours(obj)
        self.assertEqual(len(holes), 2)
        for contour, diameter in zip(contours, (150, 125, 5)):
            x0, y0, x1, y1 = contour['bbox']
            self.assertAlmostEqual(x1 - x0, diameter, delta=0.03)
            self.assertAlmostEqual(y1 - y0, diameter, delta=0.03)
        panel = SimpleNamespace(_part_holes={})
        remember_hole_selection(panel, obj, holes[:1])
        self.assertEqual(current_selected_holes(panel, obj), holes[:1])

    def test_blind_bore_is_not_an_open_hole(self):
        solid = Part.makeBox(100, 80, 10).cut(Part.makeCylinder(8, 6, App.Vector(30, 30, 4)))
        self.assertEqual(_extract_part_contours(SimpleNamespace(Shape=solid))[1], [])

    def test_equal_area_caps_do_not_prove_a_straight_extrusion(self):
        base = Part.Face(Part.makePolygon([App.Vector(x, y, 0)
                                          for x, y in rectangle(0, 0, 30, 20) + [[0, 0]]]))
        solid = base.extrude(App.Vector(5, 0, 10))
        caps = [face for face in solid.Faces if face.BoundBox.ZLength < 1e-7]
        self.assertIsNone(_straight_panel_cap(solid, caps))

    def test_separate_solids_still_fail_containment(self):
        solid = Part.makeCompound([Part.makeBox(10, 10, 5), Part.makeBox(5, 5, 5, App.Vector(25, 0, 0))])
        with self.assertRaises(ValueError):
            _extract_part_contours(SimpleNamespace(Shape=solid))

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

    def test_unplaced_copies_share_one_solid_and_select_source_row(self):
        shape = Part.makeBox(150, 40, 8).cut(Part.makeCylinder(5, 8, App.Vector(20, 20, 0)))
        source = dict(part_id='part_0', source_part_index=0, label='Board',
                      preview_object_name='Solid015', source_type='3d',
                      shape_brep=shape.exportBrepToString(), normalization_offset=[0, 0, 0],
                      points=rectangle(0, 0, 150, 40))
        other = dict(source, part_id='part_1', source_part_index=1, preview_object_name='Solid016',
                     shape_brep=Part.makeBox(8, 40, 8).exportBrepToString(),
                     points=rectangle(0, 0, 8, 40))
        data = dict(sheets=[dict(width=200, height=60, sheet_instance_index=0)],
                    sourceParts=[source, other],
                    unplaced=[dict(source_part_index=1)] + [dict(source_part_index=0)] * 1000,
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
        heading, position, size = annotate.call_args_list[-3].args
        self.assertIn('1001', heading)
        self.assertEqual(size, 3 * annotate.call_args_list[0].args[2])
        self.assertAlmostEqual(position.y, -3 * 50)
        doc = importer.result_doc
        parts = [o for o in doc.Unplaced_parts.Group if hasattr(o, 'NestingPreviewName')]
        self.assertEqual([o.UnplacedCount for o in parts], [1000, 1])
        self.assertEqual(len(importer.result_data['unplaced']), 1001)
        self.assertAlmostEqual(parts[0].Shape.Volume, shape.Volume)
        self.assertEqual(len(result_parts(doc)), 1)
        border = doc.Unplaced_border.Shape.BoundBox
        self.assertAlmostEqual(border.YMax, -3 * (50 + 1.6 * 12))
        for obj, call in zip(parts, annotate.call_args_list[-2:]):
            box = obj.Shape.BoundBox
            text, anchor, height = call.args
            self.assertEqual(text, 'x %d' % obj.UnplacedCount)
            self.assertAlmostEqual(anchor.x, box.Center.x)
            self.assertTrue(border.YMin < anchor.y < box.YMin - height)
            self.assertGreater(anchor.x - len(text) * height / 2, border.XMin)
            self.assertLess(anchor.x + len(text) * height / 2, border.XMax)
            self.assertTrue(border.XMin < box.XMin < box.XMax < border.XMax)
            self.assertTrue(border.YMin < box.YMin < box.YMax < border.YMax < 0)
        for a, b in itertools.combinations(parts, 2):
            self.assertFalse(a.Shape.BoundBox.intersect(b.Shape.BoundBox))
        observer = NestingTaskPanel._SelectionObserver(panel)
        observer.addSelection(doc.Name, parts[0].Name, 'Face1')
        self.assertEqual([r.row() for r in table.selectionModel().selectedRows()], [1])


if __name__ == '__main__':
    unittest.main()
