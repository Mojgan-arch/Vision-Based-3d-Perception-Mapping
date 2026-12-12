"""JSON, SHA-256, path validation and monitored subprocess utilities."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')
    temp.replace(path)


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def safe_relative(name):
    name = name.replace('\\', '/')
    p = Path(name)
    if not name or name.startswith('/') or p.is_absolute() or ':' in name or '..' in p.parts:
        raise ValueError(f'Unsafe relative path: {name}')
    reserved = {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}
    if any(part.endswith((' ','.')) or part.split('.')[0].upper() in reserved for part in p.parts):
        raise ValueError(f'Unsafe Windows filename: {name}')
    return p


def disjoint(a, b):
    a, b = Path(a).resolve(), Path(b).resolve()
    if a == b or a in b.parents or b in a.parents:
        raise ValueError(f'Input/output paths must be disjoint: {a}, {b}')


class Context:
    def __init__(self, dataset, config, run, logs, resume=False):
        self.dataset, self.cfg = Path(dataset).resolve(), config
        self.run, self.logs = Path(run).resolve(), Path(logs).resolve()
        self.resume = resume
        self.logs.mkdir(parents=True, exist_ok=True)
        cache = self.run / 'cache'
        # Process-local environment only; no global PATH or settings changes.
        for key, name in [('TORCH_EXTENSIONS_DIR','torch_extensions'),('CUDA_CACHE_PATH','cuda'),('PIP_CACHE_DIR','pip')]:
            os.environ[key] = str(cache/name)

    def command(self, args, cwd=None, env=None, timeout=3600, monitor_gpu=False, gpu_limit_mib=None):
        args = [str(x) for x in args]
        started = time.time()
        with (self.logs / 'commands.jsonl').open('a', encoding='utf-8') as journal:
            journal.write(json.dumps({'started': started, 'argv': args, 'cwd': str(cwd or Path.cwd())}) + '\n')
        child_env = dict(os.environ)
        child_env.update(env or {})
        output_path = self.logs / f'command-{time.time_ns()}.log'
        samples, next_sample = [], 0.0
        failure = None
        with output_path.open('w',encoding='utf-8') as output:
            proc = subprocess.Popen(args, cwd=cwd, env=child_env, stdout=output, stderr=subprocess.STDOUT)
            while proc.poll() is None:
                if time.time()-started > timeout:
                    failure = f'Command exceeded {timeout} seconds'
                    proc.kill()
                    break
                if monitor_gpu and time.time() >= next_sample:
                    next_sample = time.time()+(1 if gpu_limit_mib else 3)
                    try:
                        query = subprocess.run(['nvidia-smi','--query-gpu=name,memory.used,utilization.gpu',
                            '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10)
                        samples.append({'seconds':time.time()-started,'gpu':query.stdout.strip(),'error':query.stderr.strip()})
                        if gpu_limit_mib and query.returncode==0:
                            used=[float(row.split(',')[1]) for row in query.stdout.splitlines() if row.strip()]
                            if used and max(used)>gpu_limit_mib:
                                failure=f'Whole-GPU usage exceeded configured safety threshold {gpu_limit_mib} MiB'
                                proc.kill()
                                break
                    except (OSError,subprocess.TimeoutExpired) as e:
                        samples.append({'seconds':time.time()-started,'error':str(e)})
                try:
                    proc.wait(timeout=.2)
                except subprocess.TimeoutExpired:
                    pass
            proc.wait()
        stdout = output_path.read_text(encoding='utf-8',errors='replace')
        if monitor_gpu:
            write_json(self.logs/'gpu-samples.json',{'scope':'Whole GPU usage, sampled every ~1 second with guard or ~3 seconds otherwise; not exact peak allocation',
                                                   'guard_mib':gpu_limit_mib,
                                                   'samples':samples})
        with (self.logs / 'commands.log').open('a', encoding='utf-8') as log:
            log.write(f'\n{args!r}\nexit={proc.returncode}; seconds={time.time()-started:.3f}\n{stdout}\n')
        if failure:
            raise RuntimeError(failure)
        if proc.returncode:
            raise RuntimeError(f'Command failed ({proc.returncode}): {args[0]} {args[1:2]}; see {self.logs}')
        return stdout


def inventory(root):
    root = Path(root)
    return [{'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha256(p)}
            for p in sorted(root.rglob('*')) if p.is_file()]
