"""Compute pinhole reprojection residuals and saved-image quality metrics."""
import math
import numpy as np
from PIL import Image
from .common import read_json, write_json
from .model import intrinsic, camera_matrix


def reprojection(scene):
    """Project observed 3D points with K[R|t]; return mean/RMS pixel residuals."""
    cameras = {c['id']:c for c in scene['cameras']}
    points = {p['id']:np.array(p['xyz']+[1.]) for p in scene['points']}
    errors = []
    behind = 0
    for i in scene['images']:
        matrix = camera_matrix(i)
        k = intrinsic(cameras[i['camera_id']])
        for x,y,p in i['observations']:
            if p not in points:
                continue
            xyz = (matrix @ points[p])[:3]
            if xyz[2] <= 0:
                behind += 1
                continue
            uv = k @ xyz
            errors.append(float(np.linalg.norm(uv[:2]/uv[2] - [x,y])))
    return {'reprojected_observations':len(errors),'behind_camera_observations':behind,
            'mean_reprojection_error_working_px':float(np.mean(errors)) if errors else None,
            'rms_reprojection_error_working_px':float(np.sqrt(np.mean(np.square(errors)))) if errors else None}


def image_metrics(pred, truth):
    """Compare equal-sized RGB arrays using normalized MSE, PSNR and Gaussian-window SSIM."""
    pred, truth = np.asarray(pred,dtype=float)/255, np.asarray(truth,dtype=float)/255
    if pred.shape != truth.shape:
        raise ValueError('Evaluation images have different dimensions')
    mse = float(np.mean((pred-truth)**2))
    result = {'mse':mse,'psnr_db':10*math.log10(1/mse) if mse else None,'perfect_match':mse==0}
    try:
        from skimage.metrics import structural_similarity
        result['ssim'] = float(structural_similarity(truth,pred,data_range=1.,channel_axis=2,
            gaussian_weights=True,sigma=1.5,use_sample_covariance=False))
    except ImportError:
        result['ssim'] = None
        result['ssim_unavailable_reason'] = 'scikit-image is not installed'
    return result


def evaluate(ctx, out):
    scene = read_json(ctx.run/'sfm'/'scene.json')
    prepared = read_json(ctx.run/'prepare'/'dataset.json')
    result = {'input_images':len(prepared['images']),'registered_images':len(scene['images']),
              'sparse_points':len(scene['points']),'provenance':scene['provenance'],**reprojection(scene),
              'geometry_comparison':{'status':'not_performed','reason':
                'Requires justified geometry extraction, scale/coordinate alignment and defined overlap. Gaussian centers are not a validated surface.'}}
    training = ctx.run/'train'/'training.json'
    if training.is_file():
        train = read_json(training)
        metrics = []
        for item in train['renders']:
            target_path = ctx.run/'train'/item['target'] if 'target' in item else scene['image_root']+'/'+item['source']
            with Image.open(ctx.run/'train'/item['file']) as pred, Image.open(target_path) as target:
                metrics.append({'image':item['source'],**image_metrics(pred.convert('RGB'),target.convert('RGB'))})
        result['held_out_metrics'] = metrics
        result['evaluation_protocol'] = read_json(ctx.run/'train'/'split.json')['protocol']
        result['peak_gpu_allocated_bytes'] = train['peak_allocated_bytes']
        result['backend_gpu_usage'] = train.get('gpu_usage')
        result['training_backend'] = train.get('backend','gsplat')
        result['training_iterations'] = train['iterations']
        result['trained_gaussians'] = train['gaussians']
        if metrics:
            values = [m['psnr_db'] for m in metrics if m['psnr_db'] is not None]
            result['mean_psnr_db'] = float(np.mean(values)) if values else None
            values = [m['ssim'] for m in metrics if m.get('ssim') is not None]
            result['mean_ssim'] = float(np.mean(values)) if values else None
    else:
        result['held_out_metrics'] = None
        result['render_evaluation_status'] = 'not_available_until_real_GPU_training_completes'
    state = ctx.run/'state.json'
    result['stage_seconds'] = {k:v.get('seconds') for k,v in read_json(state)['stages'].items()} if state.exists() else {}
    write_json(out/'metrics.json',result)
    return result
