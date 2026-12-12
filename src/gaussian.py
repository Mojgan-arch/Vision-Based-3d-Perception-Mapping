"""Bounded SH0 anisotropic Gaussian optimization using real gsplat CUDA rasterization.

Minimal proof of concept: fixed sparse initialization, no densification. Not a
replacement for a validated production trainer. GPU execution requires approval
and installation of a mutually compatible torch/gsplat CUDA build.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image
from .common import read_json, write_json
from .model import intrinsic


def split_views(images, every):
    """Deterministically hold out every nth sorted view, retaining at least two training views."""
    if every < 2 or len(images) < 3:
        raise ValueError('Need >=3 views and holdout_every >=2')
    ordered = sorted(images, key=lambda i:i['name'])
    test = ordered[::every]
    train = [i for i in ordered if i not in test]
    if len(train)<2:
        raise ValueError('Need >=2 training views')
    return train, test


def dependencies():
    try:
        import torch
        from gsplat import rasterization
    except ImportError as e:
        raise RuntimeError('3DGS blocked: torch and gsplat are not installed in this interpreter. Approval required before installation.') from e
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable in PyTorch')
    capability = torch.cuda.get_device_capability()
    if capability >= (12,0) and (torch.version.cuda is None or tuple(map(int,torch.version.cuda.split('.')[:2])) < (12,8)):
        raise RuntimeError('Blackwell requires a compatible CUDA build (12.8 or newer)')
    return torch, rasterization


def render(torch, rasterization, params, camera, image):
    device = 'cuda'
    k = torch.tensor(intrinsic(camera), dtype=torch.float32, device=device)[None]
    view = torch.tensor(image['world_to_camera'], dtype=torch.float32, device=device)[None]
    rgb, alpha, info = rasterization(means=params['means'], quats=params['quats'],
        scales=params['log_scales'].exp(), opacities=params['opacity_logits'].sigmoid(),
        colors=params['color_logits'].sigmoid(), viewmats=view, Ks=k,
        width=camera['width'], height=camera['height'], packed=True, backgrounds=torch.zeros((1,3),device=device))
    return rgb[0]


def load_target(torch, root, image):
    with Image.open(Path(root)/image['name']) as im:
        array = np.asarray(im.convert('RGB'), dtype=np.float32).copy() / 255
    return torch.tensor(array, device='cuda')


def export_gaussians(path, params):
    # Standard degree-zero Gaussian PLY layout (opacity logits, log scales, wxyz rotations).
    a = {k:v.detach().cpu().numpy() for k,v in params.items()}
    rgb = 1/(1+np.exp(-np.clip(a['color_logits'],-80,80)))
    dc = (rgb-0.5)/0.28209479177387814
    q = a['quats'] / np.linalg.norm(a['quats'],axis=1,keepdims=True)
    data = np.column_stack([a['means'], np.zeros_like(a['means']), dc,
                            a['opacity_logits'],a['log_scales'],q])
    names = ['x','y','z','nx','ny','nz','f_dc_0','f_dc_1','f_dc_2','opacity',
             'scale_0','scale_1','scale_2','rot_0','rot_1','rot_2','rot_3']
    with Path(path).open('w',encoding='ascii') as f:
        f.write(f'ply\nformat ascii 1.0\nelement vertex {len(data)}\n')
        f.write(''.join(f'property float {n}\n' for n in names)+'end_header\n')
        np.savetxt(f,data,fmt='%.8g')


def train(ctx, out):
    torch, rasterization = dependencies()
    cfg = ctx.cfg['train']
    if int(cfg['iterations']) < 1 or int(cfg['checkpoint_every']) < 1:
        raise ValueError('iterations and checkpoint_every must be positive')
    scene = read_json(ctx.run/'sfm'/'scene.json')
    cameras = {c['id']:c for c in scene['cameras']}
    train_views, test_views = split_views(scene['images'],cfg['holdout_every'])
    torch.manual_seed(cfg['seed'])
    torch.cuda.manual_seed_all(cfg['seed'])
    fraction = float(cfg['vram_fraction'])
    if not 0 < fraction <= .9:
        raise ValueError('vram_fraction must be >0 and <=0.9')
    torch.cuda.set_per_process_memory_fraction(fraction)
    torch.cuda.reset_peak_memory_stats()
    # Avoid held-out-only geometry in Gaussian initialization. Poses may still use all views.
    train_ids = {i['id'] for i in train_views}
    pts = [p for p in scene['points'] if sum(t[0] in train_ids for t in p['track']) >= 2]
    if not pts:
        raise ValueError('No sparse points observed in >=2 training images')
    rng = np.random.default_rng(cfg['seed'])
    limit = int(cfg['max_gaussians'])
    if limit < 1:
        raise ValueError('max_gaussians must be positive')
    if len(pts)>limit:
        pts = [pts[i] for i in sorted(rng.choice(len(pts),limit,replace=False))]
    xyz = np.array([p['xyz'] for p in pts],dtype=np.float32)
    # Bounded batches avoid N x N temporary allocations.
    distances = []
    for start in range(0,len(xyz),128):
        d = np.sum((xyz[start:start+128,None,:]-xyz[None,:,:])**2,axis=-1)
        for j in range(len(d)):
            d[j,start+j] = np.inf
        distances.extend(np.sqrt(d.min(axis=1)).tolist())
    scale = np.maximum(np.asarray(distances),1e-6)
    if not np.isfinite(scale).all():
        raise ValueError('Need at least two Gaussian initialization points')
    rgb = np.clip(np.array([p['rgb'] for p in pts],dtype=np.float32)/255, .001,.999)
    initial = {'means':xyz, 'quats':np.tile([1.,0.,0.,0.],(len(pts),1)),
               'log_scales':np.log(np.repeat(scale[:,None],3,axis=1)),
               'opacity_logits':np.full(len(pts),-2.1972246), 'color_logits':np.log(rgb/(1-rgb))}
    params = torch.nn.ParameterDict({k:torch.nn.Parameter(torch.tensor(v,dtype=torch.float32,device='cuda')) for k,v in initial.items()})
    scene_scale = max(float(np.linalg.norm(np.ptp(xyz,axis=0))),1e-6)
    rates = {'means':cfg['position_lr']*scene_scale,'quats':.001,'log_scales':.005,'opacity_logits':.05,'color_logits':.0025}
    optimizer = torch.optim.Adam([{'params':[p],'lr':rates[k],'name':k} for k,p in params.items()],eps=1e-15)
    checkpoint = out/'checkpoint.pt'
    first = 0
    if checkpoint.exists():
        if not ctx.resume:
            raise ValueError('Use --resume for existing training checkpoint')
        state = torch.load(checkpoint,map_location='cuda',weights_only=True)
        params.load_state_dict(state['params'])
        optimizer.load_state_dict(state['optimizer'])
        first = state['step']
    write_json(out/'split.json', {'train':[i['name'] for i in train_views], 'test':[i['name'] for i in test_views],
        'protocol':'Held out from Gaussian optimization only; SfM poses and sparse geometry may have used all images.'})
    for step in range(first,int(cfg['iterations'])):
        image = train_views[step % len(train_views)]
        target = load_target(torch,scene['image_root'],image)
        predicted = render(torch,rasterization,params,cameras[image['camera_id']],image)
        loss = torch.abs(predicted-target).mean()
        if not torch.isfinite(loss):
            raise RuntimeError('Nonfinite training loss')
        loss.backward()
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        if (step+1)%cfg['checkpoint_every']==0 or step+1==cfg['iterations']:
            temp = out/'checkpoint.tmp'
            torch.save({'params':params.state_dict(),'optimizer':optimizer.state_dict(),'step':step+1},temp)
            temp.replace(checkpoint)
            with (out/'loss.jsonl').open('a',encoding='utf-8') as f:
                import json
                f.write(json.dumps({'step':step+1,'l1':float(loss.detach()),'peak_allocated_bytes':torch.cuda.max_memory_allocated()})+'\n')
        del target,predicted,loss
    export_gaussians(out/'gaussians.ply',params)
    rendered = out/'renders'
    rendered.mkdir(exist_ok=True)
    with torch.no_grad():
        for index,image in enumerate(test_views):
            result = render(torch,rasterization,params,cameras[image['camera_id']],image)
            Image.fromarray((result.clamp(0,1).cpu().numpy()*255).round().astype(np.uint8)).save(rendered/f'{index:04d}.png')
    write_json(out/'training.json',{'iterations':cfg['iterations'],'gaussians':len(pts),
        'torch':torch.__version__,'cuda_runtime':torch.version.cuda,'compute_capability':list(torch.cuda.get_device_capability()),
        'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),
        'limitations':['Fixed Gaussian count; no densification','SH degree 0; no view-dependent appearance','L1 loss only'],
        'renders':[{'file':f'renders/{j:04d}.png','source':i['name']} for j,i in enumerate(test_views)]})
