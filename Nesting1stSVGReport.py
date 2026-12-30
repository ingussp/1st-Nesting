"""Self-contained, script-free SVG cutting report. Model coordinates stay in mm."""
from collections import Counter, defaultdict
from html import escape
import json
import math
import re
import unicodedata

from Nesting1stOffcuts import _point_inside_polygon as inside

INK = '#172d40'
MUTED = '#506579'
LINE = '#d7e1e7'
ACCENT = '#cf391b'
GREEN = '#00744c'
WIDTH = 1200
# A stable swatch per source, even when the same part occurs on several sheets.
PALETTE = ('#a4cfee', '#ffc791', '#8dd8d0', '#c4b8ec', '#f3a9aa', '#f4d774',
           '#96b4e8', '#e7b6dc', '#b6d59a', '#b2c7d4', '#78ccdf', '#e6bf9e')

DEFS = """<defs>
<pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse">
<circle cx="2" cy="2" r="0.9" fill="#d5dfe6"/></pattern>
<pattern id="remainder" width="9" height="9" patternUnits="userSpaceOnUse">
<rect width="9" height="9" fill="#d5f3df"/>
<path d="M-1 1L1 -1M0 9L9 0M8 10L10 8" stroke="#90d5af" stroke-width="1.2"/></pattern>
<pattern id="material-hatch" xlink:href="#remainder" patternTransform="scale(HATCH_SCALE -HATCH_SCALE)"/>
<style>
text{font-family:"Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}
.number{pointer-events:none}
@media screen {
.family:hover .nesting-part,.family:focus .nesting-part{stroke:#b42d12;fill:#ff9966}
.family:hover .row,.family:focus .row{fill:#fff0e8}
.nesting-part:hover{fill:#ff7546!important}
}
@media print{svg{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
</style></defs>"""


def clean(value):
    return ''.join(c for c in str(value) if c in '\n\t' or
                   32 <= ord(c) <= 0xd7ff or 0xe000 <= ord(c) <= 0xfffd or ord(c) >= 0x10000)


def label(x, y, value, size=15, color=INK, weight=400, anchor='start', limit=None):
    value = clean(value)
    title = ''
    # Keep translated headings and long component names within their column.
    if limit:
        length = 0
        for i, c in enumerate(value):
            if unicodedata.combining(c):
                continue
            length += size * (1.05 if unicodedata.east_asian_width(c) in 'WF' or c in 'WM@' else
                              .33 if c in ' .iljtI:,' else .74 if c.isupper() else .61)
            if length > limit - size:
                title = '<title>' + escape(value) + '</title>'
                value = value[:i].rstrip() + '…'
                break
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{title}{escape(value)}</text>')


def box(x, y, w, h, color, radius=0, attrs=''):
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'rx="{radius}" fill="{color}" {attrs}/>')


def line(x, y, x2, y2, color=LINE):
    return f'<path d="M{x:g} {y:g}L{x2:g} {y2:g}" stroke="{color}" fill="none"/>'


def bounds(item):
    xs, ys = zip(*item['points'])
    return min(xs), min(ys), max(xs), max(ys)


def path_data(item):
    # Closed, even-odd paths preserve true holes irrespective of drawing order.
    return ''.join('M ' + ' '.join(f'{x:.6f},{y:.6f}' for x, y in ring) + 'Z'
                   for ring in [item['points'], *item.get('holes', [])])


def number_position(part, scale, digits):
    """Fit a conservative label box in solid material, clear of inner contours."""
    left, bottom, right, top = bounds(part)
    w, h = right-left, top-bottom
    size = min(19, w*scale/(.72*digits+.45), h*scale/1.45)
    if size < 10:
        return None
    rings = [part['points'], *part['holes']]
    for u, v in ((.5,.5),(.25,.5),(.75,.5),(.5,.75),(.5,.25),(.25,.75),(.75,.25)):
        x, y = left+w*u, bottom+h*v
        if not inside((x,y), rings[0]) or any(inside((x,y), ring) for ring in rings[1:]):
            continue
        a, b = (.34*digits+.1)*size/scale, .58*size/scale
        # A boundary intersecting the text box must overlap it on both axes.
        if not any(min(p[0],q[0]) <= x+a and max(p[0],q[0]) >= x-a
                   and min(p[1],q[1]) <= y+b and max(p[1],q[1]) >= y-b
                   for ring in rings for p,q in zip(ring, ring[1:]+ring[:1])):
            return x, y, size
    return None


def decimal(value, places=2):
    return f'{value:,.{places}f}'.replace(',', '\u202f').rstrip('0').rstrip('.')


class Report:
    def __init__(self, data, sources, translate, units):
        self.data = data
        self.translate = translate
        self.sources = sources
        self.numbers = {key:i for i,key in enumerate(sources,1)}
        self.unit = 'in' if units in ('inch', 'in') else 'mm'
        self.factor = 25.4 if self.unit == 'in' else 1
        self.offcut = data['reusableOffcutInfo']
        self.missing = Counter(str(p['source']) for p in data.get('unplaced', []))
        self.placed = sum(len(s.get('parts', [])) for s in data['sheets'])
        self.pending = sum(self.missing.values())
        self.out = []
        # All sheets share one drawing scale, including small offcuts.
        sizes = [bounds(s) for s in data['sheets']]
        self.scale = min(688/max((r-l for l,b,r,t in sizes),default=1),
                         880/max((t-b for l,b,r,t in sizes),default=1))

    def tr(self, key):
        aliases = {'results':'result_info', 'parts':'bridge.parts', 'unplaced':'unplaced_parts'}
        if key in ('placed','utilisation','occupied_area','sheet_area','reusable_offcut','sheet_margin','part_spacing'):
            key = 'svg.' + key
        return str(self.translate(aliases.get(key, key))).rstrip(':')

    def length(self, value):
        return decimal(value/self.factor, 4 if self.factor != 1 else 3)

    def area(self, value):
        return decimal(value/self.factor**2) + ' ' + self.unit + '²'

    def dimensions(self, item):
        if not item.get('points'):
            return ''
        l,b,r,t = bounds(item)
        values = [r-l,t-b]
        if item.get('thickness'):
            values.append(item['thickness'])
        return ' × '.join(self.length(v) for v in values) + ' ' + self.unit

    def header(self):
        add = self.out.append
        add('<g id="overview">')
        add(box(40,29,44,44,ACCENT,9))
        add('<path fill="white" d="M53 42L63 37H69V65H61V46L53 49Z"/>')
        add(label(98,60,'1st Nesting',28,INK,700))
        add(line(272,34,272,68))
        add(label(294,58,self.tr('results'),21,MUTED,500,limit=434))
        add(label(1160,47,self.data['job_id'],14,MUTED,500,'end',412))
        add(label(1160,69,self.data['created_at'],13,MUTED,400,'end',412))
        add(line(40,96,1160,96,INK))
        total = self.placed + self.pending
        metrics = [
            (40,'placed',f'{self.placed} / {total}'),
            (320,'utilisation',f"{self.data['utilisation']:.2f}%"),
            (594,'occupied_area',self.area(self.data['occupiedArea'])),
            (881,'sheet_area',self.area(self.data['sheetArea']))]
        for x,key,value in metrics:
            if x != 40:
                add(line(x-28,118,x-28,179))
            add(label(x,133,self.tr(key),15,MUTED,500,limit=240))
            add(label(x,171,value,27 if len(value)<14 else 22,INK,700,limit=248))
        used = max(0,min(self.data['utilisation'],100))
        add(box(40,197,1120,6,'#e3eaf0',3))
        add(box(40,197,11.2*used,6,ACCENT,3))
        status = self.tr('nesting_completed_partially' if self.pending else 'nesting_completed')
        used_count = sum(bool(s['parts']) for s in self.data['sheets'])
        add(label(40,232,status,15,ACCENT if self.pending else GREEN,600,limit=510))
        add(label(582,232,self.tr('result_info_sheets') % used_count,15,MUTED,500,limit=260))
        add(label(1160,232,self.tr('result_info_waste') % (100-used),15,MUTED,500,'end',300))
        add('</g>')

    def detail(self, part, x, y, color):
        # Sparse lists have space to magnify the actual shape and inner cuts.
        l,b,r,t = bounds(part)
        factor = min(112/(r-l),80/(t-b))
        cx,cy = x+76-(l+r)*factor/2,y+50+(t+b)*factor/2
        return ''.join([
            box(x+8,y,308,100,'#f5f8fa',6),
            f'<path transform="translate({cx} {cy}) scale({factor} {-factor})" '
            f'd="{path_data(part)}" fill="{color}" fill-rule="evenodd" '
            f'stroke="#304f65" stroke-width="{1.1/factor}"/>',
            label(x+143,y+40,self.tr('occupied_area')+' × 1',12,MUTED,500,limit=173),
            label(x+143,y+65,self.area(part['netArea']),16,INK,600,limit=162)])

    def row(self, key, qty, x, y, width, missing=False):
        source = self.sources[key]
        n = self.numbers[key]
        color = PALETTE[(n-1)%len(PALETTE)]
        return ''.join([
            box(x,y,width,58,'#fff6ef' if missing else 'white',5,'class="row"'),
            box(x+8,y+12,44,34,color,6),
            label(x+30,y+34,f'{n:02}',14 if n<1000 else 11,INK,700,'middle'),
            label(x+64,y+23,source['name'],16,INK,600,limit=width-130),
            label(x+64,y+44,self.dimensions(source),14,MUTED,400,limit=width-84),
            label(x+width-10,y+24,qty,16,ACCENT if missing else INK,700,'end'),
            line(x,y+58,x+width,y+58)])

    def family(self, key, parts, x, y, width, tx, ty, detail):
        n = self.numbers[key]
        color = PALETTE[(n-1)%len(PALETTE)]
        code = f'{n:02}'
        add = self.out.append
        add(f'<g class="family" tabindex="0" data-part="{code}">')
        add(self.row(key,len(parts),x,y,width))
        if detail:
            add(self.detail(parts[0],x,y+65,color))
        add(f'<g transform="translate({tx} {ty}) scale({self.scale} {-self.scale})" '
            f'stroke="#304f65" stroke-width="{1/self.scale}" fill="{color}" fill-rule="evenodd">')
        numbers = []
        for i,part in enumerate(parts,1):
            title = (f"{code} · {part['name']}  ({i}/{len(parts)})\n"
                     f"X {self.length(part.get('x',0))} {self.unit}   Y {self.length(part.get('y',0))} {self.unit}"
                     f"   ∠ {decimal(part['rotation'],3)}°\n{self.area(part['netArea'])}")
            add(f'<path class="nesting-part" data-part-number="{part["number"]}" d="{path_data(part)}"><title>{escape(clean(title))}</title></path>')
            position = number_position(part,self.scale,len(code))
            if position:
                px,py,size = position
                numbers.append(label(tx+px*self.scale,ty-py*self.scale+size*.35,code,size,INK,700,'middle'))
        add('</g><g class="number">'+''.join(numbers)+'</g></g>')

    def diagram(self, sheet, index, y, height):
        add = self.out.append
        l,b,r,t = bounds(sheet)
        s = self.scale
        w,h = (r-l)*s,(t-b)*s
        x, top = 444-w/2, y+(height-h)/2+18
        tx, ty = x-l*s, top+t*s
        add(box(40,y,768,height,'#f5f8fa',10))
        add(box(40,y,768,height,'url(#grid)',10))
        # Dimension witnesses and diagonal ticks sit outside the material.
        for vertical,length,value in [(False,w,r-l),(True,h,t-b)]:
            transform = f'translate({x-24} {top+h}) rotate(-90)' if vertical else f'translate({x} {top-24})'
            add(f'<g transform="{transform}">')
            add(line(0,0,length,0,'#7c909f'))
            for px in (0,length):
                add(line(px,-5,px,18,'#7c909f'))
                add(line(px-4,4,px+4,-4,INK))
            measure = self.length(value)+' '+self.unit
            pad = len(measure)*8.6+16
            add(box((length-pad)/2,-11,pad,22,'#f5f8fa'))
            add(label(length/2,5,measure,14,INK,600,'middle'))
            add('</g>')
        add(f'<g transform="translate({tx} {ty}) scale({s} {-s})" fill-rule="evenodd">')
        add(f'<path class="sheet-outline" d="{path_data(sheet)}" fill="#e1e7eb" stroke="#1b3444" stroke-width="{1.6/s}"/>')
        if self.offcut and self.offcut['sheetIndex'] == index:
            add(f'<path class="reusable-offcut" d="{path_data(self.offcut)}" fill="url(#material-hatch)" '
                f'stroke="#008c55" stroke-width="{1.25/s}"><title>{escape(self.tr("reusable_offcut"))} · '
                f'{self.offcut["area"]/self.factor**2:.2f} {self.unit}²</title></path>')
        add('</g>')
        return tx,ty

    def sheet(self, sheet, index, y):
        add = self.out.append
        groups = defaultdict(list)
        for part in sheet.get('parts',[]):
            groups[str(part['source'])].append(part)
        keys = sorted(groups,key=self.numbers.get)
        stock = sheet['stock']
        name = str(stock.get('name') or '')
        # The default material label may contain obsolete units or a vertical
        # grain orientation. Use the actual diagram dimensions instead.
        if re.fullmatch(r'Sheet [0-9.,]+ [x×] [0-9.,]+ (?:mm|in|inch)', name):
            name = self.dimensions(sheet)
        title = f"{self.tr('sheet')} {index+1:02} / {len(self.data['sheets']):02}"
        if name and name not in ('Sheet',self.tr('sheet')) and not name.startswith('sheet_'):
            title += '   ·   '+name
        add(f'<g id="sheet-{index+1}" class="sheet" data-sheet-index="{index}">')
        add(label(40,y+30,title,23,INK,700,limit=514 if stock.get('grain') in ('X','Y') else 745))
        if stock.get('grain') in ('X','Y'):
            add(label(718,y+29,self.tr('texture'),15,MUTED,500,'end',150))
            add(f'<path d="M732 {y+21}h53v-5l16 8-16 8v-5h-53Z" fill="#e53922" stroke="#20252c"/>')
        l,b,r,t = bounds(sheet)
        height = max(462,math.ceil((t-b)*self.scale)+68,min(len(keys),10)*58+148)
        tx,ty = self.diagram(sheet,index,y+54,height)
        pct = sheet['occupiedArea']/sheet['materialArea']*100 if sheet['materialArea'] else 0
        add(label(836,y+29,self.tr('parts')+'  ·  '+str(len(sheet.get('parts',[]))),19,INK,700,limit=228))
        add(label(1150,y+29,self.tr('qty'),14,MUTED,600,'end',78))
        add(line(836,y+45,1160,y+45,INK))
        # Reserve a compact summary below the list, with overflow in three columns.
        detail = bool(keys) and height >= 176*len(keys)+152
        step = 176 if detail else 58
        capacity = (height-138)//step
        shown = min(len(keys),capacity)
        cursor = y+54+height
        extra = keys[shown:]
        multi = len(self.data['sheets']) > 1
        overflow_y = cursor + (34 if multi else 0)
        for i,key in enumerate(keys):
            if i < shown:
                x,row_y,width = 836,y+46+i*step,324
            else:
                j = i-shown
                x,row_y,width = 40+j%3*380,overflow_y+18+j//3*58,360
            self.family(key,groups[key],x,row_y,width,tx,ty,detail)
        base = y+66+shown*step
        add(label(836,base+15,self.tr('utilisation'),15,MUTED,500,limit=221))
        add(label(1160,base+15,f'{pct:.2f}%',16,INK,700,'end'))
        if self.offcut and self.offcut['sheetIndex'] == index:
            heading = self.tr('reusable_offcut')
            split = heading.rfind(' ',0,31) if len(heading)>31 else -1
            lines = [heading[:split],heading[split+1:]] if split>0 else [heading]
            shift = 18*(len(lines)-1)
            add(box(836,base+32,324,66+shift,'#ecf8f0',7))
            add(box(849,base+44,16,16,'url(#remainder)',3,'stroke="#008c55"'))
            for i,words in enumerate(lines):
                add(label(875,base+57+i*18,words,14,GREEN,600,limit=278))
            add(label(849,base+86+shift,self.area(self.offcut['area'])+f"   ·   {self.offcut['percentage']:.2f}%",18,GREEN,700,limit=304))
        if multi:
            add(label(40,cursor+24,self.tr('result_info_sheet_area') %
                      (sheet['materialArea']/self.factor**2,self.unit+'²'),14,MUTED,500,limit=400))
            add(label(808,cursor+24,self.tr('result_info_waste') % (100-pct),14,MUTED,500,'end',350))
        cursor = overflow_y + (18+58*math.ceil(len(extra)/3) if extra else 0)
        add('</g>')
        return cursor

    def render(self):
        add = self.out.append
        self.header()
        y = 254
        for index,sheet in enumerate(self.data['sheets']):
            y = self.sheet(sheet,index,y)+30
        if not self.offcut or not self.offcut['area']:
            message = (self.tr('result_info_single_piece_offcut') % (0.,self.unit+'²',0.)
                       if self.offcut else self.tr('result_info_single_piece_offcut_unavailable'))
            add(label(40,y+12,message,15,MUTED,500,limit=1090))
            y += 38
        if self.pending:
            add('<g id="unplaced">')
            add(label(40,y+22,f"{self.tr('unplaced')}  ·  {self.pending}",19,ACCENT,700,limit=1100))
            y += 38
            for i,key in enumerate(sorted(self.missing,key=lambda k:self.numbers.get(k,0))):
                if key in self.sources:
                    add(self.row(key,self.missing[key],40+i%3*380,y+i//3*58,360,True))
            y += 58*math.ceil(len(self.missing)/3)+30
            add('</g>')
        add(line(40,y,1160,y,INK))
        for x,key,setting in [(40,'sheet_margin','partToSheet'),(455,'part_spacing','spacing')]:
            raw = self.data['clearances'].get(setting)
            if raw is not None:
                add(label(x,y+33,f'{self.tr(key)}   {self.length(float(raw))} {self.unit}',15,MUTED,500,limit=400))
        add(label(1160,y+33,'1st Nesting   /   FreeCAD',14,MUTED,600,'end'))
        height = y+60
        # The physical canvas preserves 1:1 mm for vector editors. In browsers
        # fit the viewport, and fit a single report to the printable page.
        landscape = WIDTH > height
        fit = min(275/WIDTH,188/height) if landscape else min(188/WIDTH,275/height)
        print_css = ('<style>@page{size:A4 '+('landscape' if landscape else 'portrait')+
                     ';margin:10mm}@media print{svg{display:block;margin:auto;width:'+str(WIDTH*fit)+'mm;height:'+str(height*fit)+'mm}}</style>')
        title = '1st Nesting · '+self.tr('results')
        metadata = dict(job_id=self.data['job_id'], created_at=self.data['created_at'],
                        units='mm', display_units=self.unit, placed=self.placed, unplaced=self.pending,
                        used_sheets=sum(bool(s['parts']) for s in self.data['sheets']),
                        sheet_area=self.data['sheetArea'],part_area=self.data['occupiedArea'])

        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{WIDTH/self.scale}mm" '
                f'height="{height/self.scale}mm" viewBox="0 0 {WIDTH} {height}" '
                f'style="max-width:100%;height:auto" aria-labelledby="report-title">'
                f'<title id="report-title">{escape(title)}</title>'
                f'<metadata>{escape(clean(json.dumps(metadata,ensure_ascii=False)))}</metadata>'+DEFS.replace('HATCH_SCALE',str(1/self.scale))+print_css+
                box(0,0,WIDTH,height,'white')+'\n'.join(self.out)+'</svg>')
