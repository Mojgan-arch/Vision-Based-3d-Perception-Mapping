"""CLI stage orchestration with input, source and artifact integrity checks."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
import time
import traceback
from .common import Context, disjoint, inventory, read_json, write_json

STAGES = ['inspect','prepare','sfm','train','visualize','evaluate']


def main(argv=None):
    p = argparse.ArgumentParser(description='Native Windows SfM and Gaussian Splatting pipeline')
    p.add_argument('--dataset',required=True,type=Path)
    p.add_argument('--config',required=True,type=Path)
    p.add_argument('--output',type=Path,default=Path('outputs'))
    p.add_argument('--logs',type=Path,default=Path('logs'))
    p.add_argument('--run-id',required=True)
    p.add_argument('--stages',nargs='+',choices=STAGES+['all'],default=['all'])
    p.add_argument('--resume',action='store_true')
    args = p.parse_args(argv)
    try:
        if sys.platform != 'win32':
            raise RuntimeError('This project execution profile requires native Windows')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',args.run_id):
            raise ValueError('run-id must be a simple alphanumeric identifier')
        if not args.dataset.is_dir():
            raise ValueError('Dataset directory does not exist')
        cfg = read_json(args.config)
        dataset_id = re.sub(r'[^A-Za-z0-9_.-]','_',args.dataset.resolve().name)
        run = args.output.resolve()/dataset_id/args.run_id
        logs = args.logs.resolve()/dataset_id/args.run_id
        disjoint(args.dataset,run)
        disjoint(args.dataset,logs)
        source = inventory(Path(__file__).parent)
        source = [i for i in source if i['path'].endswith('.py')]
        inputs = inventory(args.dataset)
        signature = hashlib.sha256(json.dumps({'config':cfg,'dataset':str(args.dataset.resolve()),
            'inputs':inputs,'source':source},sort_keys=True).encode()).hexdigest()
        state_file = run/'state.json'
        if state_file.exists():
            if not args.resume:
                raise ValueError('Run already exists; choose a new run-id or use --resume')
            state = read_json(state_file)
            if state['signature'] != signature:
                raise ValueError('Source, input data or configuration changed; choose a new run-id')
        else:
            if run.exists() and any(run.iterdir()):
                raise ValueError('Output directory is nonempty without a valid state file')
            run.mkdir(parents=True,exist_ok=True)
            state = {'signature':signature,'dataset':str(args.dataset.resolve()),'config':cfg,
                     'python':sys.version,'platform':platform.platform(),'stages':{}}
            write_json(run/'inputs.json',inputs)
            write_json(run/'source.json',source)
            write_json(run/'config.json',cfg)
            write_json(state_file,state)
        ctx = Context(args.dataset,cfg,run,logs,args.resume)
        from .archives import inspect
        from .prepare import prepare
        from .sfm import sfm
        from .training import train
        from .visualize import visualize
        from .evaluate import evaluate
        handlers = dict(zip(STAGES,[inspect,prepare,sfm,train,visualize,evaluate]))
        requested = STAGES if 'all' in args.stages else [s for s in STAGES if s in args.stages]
        for stage in requested:
            existing = state['stages'].get(stage,{})
            destination = run/stage
            optional_training = state['stages'].get('train',{}) if stage in ('evaluate','visualize') else {}
            dependencies_signature = hashlib.sha256(json.dumps(optional_training,sort_keys=True).encode()).hexdigest()
            if existing.get('status')=='complete':
                if inventory(destination) != existing['artifacts']:
                    raise ValueError(f'{stage} artifacts changed or are missing; choose a new run-id')
                if existing.get('dependencies_signature') == dependencies_signature:
                    print(f'SKIP {stage}: verified complete')
                    continue
            deps = {'sfm':['prepare'],'train':['sfm'],'visualize':['sfm'],'evaluate':['sfm']}.get(stage,[])
            for dep in deps:
                status = state['stages'].get(dep,{})
                if status.get('status')!='complete' or inventory(run/dep)!=status.get('artifacts'):
                    raise ValueError(f'{stage} requires completed, intact {dep}')
            if destination.exists() and any(destination.iterdir()) and stage!='train':
                # Preserve failed work instead of deleting or silently reusing it.
                failed = run/f'{stage}.attempt-{time.time_ns()}'
                destination.rename(failed)
            destination.mkdir(exist_ok=True)
            state['stages'][stage] = {'status':'running'}
            write_json(state_file,state)
            started = time.perf_counter()
            print(f'RUN {stage}',flush=True)
            try:
                handlers[stage](ctx,destination)
                state['stages'][stage] = {'status':'complete','seconds':time.perf_counter()-started,
                                           'artifacts':inventory(destination),'dependencies_signature':dependencies_signature}
            except Exception as e:
                state['stages'][stage] = {'status':'failed','seconds':time.perf_counter()-started,'error':str(e)}
                (logs/f'{stage}.error.log').write_text(traceback.format_exc(),encoding='utf-8')
                write_json(state_file,state)
                raise
            write_json(state_file,state)
            print(f'DONE {stage}: {destination}',flush=True)
        return 0
    except Exception as e:
        print(f'ERROR: {e}',file=sys.stderr)
        return 1
