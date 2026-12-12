"""Adapter for official Brush 0.3.0 Windows binaries (WebGPU, no CUDA toolkit)."""
import copy
from pathlib import Path
import re
import shutil
from PIL import Image
from .common import read_json, write_json, sha256, safe_relative
from .gaussian import split_views
from .model import resize_model, write_model


def ply_count(path):
    with Path(path).open('rb') as f:
        for _ in range(256):
            line = f.readline().decode('ascii').strip()
            if line.startswith('element vertex '):
                count = int(line.rsplit(' ',1)[1])
                if count <= 0:
                    raise ValueError('Empty Gaussian model')
                return count
            if line == 'end_header':
                break
    raise ValueError('PLY vertex count missing')


def prepare_brush_dataset(scene, destination, cfg):
    """Create flat image names, scaled cameras and training-supported sparse initialization."""
    if cfg.get('evaluation_reference'):
        from .fixed_evaluation import prepare_fixed
        return prepare_fixed(scene,destination,cfg)
    destination = Path(destination)
    working = copy.deepcopy(scene)
    working['images'].sort(key=lambda i:i['name'])
    mapping, sizes = [], {}
    images = destination/'images'
    images.mkdir(parents=True,exist_ok=True)
    for index,item in enumerate(working['images']):
        original = item['name']
        # Flat unique names prevent Brush's filename-stem exports from colliding.
        name = f'view_{index:05d}.png'
        with Image.open(Path(scene['image_root'])/safe_relative(original)) as image:
            image = image.convert('RGB')
            image.thumbnail((cfg['max_resolution'],cfg['max_resolution']),Image.Resampling.LANCZOS)
            image.save(images/name)
            sizes[original] = list(image.size)
        mapping.append({'source':original,'name':name,'size':sizes[original]})
    resize_model(working,sizes)
    for item,record in zip(working['images'],mapping):
        item['name'] = record['name']
    train,test = split_views(working['images'],cfg['holdout_every'])
    train_ids = {i['id'] for i in train}
    points = [p for p in working['points'] if sum(t[0] in train_ids for t in p['track'])>=2]
    if not points:
        raise ValueError('No sparse points seen in >=2 training views')
    # Deterministic initialization bound, independent of backend densification cap.
    limit = min(int(cfg.get('max_initial_points',20000)),int(cfg['max_splats']))
    if limit < 2:
        raise ValueError('Need at least two initialization points')
    if len(points)>limit:
        stride = len(points)/limit
        points = [points[int(k*stride)] for k in range(limit)]
    working['points'] = points
    retained = {p['id'] for p in points}
    for item in working['images']:
        item['observations'] = [[x,y,p if p in retained else -1] for x,y,p in item['observations']]
    write_model(destination/'sparse'/'0',working)
    split = {'train':[i['name'] for i in train],'test':[i['name'] for i in test],
             'mapping':mapping,'initial_points':len(points),
             'protocol':'Held out from Gaussian optimization only; SfM poses, triangulation and initial colors can use all images.'}
    return split


def train(ctx,out):
    cfg = ctx.cfg['train']
    exe = Path(cfg['executable']).resolve()
    if not exe.is_file():
        raise RuntimeError('Brush executable missing; provision approved official binaries first')
    steps = int(cfg['iterations'])
    if steps<1 or cfg['max_resolution']<32 or cfg['checkpoint_every']<1:
        raise ValueError('Invalid Brush proof-of-concept limits')
    help_text = ctx.command([exe,'--help'])
    version = ctx.command([exe,'--version']).strip()
    scene = read_json(ctx.run/'sfm'/'scene.json')
    dataset = out/'dataset'
    split = prepare_brush_dataset(scene,dataset,cfg)
    write_json(out/'split.json',split)
    exported = out/'exports'
    exported.mkdir(exist_ok=True)
    completed = []
    for path in exported.glob('checkpoint_*.ply'):
        match = re.fullmatch(r'checkpoint_(\d+)\.ply',path.name)
        if match and ply_count(path)>0:
            completed.append((int(match[1]),path))
    start = 0
    if completed:
        if not ctx.resume:
            raise ValueError('Brush checkpoints exist; use --resume')
        start,checkpoint = max(completed)
        shutil.copy2(checkpoint,dataset/'init.ply')
    options = {'total-steps':steps,'max-resolution':cfg['max_resolution'],'max-splats':cfg['max_splats'],
               'sh-degree':cfg.get('sh_degree',0),'eval-split-every':cfg['holdout_every'],
               'eval-every':cfg['checkpoint_every'],'export-every':cfg['checkpoint_every'],
               'export-path':str(exported),'export-name':'checkpoint_{iter}.ply',
               'seed':cfg.get('seed',42),'refine-every':cfg.get('refine_every',100),
               'growth-stop-iter':cfg.get('growth_stop_iter',max(1,int(steps*.8))),
               'start-iter':start}
    if cfg.get('evaluation_reference'):
        options.pop('eval-split-every')
    for key in ('growth-grad-threshold','growth-select-fraction','lr-mean','lr-mean-end','ssim-weight'):
        if key.replace('-','_') in cfg:
            options[key]=cfg[key.replace('-','_')]
    argv = [exe,dataset]
    for key,value in options.items():
        if '--'+key not in help_text:
            raise ValueError(f'Brush does not support --{key}')
        argv.extend(['--'+key,str(value)])
    argv.append('--eval-save-to-disk')
    if start<steps:
        ctx.command(argv,env={'RUST_LOG':'info','WGPU_BACKEND':'vulkan'},
                    timeout=cfg.get('timeout_seconds',1800),monitor_gpu=True,
                    gpu_limit_mib=cfg.get('gpu_memory_guard_mib'))
    final = exported/f'checkpoint_{steps:0{len(str(steps))}d}.ply'
    count = ply_count(final)
    shutil.copy2(final,out/'gaussians.ply')
    records = {m['name']:m for m in split['mapping']}
    renders = []
    for name in split['test']:
        png = exported/f'eval_{steps}'/(Path(name).stem+'.png')
        if not png.is_file():
            raise RuntimeError(f'Brush did not export expected held-out render: {png}')
        with Image.open(png) as im:
            if list(im.size)!=records[name]['size']:
                raise ValueError('Brush render resolution differs from evaluation target')
        renders.append({'file':png.relative_to(out).as_posix(),'source':records[name]['source'],
                        'target':(dataset/'images'/name).relative_to(out).as_posix()})
    gpu = ctx.logs/'gpu-samples.json'
    write_json(out/'training.json',{'backend':'brush','version':version,'executable_sha256':sha256(exe),
        'iterations':steps,'gaussians':count,'initial_gaussians':split['initial_points'],
        'resume_start_iteration':start,'resume_semantics':'PLY warm-start; optimizer state is reinitialized by Brush',
        'sh_degree':cfg.get('sh_degree',0),'renders':renders,
        'gpu_usage':read_json(gpu) if gpu.exists() else None,
        'peak_allocated_bytes':None,'limitations':['Short proof-of-concept training','PLY checkpoints do not preserve optimizer state']})
