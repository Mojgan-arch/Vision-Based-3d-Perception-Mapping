"""CPU-only static checks for the distributable repository; never runs training."""
import ast
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def check():
    """Validate Python syntax, local Markdown links, SVG and public file sizes."""
    failures = []
    files = [p for p in ROOT.rglob('*') if p.is_file()
             and p.suffix.lower() not in {'.zip', '.7z', '.ply', '.pt', '.pth'}
             and p.relative_to(ROOT).as_posix() != 'assets/pipes_demo.mp4.mp4'
             and not any(part in {'.publication', '.git', '.venv', '__pycache__',
                                  'tools', 'Datasets', 'outputs', 'logs', '.cache'}
                         for part in p.relative_to(ROOT).parts)]
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        limit = 9_500_000 if path.suffix.lower() == '.mp4' else 5 * 1024**2
        if path.stat().st_size >= limit:
            failures.append(f'Public file exceeds size limit ({limit} bytes): {relative}')
        if path.suffix == '.py':
            ast.parse(path.read_text(encoding='utf-8'), filename=relative)
        elif path.suffix == '.json':
            json.loads(path.read_text(encoding='utf-8'))
        elif path.suffix == '.svg':
            ET.parse(path)
        elif path.suffix == '.md':
            for link in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if re.match(r'https?://|mailto:|#', link):
                    continue
                target, _, fragment = link.partition('#')
                destination = (path.parent / target).resolve()
                if not destination.is_file():
                    failures.append(f'Broken local link: {relative}: {link}')
                elif fragment.startswith('L') and fragment[1:].isdigit():
                    if not 1 <= int(fragment[1:]) <= len(destination.read_text(encoding='utf-8').splitlines()):
                        failures.append(f'Invalid line reference: {relative}: {link}')
    print(json.dumps({'public_files_checked':len(files), 'failures':failures}, indent=2))
    return bool(failures)


if __name__ == '__main__':
    sys.exit(check())
