"""Validate images and create calibrated, resized working copies."""
from pathlib import Path
from PIL import Image
from .archives import extract
from .common import safe_relative, sha256, write_json


def prepare(ctx, out):
    cfg = ctx.cfg['prepare']
    roots = {'dataset': ctx.dataset}
    for spec in cfg.get('archives', []):
        if not cfg.get('extract_archives', False):
            raise RuntimeError('Archive extraction disabled in configuration')
        key = spec['key']
        safe_relative(key)
        if key in roots or len(Path(key).parts) != 1:
            raise ValueError('Archive keys must be unique simple names')
        archive = ctx.dataset / safe_relative(spec['path'])
        root = out / 'extracted' / key
        root.parent.mkdir(exist_ok=True)
        extract(ctx, archive, root)
        roots[key] = root
    image_cfg = cfg['images']
    source = roots[image_cfg.get('root', 'dataset')] / safe_relative(image_cfg['path'])
    if not source.is_dir():
        raise ValueError(f'Image directory missing: {source}')
    files = sorted(p for p in source.rglob('*') if p.suffix.lower() in ('.jpg','.jpeg','.png','.tif','.tiff') and p.is_file())
    if len(files) < 3:
        raise ValueError('At least three images required')
    max_side = int(cfg.get('max_image_side', 1000))
    if max_side < 32:
        raise ValueError('max_image_side must be at least 32')
    entries, seen = [], set()
    for path in files:
        name = path.relative_to(source).as_posix()
        if name.casefold() in seen:
            raise ValueError('Case-colliding images')
        seen.add(name.casefold())
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            # Do not silently rotate calibrated images based on EXIF.
            if image.getexif().get(274, 1) != 1:
                raise ValueError(f'Nontrivial EXIF orientation needs explicit calibration-aware handling: {name}')
            original = list(image.size)
            image = image.convert('RGB')
            image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            dest = out / 'images' / safe_relative(name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.suffix.lower() in ('.jpg','.jpeg') and cfg.get('jpeg_quality'):
                image.save(dest,quality=cfg['jpeg_quality'],subsampling=0)
            else:
                image.save(dest)
            entries.append({'name': name, 'original_size': original, 'size': list(image.size),
                            'source_sha256': sha256(path), 'working_sha256': sha256(dest)})
    detected = []
    for key, root in roots.items():
        for p in root.rglob('cameras.txt'):
            detected.append({'root': key, 'path': str(p.parent),
                             'has_poses': (p.parent/'images.txt').is_file(),
                             'has_points': (p.parent/'points3D.txt').is_file()})
    model_spec = cfg.get('model')
    model_path = None if not model_spec else str((roots[model_spec.get('root','dataset')] / safe_relative(model_spec['path'])).resolve())
    manifest = {'images': entries, 'source_image_root': str(source), 'model_path': model_path,
                'detected_camera_models': detected,
                'reference_clouds': [str(p) for root in roots.values() for p in root.rglob('*.ply')]}
    write_json(out / 'dataset.json', manifest)
    return manifest
