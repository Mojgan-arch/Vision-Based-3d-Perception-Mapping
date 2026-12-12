"""Create a factual, self-contained comparison; never alter run directories."""
import argparse,html,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.common import read_json,write_json,sha256,inventory
from src.model import read_model,intrinsic,camera_matrix
from src.pose_metrics import compare_poses
from src.evaluate import image_metrics

p=argparse.ArgumentParser()
p.add_argument('--baseline',required=True,type=Path)
p.add_argument('--runs',nargs='+',required=True,type=Path)
p.add_argument('--out',required=True,type=Path)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
roots=[a.baseline]+a.runs
reference=read_model(read_json(a.baseline/'prepare/dataset.json')['model_path'])
base_names={i['name'] for i in read_json(a.baseline/'sfm/scene.json')['images']}
base_training=read_json(a.baseline/'train/training.json')
baseline_targets={r['source']:a.baseline/'train'/r['target'] for r in base_training['renders']}
evaluation_sizes={name:list(Image.open(file).size) for name,file in baseline_targets.items()}
records=[]
all_renders=[]

def normalized_reprojection(scene):
    cameras={c['id']:c for c in scene['cameras']}
    points={p['id']:np.array(p['xyz']+[1.]) for p in scene['points']}
    values=[]
    for i in scene['images']:
        c=cameras[i['camera_id']]
        k=intrinsic(c)
        transform=camera_matrix(i)
        for x,y,pid in i['observations']:
            if pid not in points:
                continue
            xyz=(transform@points[pid])[:3]
            if xyz[2]<=0:
                continue
            uv=k@xyz
            values.append(float(np.linalg.norm(uv[:2]/uv[2]-[x,y]))*1600/max(c['width'],c['height']))
    return float(np.mean(values)) if values else None

for root in roots:
    state=read_json(root/'state.json')
    for stage,info in state['stages'].items():
        if info['status']!='complete' or inventory(root/stage)!=info['artifacts']:
            raise ValueError(f'Incomplete/modified run: {root}/{stage}')
    for original in read_json(root/'inputs.json'):
        assert sha256(Path(state['dataset'])/original['path'])==original['sha256']
    scene=read_json(root/'sfm/scene.json')
    metrics=read_json(root/'evaluate/metrics.json')
    train=read_json(root/'train/training.json')
    renders={r['source']:r for r in train['renders']}
    assert renders.keys()==baseline_targets.keys(),'Evaluation identities changed'
    recomputed=[]
    for name,item in renders.items():
        target=root/'train'/item['target']
        assert sha256(target)==sha256(baseline_targets[name]),'Evaluation target bytes changed'
        with Image.open(root/'train'/item['file']) as pred,Image.open(target) as truth:
            m=image_metrics(pred.convert('RGB'),truth.convert('RGB'))
        recomputed.append({'image':name,**m})
    avg_psnr=float(np.mean([m['psnr_db'] for m in recomputed]))
    avg_ssim=float(np.mean([m['ssim'] for m in recomputed]))
    np.testing.assert_allclose(avg_psnr,metrics['mean_psnr_db'],rtol=1e-8)
    np.testing.assert_allclose(avg_ssim,metrics['mean_ssim'],rtol=1e-8)
    common=[i for i in scene['images'] if i['name'] in base_names]
    assert len(common)==len(base_names),'Missing baseline-registered poses'
    poses=compare_poses(scene,reference)
    common_poses=compare_poses({'images':common},reference)
    samples=(train.get('gpu_usage') or {}).get('samples',[])
    memory=[float(s['gpu'].split(',')[1]) for s in samples if s.get('gpu')]
    native_sfm=state['stages']['sfm']['seconds']
    source_sfm=scene['provenance'].get('source_sfm_seconds',native_sfm)
    config=state['config']
    record={'run':root.name,'root':str(root.resolve()),'registered_images':metrics['registered_images'],
        'input_images':metrics['input_images'],'sparse_points':metrics['sparse_points'],
        'reprojection_px':metrics['mean_reprojection_error_working_px'],
        'reprojection_at1600px':normalized_reprojection(scene),
        'psnr_db':avg_psnr,'ssim':avg_ssim,'per_view':recomputed,'gaussians':train['gaussians'],
        'iterations':train['iterations'],'sfm_long_side':config['prepare']['max_image_side'],
        'training_long_side':config['train']['max_resolution'],'eval_sizes':evaluation_sizes,
        'sh_degree':config['train']['sh_degree'],'stage_seconds':{k:v['seconds'] for k,v in state['stages'].items()},
        'training_seconds':state['stages']['train']['seconds'],
        'wall_seconds':sum(v['seconds'] for v in state['stages'].values()),
        'sfm_compute_seconds':source_sfm,'sfm_reused':bool(config['sfm'].get('reuse_run')),
        'sampled_gpu_mib':max(memory) if memory else None,'pose_all':poses,'pose_common_baseline':common_poses,
        'unregistered':sorted({i['name'] for i in read_json(root/'prepare/dataset.json')['images']}-{i['name'] for i in scene['images']})}
    records.append(record)
    all_renders.append({n:root/'train'/r['file'] for n,r in renders.items()})
snapshot=read_json(a.out/'baseline_snapshot.json')
assert inventory(a.baseline)==snapshot['files'],'Baseline changed'
assert inventory(Path('logs')/a.baseline.parent.name/a.baseline.name)==snapshot['logs'],'Baseline logs changed'
summary={'runs':records,'baseline_preserved':True,'exact_holdout_targets_verified':True,
    'protocol':'Identical held-out identities, image bytes, resolution and pixel intrinsics. Each reconstruction uses its own estimated extrinsics. SfM uses all photographs; additional registered images become training views.',
    'pose_protocol':f'Independent Sim(3) center alignment to supplied reference poses, also evaluated on the identical {len(base_names)} baseline cameras. Reference units are not assumed to be metres.',
    'memory_protocol':'Sampled whole-GPU usage, not exact peak; 6500 MiB stop threshold for new runs.',
    'limitations':['Only one 14-image scene; not a controlled ablation or general benchmark',
                  'Sparse points/Gaussian centers are not validated surfaces',
                  'No reference laser accuracy/completeness reported',
                  'Brush checkpoints reset optimizer state on warm-start']}
write_json(a.out/'comparison.json',summary)

# Each row uses the same original evaluation target and all rendered results.
names=sorted(baseline_targets)
for idx,name in enumerate(names):
    files=[baseline_targets[name]]+[mapping[name] for mapping in all_renders]
    width,height=evaluation_sizes[name]
    sheet=Image.new('RGB',(width*len(files),height+44),'#f4f4f4')
    draw=ImageDraw.Draw(sheet)
    titles=['Original evaluation target']+[r['run'] for r in records]
    for col,(file,title) in enumerate(zip(files,titles)):
        with Image.open(file) as im:
            sheet.paste(im.convert('RGB'),(col*width,40))
        draw.text((col*width+8,8),title,fill='#111111')
    sheet.save(a.out/f'comparison_{idx+1}.png')

columns=[('Registered images','registered_images'),('Sparse points','sparse_points'),
    ('Mean reprojection (working px)','reprojection_px'),('Reprojection normalized to 1600 px','reprojection_at1600px'),
    ('Held-out PSNR (dB)','psnr_db'),('Held-out SSIM','ssim'),('Gaussians','gaussians'),
    ('Training iterations','iterations'),('SfM long side (px)','sfm_long_side'),('Training long side (px)','training_long_side'),
    ('SH degree','sh_degree'),('Training stage time (s)','training_seconds'),('Total observed wall time (s)','wall_seconds'),
    ('SfM computation (s; reused if indicated)','sfm_compute_seconds'),('Sampled GPU memory (MiB)','sampled_gpu_mib')]
def fmt(value):
    return f'{value:.4f}' if isinstance(value,float) else str(value)
head=''.join('<th>'+html.escape(r['run'])+'</th>' for r in records)
rows=''.join('<tr><th>'+label+'</th>'+''.join('<td>'+fmt(r[key])+'</td>' for r in records)+'</tr>' for label,key in columns)
page='''<!doctype html><html><head><meta charset="utf-8"><title>Phase 2 reconstruction comparison</title>
<style>body{font:16px system-ui;margin:32px;background:#f6f7fa;color:#172337}table{border-collapse:collapse;width:100%;background:white}th,td{text-align:left;padding:10px;border-bottom:1px solid #d5dbe4}h1{font-size:28px}.wide{overflow:auto}img{max-width:none;width:2560px}p{max-width:1100px;line-height:1.55}.good{color:#006b50}a{color:#084db8}</style></head><body>
<h1>Phase 2: baseline versus improved reconstruction</h1>'''
page+='<p class="good">Baseline and original archive hashes verified unchanged. Evaluation uses the exact same three target images.</p>'
page+='<p>'+html.escape(summary['protocol'])+'</p><table><tr><th>Measurement</th>'+head+'</tr>'+rows+'</table>'
page+='<h2>Diagnosis and changes</h2><p>The baseline used 640-pixel training, 1500 iterations, SH0 and only 1562 final Gaussians. Three views failed registration, leaving only eight training images. These are strong capacity and observation limits. JPEG preparation also used a lower quality setting. The new SfM uses 3200-pixel images, quality-98 JPEG preparation, additional SIFT features, guided matching, more registration attempts, two-view tracks and final bundle adjustment. Reference intrinsics remain fixed; reference poses were used only for evaluation.</p>'
page+='<p>The new Gaussian experiments increase training resolution, iterations, spherical-harmonic degree and densification. These changes do not guarantee that every held-out metric improves. Read the actual table and image comparisons together; the run name is not a claim that all metrics improved.</p>'
page+='<p>Evaluation sizes: '+html.escape(str(sorted({tuple(s) for s in evaluation_sizes.values()})))+'. Native reprojection errors use different image resolutions; the normalized row is more comparable. The final run reuses the progressive run\'s SfM; its observed time excludes that original computation.</p>'
page+='<h2>Reference-pose comparison</h2><p>'+html.escape(summary['pose_protocol'])+'</p><table><tr><th>Run</th><th>Common-camera center RMSE (reference units)</th><th>Center RMSE (% camera extent)</th><th>Mean rotation error (degrees)</th></tr>'
for r in records:
    p=r['pose_common_baseline']
    page+=f'<tr><td>{r["run"]}</td><td>{p["center_rmse"]:.6f}</td><td>{p["center_rmse_percent_extent"]:.4f}</td><td>{p["rotation_mean_degrees"]:.4f}</td></tr>'
page+='</table><h2>Original versus rendered views</h2><p>Columns: original, baseline, progressive, improved. Scroll horizontally for full-size comparisons.</p>'
for idx,name in enumerate(names):
    page+=f'<h3>{html.escape(name)}</h3><div class="wide"><img src="comparison_{idx+1}.png" alt="Original and rendered comparison"></div>'
page+='<h2>Interactive inspection</h2><p>Double-click <b>launch_improved_viewer.cmd</b> in the project root to open the Gaussian model in Brush. Use the viewer\'s Controls panel for orbit, pan, zoom and fly-through controls. This report is an image comparison, not a 3D viewer.</p>'
page+='<h2>Limits</h2><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in summary['limitations'])+'</ul><p>'+summary['memory_protocol']+'</p></body></html>'
(a.out/'index.html').write_text(page,encoding='utf-8')
print(json.dumps([{k:r[k] for k in ('run','registered_images','sparse_points','psnr_db','ssim','gaussians','wall_seconds','sampled_gpu_mib')} for r in records],indent=2))
