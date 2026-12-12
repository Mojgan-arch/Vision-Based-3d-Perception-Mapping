"""Verify a real COLMAP/Brush run, its input preservation and output provenance."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.common import read_json,write_json,inventory,sha256
from src.model import camera_matrix
from src.brush import ply_count
from src.evaluate import image_metrics

run = Path(sys.argv[1]).resolve()
report_path = Path(sys.argv[2]).resolve()
state = read_json(run/'state.json')
checks = []
for stage,info in state['stages'].items():
    assert info['status']=='complete',(stage,info)
    assert inventory(run/stage)==info['artifacts'],stage
    checks.append(stage+': complete and SHA-256 verified')
for item in read_json(run/'inputs.json'):
    assert sha256(Path(state['dataset'])/item['path'])==item['sha256']
checks.append('Every original dataset archive is unchanged')
for item in read_json(run/'source.json'):
    assert sha256(Path('src')/item['path'])==item['sha256']
checks.append('Executed source matches current source files')
scene = read_json(run/'sfm'/'scene.json')
assert scene['provenance']['new_sfm_performed'] is True
assert scene['provenance'].get('input_poses_used') is False
for image in scene['images']:
    matrix = camera_matrix(image)
    np.testing.assert_allclose(matrix[:3,:3] @ matrix[:3,:3].T,np.eye(3),atol=1e-10)
    np.testing.assert_allclose((matrix @ (image['center']+[1.]))[:3],0,atol=1e-10)
checks.append('Fresh SfM provenance and real camera transforms verified')
training = read_json(run/'train'/'training.json')
assert training['backend']=='brush'
assert ply_count(run/'train'/'gaussians.ply')==training['gaussians']
assert training['gaussians']>0
split = read_json(run/'train'/'split.json')
assert not set(split['train'])&set(split['test'])
assert len(training['renders'])==len(split['test'])
metrics = read_json(run/'evaluate'/'metrics.json')
rows = []
for item,metric in zip(training['renders'],metrics['held_out_metrics']):
    with Image.open(run/'train'/item['file']) as pred, Image.open(run/'train'/item['target']) as target:
        measured = image_metrics(pred.convert('RGB'),target.convert('RGB'))
        np.testing.assert_allclose(measured['psnr_db'],metric['psnr_db'],rtol=1e-9)
        np.testing.assert_allclose(measured['ssim'],metric['ssim'],rtol=1e-9)
        rows.append((target.convert('RGB').copy(),pred.convert('RGB').copy(),item['source'],measured))
checks.append('Real model, disjoint holdout split and independently recomputed PSNR/SSIM verified')
all_logs = '\n'.join(p.read_text(encoding='utf-8',errors='replace') for p in (Path('logs')/run.parent.name/run.name).glob('command-*.log'))
assert 'NVIDIA GeForce RTX 5060 Laptop GPU' in all_logs
assert 'backend: Vulkan' in all_logs
assert 'Starting from colmap points' in all_logs
assert 'Starting with random splat config' not in all_logs
checks.append('Brush log confirms RTX 5060 Vulkan execution and SfM-point initialization')
samples = training['gpu_usage']['samples']
memory = [float(s['gpu'].split(',')[1]) for s in samples if s.get('gpu')]
report = {'status':'passed','checks':checks,'input_images':metrics['input_images'],
          'registered_images':metrics['registered_images'],'sparse_points':metrics['sparse_points'],
          'gaussians':training['gaussians'],'train_views':len(split['train']),'test_views':len(split['test']),
          'iterations':training['iterations'],'mean_reprojection_error_px':metrics['mean_reprojection_error_working_px'],
          'mean_psnr_db':metrics['mean_psnr_db'],'mean_ssim':metrics['mean_ssim'],
          'sampled_peak_gpu_memory_mib':max(memory) if memory else None,
          'gpu_memory_scope':'Whole GPU samples, not an exact per-process peak',
          'stage_seconds':{k:v['seconds'] for k,v in state['stages'].items()},
          'unregistered_images':sorted({i['name'] for i in read_json(run/'prepare'/'dataset.json')['images']}-{i['name'] for i in scene['images']})}
write_json(report_path,report)
# A shareable comparison, outside hashed stage directories.
dest = Path('outputs/reports')
dest.mkdir(exist_ok=True)
width=1280
row_height=max(a.height for a,_,_,_ in rows)+55
sheet=Image.new('RGB',(width,len(rows)*row_height),(245,245,245))
draw=ImageDraw.Draw(sheet)
for idx,(target,pred,name,m) in enumerate(rows):
    y=idx*row_height
    draw.text((10,y+8),f'Target: {name}',fill='black')
    draw.text((650,y+8),f'Gaussian render | PSNR {m["psnr_db"]:.2f} dB | SSIM {m["ssim"]:.3f}',fill='black')
    sheet.paste(target,(0,y+35))
    sheet.paste(pred,(640,y+35))
sheet.save(dest/(run.name+'_comparison.png'))
print(json.dumps(report,indent=2))
