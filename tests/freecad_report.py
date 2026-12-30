"""Exercise the SVG report with the FreeCAD Python interpreter and Qt offscreen."""
import copy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from freecad_bridges import Part, QtGui, languages, rectangle
from Nesting1stResult import _normalize_result
from Nesting1stResultSVG import export_from_panel, render_result_svg

NS = '{http://www.w3.org/2000/svg}'


def example():
    source = dict(part_id='p0', source_part_index=0, label='Door & <A>', source_type='3d',
                  points=rectangle(0,0,30,18), holes=[rectangle(12,6,6,6)])
    session = dict(job_id='abc', parts=[source], sheets=[dict(label='Oak',grain='Y')])
    sheets = [dict(id=i,source='Oak',points=rectangle(0,0,130,100),holes=[],
                   parts=[dict(id=j,source='p0',points=rectangle(x,5,30,18),
                               holes=[rectangle(x+12,11,6,6)],x=x,y=5,rotation=0)
                          for j,x in enumerate(xs)]) for i,xs in enumerate([[5,45],[8]])]
    result = dict(units='mm',sheets=sheets,placed=3,clearances=dict(spacing=2.54,partToSheet=5.08),
                  unplaced=[dict(id=i,source='p0') for i in [3,4]])
    return _normalize_result(result,session),session


class SvgReportTests(unittest.TestCase):
    def setUp(self):
        languages._active_language='en'
        self.data,self.session=example()

    def tearDown(self):
        languages._active_language='en'

    def test_grouping_by_source_and_metadata(self):
        before=copy.deepcopy(self.data)
        root=ET.fromstring(render_result_svg(self.data,languages.tr,session=self.session))
        self.assertEqual(self.data,before)
        self.assertEqual([g.get('data-part') for g in root.findall('.//'+NS+'g[@class="family"]')],['01','01'])
        self.assertEqual(len(root.findall('.//'+NS+'g[@id="unplaced"]//'+NS+'rect[@class="row"]')),1)
        parts=root.findall('.//'+NS+'path[@class="nesting-part"]')
        self.assertEqual(len(parts),3)
        self.assertTrue(all(p.get('d').count('M ')==2 for p in parts))
        self.assertIn('Door & <A>',parts[1].find(NS+'title').text)
        self.assertIn('X 45 mm',parts[1].find(NS+'title').text)
        meta=json.loads(root.find(NS+'metadata').text)
        self.assertEqual(meta['part_area'],3*(30*18-36))
        self.assertEqual((meta['placed'],meta['unplaced'],meta['used_sheets']),(3,2,2))
        self.assertIn('Texture',list(root.itertext()))
        self.assertNotIn('Autodesk Fusion',''.join(root.itertext()))
        self.assertFalse(root.findall('.//'+NS+'script'))

    def test_panel_export_in_inches_and_cancel(self):
        importer=SimpleNamespace(result_data=self.data,session_data=self.session,
                                 _source_shapes={'p0':Part.makeBox(30,18,12.7)})
        panel=SimpleNamespace(form=None,display_units='inch',_nesting_manager=SimpleNamespace(importer=importer))
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'report'
            with patch.object(QtGui.QFileDialog,'getSaveFileName',side_effect=[(str(path),''),('','')]), \
                 patch.object(QtGui.QMessageBox,'critical',side_effect=AssertionError):
                self.assertTrue(export_from_panel(panel))
                doc=path.with_suffix('.svg').read_bytes()
                self.assertFalse(export_from_panel(panel))
                self.assertEqual(doc,path.with_suffix('.svg').read_bytes())
            text=' '.join(ET.fromstring(doc).itertext())
            for token in ('0.5 in','0.1 in','0.2 in','in²','FreeCAD'):
                self.assertIn(token,text)
            self.assertNotIn(' mm',text)

    def test_legacy_rotation_and_nonsequential_sheet_ids(self):
        self.data.update(sheets=[dict(width=100,height=100,sheet_instance_index=7)],
                         placements=[dict(source_part_index=0,sheet_instance_index=7,x=25,y=5,rotation=90)])
        doc=ET.fromstring(render_result_svg(self.data,languages.tr))
        path=doc.find('.//'+NS+'path[@class="nesting-part"]')
        self.assertIn('M 25.000000,5.000000',path.get('d'))
        self.assertIn('M 19.000000,17.000000',path.get('d'))
        self.data['placements'][0]['sheet_instance_index']=8
        with self.assertRaises(ValueError):
            render_result_svg(self.data,languages.tr)

    def test_localized_reports(self):
        for code,_ in languages.LANGUAGES:
            with self.subTest(language=code):
                languages._active_language=code
                root=ET.fromstring(render_result_svg(self.data,languages.tr))
                self.assertFalse(any(t.startswith('svg.') for t in root.itertext()))


if __name__ == '__main__':
    unittest.main()
