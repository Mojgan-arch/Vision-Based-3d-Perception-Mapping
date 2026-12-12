"""Create static projections from real reconstructed points and camera axes."""
import html
import numpy as np
from .common import read_json
from .model import rotation


def visualize(ctx, out):
    scene = read_json(ctx.run/'sfm'/'scene.json')
    points = np.array([p['xyz'] for p in scene['points']])
    centers = np.array([i['center'] for i in scene['images']])
    all_xyz = np.concatenate([points,centers])
    lo, hi = all_xyz.min(axis=0),all_xyz.max(axis=0)
    scale = max(float(np.max(hi-lo)),1e-8)
    paths = []
    for ax,ay,label in ((0,1,'XY'),(0,2,'XZ'),(1,2,'YZ')):
        def screen(v):
            return 25+750*(v[ax]-lo[ax])/scale, 775-750*(v[ay]-lo[ay])/scale
        elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="820" viewBox="0 0 800 820">',
                    '<rect width="800" height="820" fill="#101820"/>',f'<text x="25" y="20" fill="white">{label}: sparse points and camera viewing axes</text>']
        stride = max(1,len(points)//20000)
        for p in scene['points'][::stride]:
            x,y = screen(p['xyz'])
            elements.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1" fill="rgb{tuple(p["rgb"])}"/>')
        for i in scene['images']:
            center = np.array(i['center'])
            end = center+rotation(i['qvec']).T[:,2]*scale*.05
            x,y = screen(center)
            ex,ey = screen(end)
            elements.append(f'<line x1="{x}" y1="{y}" x2="{ex}" y2="{ey}" stroke="#ffb84d" stroke-width="2"/>')
            elements.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#ffb84d"><title>{html.escape(i["name"])}</title></circle>')
        elements.append('</svg>')
        path = out/f'cameras_{label}.svg'
        path.write_text('\n'.join(elements),encoding='utf-8')
        paths.append(path.name)
    page = '<!doctype html><meta charset="utf-8"><title>Reconstruction inspection</title><style>body{background:#101820;color:white;font:16px sans-serif}img{max-width:95vw;width:600px}a{color:#ffb84d}</style><h1>Camera and sparse geometry inspection</h1>'
    page += '<p>Camera axes point along camera +Z. This is sparse geometry, not a dense surface.</p>'
    page += ''.join(f'<img src="{p}" alt="Camera projection {p}">' for p in paths)
    page += '<p><a href="../sfm/sparse.ply">Sparse PLY for CloudCompare</a></p>'
    training = ctx.run/'train'/'training.json'
    if training.exists():
        page += '<h2>Held-out Gaussian renders</h2>'
        page += ''.join(f'<img src="../train/{i["file"]}" alt="{html.escape(i["source"])}">' for i in read_json(training)['renders'])
        page += '<p><a href="../train/gaussians.ply">Gaussian model (requires a Gaussian-aware viewer)</a></p>'
    else:
        page += '<p>Gaussian rendering has not run. No splatting result is available yet.</p>'
    (out/'index.html').write_text(page,encoding='utf-8')
