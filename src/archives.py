"""Use Windows bsdtar; no package installation or automatic downloads."""
import re
import shutil
from pathlib import Path
from .common import safe_relative, sha256, write_json


def inspect_archive(ctx, archive):
    listing = ctx.command(['tar', '-tvf', archive])
    entries = []
    for line in listing.splitlines():
        # bsdtar verbose listing: mode links uid gid size month day time/year name
        fields = line.split(None, 8)
        if len(fields) != 9 or not fields[4].isdigit():
            raise ValueError(f'Unrecognized archive listing: {line}')
        mode, name = fields[0], fields[8]
        safe_relative(name)
        if mode[0] not in ('d', '-'):
            raise ValueError(f'Archive links/special entries are unsupported: {name}')
        entries.append({'name': name, 'bytes': int(fields[4]), 'directory': mode[0] == 'd'})
    names = [e['name'].rstrip('/').casefold() for e in entries]
    if len(names) != len(set(names)):
        raise ValueError('Duplicate/case-colliding archive members')
    return {'archive': str(archive), 'compressed_bytes': archive.stat().st_size,
            'sha256': sha256(archive), 'uncompressed_bytes': sum(e['bytes'] for e in entries), 'entries': entries}


def inspect(ctx, out):
    archives = [inspect_archive(ctx, p) for p in sorted(ctx.dataset.rglob('*'))
                if p.is_file() and p.suffix.lower() in ('.7z', '.zip', '.tar', '.gz', '.tgz')]
    total = sum(a['uncompressed_bytes'] for a in archives)
    free = shutil.disk_usage(out).free
    # 3x expansion allowance plus 2 GiB reserve; excludes future GPU dependencies.
    required = total * 3 + 2 * 1024**3
    report = {'archives': archives, 'total_uncompressed_bytes': total,
              'free_bytes': free, 'preparation_budget_bytes': required,
              'sufficient_for_preparation': free >= required}
    write_json(out / 'archives.json', report)
    return report


def extract(ctx, archive, destination):
    info = inspect_archive(ctx, archive)
    if shutil.disk_usage(destination.parent).free < info['uncompressed_bytes'] * 3 + 2 * 1024**3:
        raise RuntimeError('Insufficient disk space for extraction and working copies')
    destination.mkdir(exist_ok=False)
    ctx.command(['tar', '-xf', archive, '-C', destination])
    for e in info['entries']:
        p = destination / safe_relative(e['name'])
        if e['directory']:
            if not p.is_dir():
                raise RuntimeError(f'Missing extracted directory: {p}')
        elif not p.is_file() or p.stat().st_size != e['bytes']:
            raise RuntimeError(f'Extracted member size mismatch: {p}')
    write_json(destination.parent / (destination.name + '.archive.json'), info)
