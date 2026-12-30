"""Standalone, coloured SVG reports from the successfully imported nesting result."""
import colorsys
import math
from pathlib import Path


def _ring(points):
    ring = [[float(p['x']), float(p['y'])] if isinstance(p, dict) else
            [float(p[0]), float(p[1])] for p in points]
    if len(ring) < 3 or any(not math.isfinite(v) for p in ring for v in p):
        raise ValueError('Invalid result contour')
    return ring


def _area(points):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))/2)


def _shape_area(outer, holes):
    return max(0, _area(outer)-sum(_area(hole) for hole in holes))


def _transform(points, placement):
    angle = math.radians(float(placement.get('rotation',0)))
    c, s = math.cos(angle), math.sin(angle)
    x, y = float(placement.get('x',0)), float(placement.get('y',0))
    return [[x+c*px-s*py,y+s*px+c*py] for px,py in _ring(points)]


def _colour(index):
    rgb = colorsys.hsv_to_rgb((.08+index*.618033988749895)%1, .48, .92)
    return '#'+''.join('%02x' % round(v*255) for v in rgb)


def _source_thickness(source, shapes):
    """The importer caches the original shape before the placement rotation."""
    if source.get('thickness'):
        return float(source['thickness'])
    if source.get('source_type') in ('dxf', 'svg', '2d'):
        return None
    shape = shapes.get(source.get('part_id', source.get('preview_object_name')))
    if shape is None:
        return None
    depths = [s.BoundBox.ZLength for s in shape.Solids if s.BoundBox.ZLength > .001]
    if depths and max(depths)-min(depths) <= .001:
        return depths[0]
    return None


def _stock_info(sheet, materials):
    """CLI sheets refer to their source by exported name, including repeats."""
    meta = sheet.get('_ip_nesting') or {}
    name = sheet.get('source')
    candidates = [m for m in materials if name and m.get('label') == name]
    if not candidates and len(materials) == 1:
        candidates = materials
    stock = candidates[0] if len(candidates) == 1 else {}
    return dict(name=meta.get('label') or sheet.get('label') or stock.get('label') or name or '',
                grain=meta.get('grain') or sheet.get('grain') or stock.get('grain'))


def render_result_svg(data, translate, *, units=None, session=None, shapes=None):
    """Read the importer's sheet-local geometry after expanding texture groups."""
    from Nesting1stReusableOffcut import reusable_offcut
    from Nesting1stSVGReport import Report

    session = session or {}
    shapes = shapes or {}
    sources = {}
    for part in data.get('sourceParts', []):
        key = str(part['source_part_index'])
        sources[key] = dict(name=part.get('label') or part.get('preview_object_name') or part.get('part_id'),
                            points=_ring(part['points']) if part.get('points') else [],
                            thickness=_source_thickness(part, shapes),
                            holes=part.get('holes') or [])

    def source_for(item):
        meta = item.get('_ip_nesting') or {}
        key = str(item.get('source_part_index', meta.get('source_part_index', item.get('source', item.get('id')))))
        source = sources.setdefault(key, dict(points=[], holes=[]))
        if not source.get('name'):
            source['name'] = meta.get('label') or item.get('label') or item.get('id') or key
        return key, source

    sheets = []
    by_index = {}
    for index, sheet in enumerate(data.get('sheets', [])):
        outer = sheet.get('outer') or sheet.get('points')
        if not outer:
            w,h = float(sheet.get('width',0)),float(sheet.get('height',0))
            outer = [[0,0],[w,0],[w,h],[0,h]]
        points = _ring(outer)
        holes = [_ring(h) for h in sheet.get('holes') or []]
        area = _shape_area(points, holes)
        instance = int(sheet.get('sheet_instance_index', index))
        if area <= 0 or instance in by_index:
            raise ValueError('Invalid sheet area or duplicate sheet instance')
        by_index[instance] = index
        sheets.append(dict(points=points, holes=holes, parts=[], materialArea=area, occupiedArea=0.,
                           stock=_stock_info(sheet, session.get('sheets') or [])))
    if not sheets:
        raise ValueError('Result has no sheets')

    count = 0
    for placement in data.get('placements', []):
        if not placement.get('placed', True):
            continue
        instance = int(placement.get('sheet_instance_index', 0))
        if instance not in by_index:
            raise ValueError('Result placements do not match sheets')
        sheet = sheets[by_index[instance]]
        key, source = source_for(placement)
        if placement.get('absolute_points'):
            points = _ring(placement['absolute_points'])
        else:
            points = _transform(source['points'] or placement.get('points', []), placement)
        if 'absolute_holes' in placement:
            holes = [_ring(h) for h in placement['absolute_holes'] or []]
        else:
            holes = [_transform(h, placement) for h in source['holes']]
        if not source['points']:
            # Older reports may contain only positioned geometry. Undo the
            # rotation for the dimensions shown in the source list.
            source['points'] = _transform(points, dict(rotation=-float(placement.get('rotation', 0))))
        count += 1
        net = _shape_area(points, holes)
        sheet['occupiedArea'] += net
        sheet['parts'].append(dict(source=key, name=source['name'], number=count,
                                   points=points, holes=holes, netArea=net,
                                   x=float(placement.get('x', 0)), y=float(placement.get('y', 0)),
                                   rotation=float(placement.get('rotation', 0))))

    missing = []
    for item in data.get('unplaced') or []:
        key, source = source_for(item)
        if not source['points'] and item.get('points'):
            source['points'] = _ring(item['points'])
        missing.append(dict(source=key))

    offcut = reusable_offcut(data)
    if offcut:
        offcut = dict(offcut, sheetIndex=by_index.get(offcut['sheet_index']), points=offcut['outer'])
    used_area = sum(s['occupiedArea'] for s in sheets)
    stock_area = sum(s['materialArea'] for s in sheets if s['parts'])
    info = dict(sheets=sheets, occupiedArea=used_area, sheetArea=stock_area,
                utilisation=100*used_area/stock_area if stock_area else 0.,
                job_id=data.get('job_id') or session.get('job_id') or '',
                created_at=data.get('created_at') or session.get('created_at') or '',
                unplaced=missing, reusableOffcutInfo=offcut,
                clearances=data.get('clearances') or {})
    return Report(info, sources, translate, units or data.get('units', 'mm')).render()


def export_from_panel(panel):
    """Save the current successful import; never export stale on-disk job data."""
    from PySide import QtGui
    from Nesting1stLanguages import tr
    manager = getattr(panel,'_nesting_manager',None)
    importer = getattr(manager,'importer',None)
    if importer is None or not importer.result_data.get('sheets'):
        QtGui.QMessageBox.information(panel.form,tr('export_nesting_result_to_svg'),tr('no_nesting_result_to_export'))
        return False
    filename,_ = QtGui.QFileDialog.getSaveFileName(panel.form,tr('export_nesting_result_to_svg'),
                                                'Nesting_Result.svg',tr('svg_files_svg_svg_all_files'))
    if not filename:
        return False
    path = Path(filename)
    if path.suffix.lower() != '.svg':
        path = Path(str(path)+'.svg')
    try:
        document = render_result_svg(importer.result_data, tr,
                                     units=getattr(panel, 'display_units', 'mm'),
                                     session=getattr(importer, 'session_data', None),
                                     shapes=getattr(importer, '_source_shapes', None))
        path.write_text(document,encoding='utf-8')
        return True
    except Exception as exc:
        QtGui.QMessageBox.critical(panel.form,tr('export_nesting_result_to_svg'),
                                 tr('nesting_result_svg_export_failed') % str(exc))
        return False
