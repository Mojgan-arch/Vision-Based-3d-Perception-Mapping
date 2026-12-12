"""Freeze reference holdout images and intrinsics; use the NEW estimated extrinsics."""
import copy
from pathlib import Path
import shutil
import numpy as np
from PIL import Image
from .common import read_json,write_json,sha256,inventory,safe_relative
from .model import read_model,intrinsic,camera_matrix,export_ply


def frame(image,camera,name):
    # NeRF/OpenGL convention is camera-to-world, +Y up, -Z forward.
    """Convert COLMAP world-to-camera extrinsics to OpenGL camera-to-world coordinates."""
    c2w=np.linalg.inv(camera_matrix(image))@np.diag([1.,-1.,-1.,1.])
    k=intrinsic(camera)
    return {'file_path':'images/'+name,'w':camera['width'],'h':camera['height'],
            'fl_x':float(k[0,0]),'fl_y':float(k[1,1]),'cx':float(k[0,2]),'cy':float(k[1,2]),
            'transform_matrix':c2w.tolist()}


def prepare_fixed(scene,destination,cfg):
    """Copy verified baseline targets/intrinsics while using current estimated extrinsics."""
    root=Path(cfg['evaluation_reference']).resolve()
    reference_state=read_json(root/'state.json')['stages']['train']
    if reference_state['status']!='complete' or inventory(root/'train')!=reference_state['artifacts']:
        raise ValueError('Reference evaluation artifacts changed')
    reference=read_json(root/'train/training.json')
    split=read_json(root/'train/split.json')
    # Baseline's exact undistorted 640px intrinsics are stored in its trainer input.
    reference_model=read_model(root/'train/dataset/sparse/0')
    reference_images={i['name']:i for i in reference_model['images']}
    reference_cameras={c['id']:c for c in reference_model['cameras']}
    source_to_flat={m['source']:m['name'] for m in split['mapping']}
    evaluation={r['source']:r for r in reference['renders']}
    existing={i['name'] for i in scene['images']}
    if not evaluation.keys()<=existing:
        raise ValueError(f'Improved reconstruction is missing fixed holdouts: {evaluation.keys()-existing}')
    target=Path(destination)/'images'
    target.mkdir(parents=True,exist_ok=True)
    cams={c['id']:c for c in scene['cameras']}
    train_frames,val_frames,mapping=[],[],[]
    train_ids=set()
    for index,image in enumerate(sorted(scene['images'],key=lambda x:x['name'])):
        source=image['name']
        name=f'view_{index:05d}.png'
        camera=copy.deepcopy(cams[image['camera_id']])
        if source in evaluation:
            entry=evaluation[source]
            original=root/'train'/entry['target']
            shutil.copy2(original,target/name)
            baseline_image=reference_images[source_to_flat[source]]
            camera=copy.deepcopy(reference_cameras[baseline_image['camera_id']])
            val_frames.append(frame(image,camera,name))
            kind='test'
        else:
            with Image.open(Path(scene['image_root'])/safe_relative(source)) as im:
                im=im.convert('RGB')
                old_width,old_height=im.size
                im.thumbnail((cfg['max_resolution'],cfg['max_resolution']),Image.Resampling.LANCZOS)
                w,h=im.size
                im.save(target/name)
            k=intrinsic(camera)
            sx,sy=w/old_width,h/old_height
            camera.update(model='PINHOLE',width=w,height=h,params=[k[0,0]*sx,k[1,1]*sy,k[0,2]*sx,k[1,2]*sy])
            train_frames.append(frame(image,camera,name))
            train_ids.add(image['id'])
            kind='train'
        mapping.append({'source':source,'name':name,'size':[camera['width'],camera['height']],
                        'split':kind,'target_sha256':sha256(target/name)})
    points=[p for p in scene['points'] if sum(t[0] in train_ids for t in p['track'])>=2]
    limit=min(cfg.get('max_initial_points',50000),cfg['max_splats'])
    if len(points)>limit:
        points=[points[int(i*len(points)/limit)] for i in range(limit)]
    if len(points)<2:
        raise ValueError('Not enough training-supported sparse points')
    export_ply(Path(destination)/'seed.ply',points)
    write_json(Path(destination)/'transforms_train.json',{'camera_model':'OPENCV',
        'ply_file_path':'seed.ply','frames':train_frames})
    write_json(Path(destination)/'transforms_val.json',{'camera_model':'OPENCV','frames':val_frames})
    return {'train':[m['name'] for m in mapping if m['split']=='train'],
            'test':[m['name'] for m in mapping if m['split']=='test'],'mapping':mapping,'initial_points':len(points),
            'reference_run':str(root),
            'protocol':'Exact baseline holdout identities, target image bytes and intrinsics; new estimated extrinsics. Held out from Gaussian optimization only; SfM uses all photos.'}
