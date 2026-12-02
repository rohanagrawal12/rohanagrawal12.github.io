"""
Draws a map of the United States as a picture (a PNG with a see-through background) for slide 4 of the pitch deck: every state in
one quiet colour, one state (Texas, where Bulletin started) in the Bulletin orange.

The owner (2026-12-02, round 7) liked the idea of slide 4's map ("i would like 4j if the us model didnt look so ai") but not the
map itself, which was a grid of squares, one for each state. This draws the real outlines instead.

WHERE THE OUTLINES COME FROM. The state shapes are the US Census Bureau's cartographic boundary files (US government data, public
domain) in the form that the open projects us-atlas (https://github.com/topojson/us-atlas) and vega-datasets
(https://github.com/vega/vega-datasets, the file data/us-10m.json) publish: a TopoJSON file with the 50 states, Washington DC,
Puerto Rico and the Virgin Islands, in longitude and latitude. The file is NOT in this repository (it is 640 KB and the deck
tools are not part of the website): get it with

    git clone --depth 1 --filter=blob:none --sparse https://github.com/vega/vega-datasets
    cd vega-datasets && git sparse-checkout set --no-cone /data/us-10m.json

and pass its path with `--usmap` (make_deck.py) or as the first argument (this file, to look at the map on its own).

HOW IT IS DRAWN. The 48 states that touch each other are projected with the Albers equal-area conic projection that
the US Geological Survey and most atlases use (standard parallels 29.5 and 45.5 degrees north, centred on 96 degrees west);
Alaska and Hawaii are moved to the lower left in two small boxes with their own conic projection, the usual way (the numbers
are the ones d3's geoAlbersUsa uses). Everything is drawn three times as big as needed and made smaller, so the edges are smooth.
The lines between states are cut out of the picture (they are see-through), so the picture works on any background colour. Puerto Rico
and the Virgin Islands are left out.

    python3 -I tools/deck/us_map.py us-10m.json out.png            # a test picture (Texas in the Bulletin orange on a gray map)
"""
import json, math, os, sys
from PIL import Image, ImageChops, ImageDraw

TEXAS, ALASKA, HAWAII = 48, 2, 15
LEFT_OUT = (72, 78)                         # Puerto Rico and the Virgin Islands
ASPECT = 0.91 / 0.476                       # width / height of the whole map with its two boxes (from d3's geoAlbersUsa)


# ----------------------------------------------------------------------------------------------------------------
# reading the TopoJSON file
# ----------------------------------------------------------------------------------------------------------------
def load_states(path):
    """{id of the state (its FIPS number): [polygon, ...]}, a polygon is [ring, ...] (the first ring is the outside, the others are
    holes) and a ring is [(longitude, latitude), ...]. Needs the TopoJSON file of the Census states (see the top of this file)."""
    if not os.path.exists(path):
        raise SystemExit(f'the US map file {path} is missing: see the top of tools/deck/us_map.py for where to get it '
                         f'(vega-datasets, data/us-10m.json) and pass its path with --usmap')
    topo = json.load(open(path, encoding='utf-8'))
    sx, sy = topo['transform']['scale']
    tx, ty = topo['transform']['translate']
    arcs = []
    for a in topo['arcs']:                  # each arc is a list of steps, so add them up, then scale and move them
        x = y = 0
        pts = []
        for dx, dy in a:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        pts = []
        for i in idx:
            seg = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(seg if not pts else seg[1:])      # two arcs in a row share their end point
        return pts

    states = {}
    for g in topo['objects']['states']['geometries']:
        if g.get('type') == 'Polygon':
            polys = [g['arcs']]
        elif g.get('type') == 'MultiPolygon':
            polys = g['arcs']
        else:
            continue
        states[int(g['id'])] = [[ring(r) for r in poly] for poly in polys]
    return states


# ----------------------------------------------------------------------------------------------------------------
# the projections (the same maths as d3's conicEqualArea with rotate, center, parallels, scale and translate)
# ----------------------------------------------------------------------------------------------------------------
class Conic:
    """Albers' equal-area conic projection. `rot` turns the globe (the middle of the map is at -rot degrees longitude), `center` is
    the (longitude, latitude) in that turned globe that goes to `translate`, and `k` is the scale in pixels."""
    def __init__(self, parallels, rot, center, k, translate):
        p0, p1 = (math.radians(v) for v in parallels)
        self.n = (math.sin(p0) + math.sin(p1)) / 2
        self.c = math.cos(p0) ** 2 + 2 * self.n * math.sin(p0)
        self.r0 = math.sqrt(self.c) / self.n
        self.rot, self.k, self.t = rot, k, translate
        self.cx, self.cy = self._raw(math.radians(center[0]), math.radians(center[1]))

    def _raw(self, lam, phi):
        r = math.sqrt(max(0.0, self.c - 2 * self.n * math.sin(phi))) / self.n
        return r * math.sin(lam * self.n), self.r0 - r * math.cos(lam * self.n)

    def __call__(self, lon, lat):
        lam = (lon + self.rot + 180.0) % 360.0 - 180.0         # the turned longitude, kept between -180 and 180
        x, y = self._raw(math.radians(lam), math.radians(lat))
        return self.t[0] + self.k * (x - self.cx), self.t[1] - self.k * (y - self.cy)


def projections(k, tx, ty):
    """The three projections of the usual 'Albers USA' map and the box (left, top, right, bottom) each one is cut to. k is the scale
    and (tx, ty) is where the middle of the lower 48 goes. These are the numbers of d3's geoAlbersUsa."""
    return {
        'lower48': (Conic((29.5, 45.5), 96, (-0.6, 38.7), k, (tx, ty)), None),
        'alaska': (Conic((55, 65), 154, (-2, 58.5), k * 0.35, (tx - 0.307 * k, ty + 0.201 * k)),
                   (tx - 0.425 * k, ty + 0.120 * k, tx - 0.214 * k, ty + 0.234 * k)),
        'hawaii': (Conic((8, 18), 157, (-3, 19.9), k, (tx - 0.205 * k, ty + 0.212 * k)),
                   (tx - 0.214 * k, ty + 0.166 * k, tx - 0.115 * k, ty + 0.234 * k)),
    }


# ----------------------------------------------------------------------------------------------------------------
# drawing
# ----------------------------------------------------------------------------------------------------------------
def _hex(c):
    return tuple(int(c.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))


def draw(states, out, width_px, fill, hot, hot_id=TEXAS, line_frac=0.0016, ss=3):
    """Draws the map into the PNG file `out`, about `width_px` pixels wide (it is cut to the shapes, so the height follows from them),
    and returns (width, height) in pixels. `fill` is the colour of the states and `hot` the colour of the state `hot_id`, both as
    'RRGGBB'. `line_frac` is the width of the lines between the states as a share of the width of the picture."""
    W = width_px * ss
    k = W / 0.91                                    # the whole map (with Alaska and Hawaii) is 0.91 k wide and 0.476 k tall
    tx, ty = W / 2, 0.238 * k
    H = int(round(0.476 * k))
    proj = projections(k, tx, ty)
    colour, colour_hot = _hex(fill), _hex(hot)
    body = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lines = Image.new('L', (W, H), 0)
    lw = max(1, int(round(width_px * line_frac * ss)))
    region = {ALASKA: 'alaska', HAWAII: 'hawaii'}
    for sid, polys in sorted(states.items()):
        if sid in LEFT_OUT:
            continue
        f, box = proj[region.get(sid, 'lower48')]
        mask = Image.new('L', (W, H), 0)             # this state as a mask: white inside, black outside
        edge = Image.new('L', (W, H), 0)             # its outline
        md, ed = ImageDraw.Draw(mask), ImageDraw.Draw(edge)
        for poly in polys:
            for j, r in enumerate(poly):
                xy = [f(lon, lat) for lon, lat in r]
                md.polygon(xy, fill=255 if j == 0 else 0)
                ed.line(xy + [xy[0]], fill=255, width=lw, joint='curve')
        if box:                                        # Alaska and Hawaii are cut to their boxes
            cut = Image.new('L', (W, H), 0)
            ImageDraw.Draw(cut).rectangle(tuple(int(round(v)) for v in box), fill=255)
            mask, edge = ImageChops.multiply(mask, cut), ImageChops.multiply(edge, cut)
        body.paste(Image.new('RGBA', (W, H), (colour_hot if sid == hot_id else colour) + (255,)), (0, 0), mask)
        lines = ImageChops.lighter(lines, edge)
    body.putalpha(ImageChops.multiply(body.split()[3], ImageChops.invert(lines)))     # the lines are cut out (see-through)
    final = body.resize((W // ss, H // ss), Image.LANCZOS)
    final = final.crop(final.getbbox())              # no empty edge: the picture is exactly as big as the map
    final.save(out)
    return final.size


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'us-10m.json')
    dst = sys.argv[2] if len(sys.argv) > 2 else 'us-map-test.png'
    st = load_states(src)
    print(len(st), 'states and territories read;', draw(st, dst, 1600, '4A4A50', 'D6452F'), 'pixels')
