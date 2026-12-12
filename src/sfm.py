"""Invoke COLMAP or import/reuse explicitly identified camera models."""
import shutil
from pathlib import Path
from PIL import Image
from .common import read_json, write_json, inventory
from .model import read_model, resize_model, export_scene


def known_shared_intrinsics(manifest):
    """Load only cameras.txt, never input poses/points, for a shared-camera capture."""
    if not manifest.get('model_path'):
        raise ValueError('Known intrinsics need prepare.model pointing to a COLMAP calibration directory')
    path = Path(manifest['model_path'])/'cameras.txt'
    rows = [line.split() for line in path.read_text(encoding='utf-8').splitlines()
            if line.strip() and not line.startswith('#')]
    if len(rows)!=1:
        raise ValueError('Automatic shared-intrinsics import requires exactly one camera; use an external full model for mixed cameras')
    row = rows[0]
    model,width,height = row[1],int(row[2]),int(row[3])
    params = list(map(float,row[4:]))
    sizes = {tuple(i['size']) for i in manifest['images']}
    if len(sizes)!=1 or any(i['original_size'] != [width,height] for i in manifest['images']):
        raise ValueError('Shared calibration/image dimensions do not match')
    target_w,target_h = sizes.pop()
    sx,sy = target_w/width,target_h/height
    if model in ('PINHOLE','OPENCV','OPENCV_FISHEYE','FULL_OPENCV','FOV','THIN_PRISM_FISHEYE','RAD_TAN_THIN_PRISM_FISHEYE'):
        params[:4] = [params[0]*sx,params[1]*sy,params[2]*sx,params[3]*sy]
    elif model in ('SIMPLE_PINHOLE','SIMPLE_RADIAL','RADIAL'):
        f,cx,cy,*distortion = params
        params = [f*sx,f*sy,cx*sx,cy*sy]
        if model=='SIMPLE_PINHOLE':
            model='PINHOLE'
        else:
            params += distortion + [0.]*(4-len(distortion))
            model='OPENCV'
    else:
        raise ValueError(f'Automatic calibration resize is unsupported for {model}')
    return {'ImageReader.single_camera':1,'ImageReader.camera_model':model,
            'ImageReader.camera_params':','.join(format(x,'.17g') for x in params)},str(path)


def sfm(ctx, out):
    cfg = ctx.cfg['sfm']
    prep = ctx.run / 'prepare'
    manifest = read_json(prep / 'dataset.json')
    images = prep / 'images'
    backend = cfg['backend']
    if cfg.get('reuse_run'):
        source=Path(cfg['reuse_run']).resolve()
        state=read_json(source/'state.json')
        status=state['stages']['sfm']
        if status['status']!='complete' or inventory(source/'sfm')!=status['artifacts']:
            raise ValueError('Reused SfM stage is incomplete or modified')
        model=read_json(source/'sfm/scene.json')
        provenance={'method':'reused_colmap_reconstruction','new_sfm_performed':False,
                    'input_poses_used':False,'source_run':str(source),'source_provenance':model['provenance'],
                    'source_sfm_seconds':status['seconds']}
        return export_scene(out,model,Path(model['image_root']),provenance)
    if backend == 'existing':
        if not manifest['model_path']:
            raise ValueError('existing backend needs prepare.model')
        model = read_model(manifest['model_path'])
        sizes = {i['name']: i['size'] for i in manifest['images']}
        source_sizes = {i['name']: i['original_size'] for i in manifest['images']}
        cams = {c['id']: c for c in model['cameras']}
        for i in model['images']:
            c = cams[i['camera_id']]
            if i['name'] not in source_sizes:
                raise ValueError(f'Model image {i["name"]} is not relative to the configured images root; adjust prepare.images.path')
            if source_sizes.get(i['name']) != [c['width'], c['height']]:
                raise ValueError('Camera dimensions do not match source image; check image/model pairing')
        provenance = {'method': 'imported_existing_model', 'source': manifest['model_path'],
                      'new_sfm_performed': False, 'original_point_mean_error_px':
                      sum(p['error'] for p in model['points']) / len(model['points'])}
        model = resize_model(model, sizes)
    elif backend == 'colmap':
        executable = cfg.get('executable') or shutil.which('colmap')
        if not executable or not Path(executable).is_file():
            raise RuntimeError('COLMAP unavailable. Download/install needs user approval; set sfm.executable.')
        db, sparse = out / 'database.db', out / 'models'
        sparse.mkdir()
        ctx.command([executable, '-h'])
        def command(name, args, options=None):
            help_text = ctx.command([executable, name, '-h'])
            argv = [executable, name] + args
            for key, value in (options or {}).items():
                if key not in help_text:
                    raise ValueError(f'COLMAP version does not expose {key}; update config')
                argv += ['--' + key, str(value)]
            ctx.command(argv)
        features = dict(cfg.get('feature_options',{}))
        calibration_source = None
        if cfg.get('load_shared_intrinsics',False):
            calibration,calibration_source = known_shared_intrinsics(manifest)
            features.update(calibration)
        command('feature_extractor', ['--database_path',db,'--image_path',images], features)
        matcher = cfg.get('matcher','exhaustive_matcher')
        if matcher not in ('exhaustive_matcher','sequential_matcher'):
            raise ValueError('Unsupported matcher')
        command(matcher, ['--database_path',db], cfg.get('match_options'))
        command('mapper', ['--database_path',db,'--image_path',images,'--output_path',sparse], cfg.get('mapper_options'))
        candidates = []
        for candidate in sorted(p for p in sparse.iterdir() if p.is_dir()):
            text = out / ('text_' + candidate.name)
            text.mkdir()
            command('model_converter',['--input_path',candidate,'--output_path',text,'--output_type','TXT'])
            m = read_model(text)
            candidates.append((len(m['images']), candidate))
        if not candidates:
            raise RuntimeError('COLMAP registered no model')
        best = max(candidates, key=lambda x:x[0])[1]
        selected_name=best.name
        if cfg.get('bundle_adjustment_options'):
            refined=out/'refined'
            refined.mkdir()
            command('bundle_adjuster',['--input_path',best,'--output_path',refined],cfg['bundle_adjustment_options'])
            best=refined
        undistorted = out / 'undistorted'
        command('image_undistorter',['--image_path',images,'--input_path',best,'--output_path',undistorted,
                                    '--output_type','COLMAP','--max_image_size',str(ctx.cfg['prepare']['max_image_side'])])
        text = out / 'model'
        text.mkdir()
        command('model_converter',['--input_path',undistorted/'sparse','--output_path',text,'--output_type','TXT'])
        model = read_model(text)
        images = undistorted / 'images'
        provenance = {'method':'colmap', 'new_sfm_performed':True,
                      'intrinsics_source':calibration_source,'input_poses_used':False,
                      'candidate_registered_counts':[n for n,_ in candidates],
                      'selected_model': selected_name,'final_bundle_adjustment':bool(cfg.get('bundle_adjustment_options'))}
    else:
        raise ValueError('Supported adapters: existing COLMAP text export, colmap. GRAPHOS/Metashape direct automation pending availability.')
    for i in model['images']:
        c = next(c for c in model['cameras'] if c['id']==i['camera_id'])
        with Image.open(images / i['name']) as im:
            if list(im.size) != [c['width'],c['height']]:
                raise ValueError('Working image/calibration dimensions mismatch')
    return export_scene(out, model, images, provenance)
