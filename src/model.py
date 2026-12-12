"""COLMAP text models. Quaternion order w,x,y,z; world-to-camera x=R X+t."""
from pathlib import Path
import numpy as np
from .common import safe_relative, write_json


def rotation(q):
    """Return a world-to-camera rotation matrix from a normalized wxyz quaternion."""
    q = np.asarray(q, dtype=float)
    if not np.isfinite(q).all() or np.linalg.norm(q) < 1e-12:
        raise ValueError('Invalid quaternion')
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def read_model(folder):
    folder = Path(folder)
    cameras, images, points = {}, [], []
    for line in (folder / 'cameras.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        p = line.split()
        cameras[int(p[0])] = {'id': int(p[0]), 'model': p[1], 'width': int(p[2]),
                              'height': int(p[3]), 'params': list(map(float, p[4:]))}
    lines = iter((folder / 'images.txt').read_text(encoding='utf-8').splitlines())
    for line in lines:
        if not line.strip() or line.startswith('#'):
            continue
        p = line.split(maxsplit=9)
        if len(p) != 10:
            raise ValueError('Invalid COLMAP image record')
        name = safe_relative(p[9]).as_posix()
        obs = next(lines, None)
        if obs is None or obs.startswith('#'):
            raise ValueError('Missing observation line in images.txt')
        tokens = obs.split()
        if len(tokens) % 3:
            raise ValueError('Invalid image observations')
        image = {'id': int(p[0]), 'qvec': list(map(float, p[1:5])),
                 'tvec': list(map(float, p[5:8])), 'camera_id': int(p[8]), 'name': name,
                 'observations': [[float(tokens[i]), float(tokens[i+1]), int(tokens[i+2])]
                                  for i in range(0, len(tokens), 3)]}
        if image['camera_id'] not in cameras:
            raise ValueError('Image references missing camera')
        images.append(image)
    for line in (folder / 'points3D.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        p = line.split()
        points.append({'id': int(p[0]), 'xyz': list(map(float, p[1:4])),
                       'rgb': list(map(int, p[4:7])), 'error': float(p[7]),
                       'track': [[int(p[i]), int(p[i+1])] for i in range(8, len(p), 2)]})
    if not cameras or len(images) < 2 or not points:
        raise ValueError('Need cameras, at least two registered images and sparse points')
    if len({i['name'].casefold() for i in images}) != len(images):
        raise ValueError('Duplicate image names')
    return {'cameras': list(cameras.values()), 'images': images, 'points': points}


def intrinsic(camera):
    """Return the 3x3 pinhole intrinsic matrix; reject distorted camera models."""
    p = camera['params']
    if camera['model'] == 'PINHOLE':
        fx, fy, cx, cy = p
    elif camera['model'] == 'SIMPLE_PINHOLE':
        fx, cx, cy = p
        fy = fx
    else:
        raise ValueError('Training requires undistorted PINHOLE or SIMPLE_PINHOLE cameras')
    return np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=float)


def camera_matrix(image):
    """Return the homogeneous world-to-camera transform [R | t]."""
    m = np.eye(4)
    m[:3, :3] = rotation(image['qvec'])
    m[:3, 3] = image['tvec']
    return m


def resize_model(model, sizes):
    # Split shared cameras per image: rounding can make x/y scaling unequal.
    """Scale pixel intrinsics and observations in place for per-image target sizes."""
    original = {c['id']: c for c in model['cameras']}
    cameras = []
    for idx, image in enumerate(model['images'], 1):
        c = original[image['camera_id']]
        w, h = sizes[image['name']]
        sx, sy = w / c['width'], h / c['height']
        k = intrinsic(c)
        cameras.append({'id': idx, 'model': 'PINHOLE', 'width': w, 'height': h,
                        'params': [k[0,0]*sx, k[1,1]*sy, k[0,2]*sx, k[1,2]*sy]})
        image['camera_id'] = idx
        image['observations'] = [[x*sx, y*sy, p] for x, y, p in image['observations']]
    model['cameras'] = cameras
    return model


def export_ply(path, points):
    with Path(path).open('w', encoding='ascii') as f:
        f.write(f'ply\nformat ascii 1.0\nelement vertex {len(points)}\n')
        f.write('property float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n')
        for p in points:
            f.write(' '.join(map(str, p['xyz'] + p['rgb'])) + '\n')


def write_model(folder, model):
    """Export the neutral scene to standard COLMAP text, preserving track indices."""
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'cameras.txt').open('w',encoding='utf-8') as f:
        f.write('# CAMERA_ID MODEL WIDTH HEIGHT PARAMS\n')
        for c in model['cameras']:
            f.write(' '.join(map(str,[c['id'],c['model'],c['width'],c['height']]+c['params']))+'\n')
    with (folder/'images.txt').open('w',encoding='utf-8') as f:
        f.write('# IMAGE_ID QW QX QY QZ TX TY TZ CAMERA_ID NAME\n')
        for i in model['images']:
            f.write(' '.join(map(str,[i['id']]+i['qvec']+i['tvec']+[i['camera_id'],i['name']]))+'\n')
            f.write(' '.join(str(v) for obs in i['observations'] for v in obs)+'\n')
    with (folder/'points3D.txt').open('w',encoding='utf-8') as f:
        f.write('# POINT3D_ID X Y Z R G B ERROR TRACK\n')
        for point in model['points']:
            values = [point['id']]+point['xyz']+point['rgb']+[point['error']]
            values += [v for pair in point['track'] for v in pair]
            f.write(' '.join(map(str,values))+'\n')


def export_scene(out, model, image_root, provenance):
    """Validate image dimensions indirectly through calibration and export poses, points and provenance."""
    cameras = {c['id']: c for c in model['cameras']}
    for i in model['images']:
        if not (image_root / safe_relative(i['name'])).is_file():
            raise ValueError(f'Model image missing: {i["name"]}')
        k = intrinsic(cameras[i['camera_id']])
        i['world_to_camera'] = camera_matrix(i).tolist()
        i['center'] = (-rotation(i['qvec']).T @ np.array(i['tvec'])).tolist()
    model['image_root'] = str(image_root.resolve())
    model['provenance'] = provenance
    write_json(out / 'scene.json', model)
    export_ply(out / 'sparse.ply', model['points'])
    write_json(out / 'cameras.json', {'cameras': model['cameras'], 'images': [
        {k:v for k,v in i.items() if k != 'observations'} for i in model['images']]})
    return model
