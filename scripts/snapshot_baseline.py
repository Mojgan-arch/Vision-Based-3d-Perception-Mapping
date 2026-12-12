"""Record an immutable baseline inventory before running a new comparison experiment."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.common import inventory, read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--logs', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    baseline = args.baseline.resolve()
    logs = args.logs.resolve()
    output = args.out.resolve()
    for protected in (baseline, logs):
        if output == protected or protected in output.parents:
            raise ValueError('Snapshot must be outside baseline and log directories')
    if not logs.is_dir():
        raise ValueError('Baseline logs directory is missing')
    state = read_json(baseline / 'state.json')
    for stage, record in state['stages'].items():
        if record['status'] != 'complete' or inventory(baseline / stage) != record['artifacts']:
            raise ValueError(f'Baseline stage is incomplete or modified: {stage}')
    result = {'root': str(baseline), 'files': inventory(baseline), 'logs': inventory(logs)}
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents replacing a historical preservation manifest.
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
    print(f'Created baseline preservation snapshot: {output}')


if __name__ == '__main__':
    main()
