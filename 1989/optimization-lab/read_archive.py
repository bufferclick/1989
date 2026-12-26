"""Read a selected Stats archive without extracting APKs, screenshots or executing anything in it."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile

from report import compare

TAKES = ('A1', 'B1', 'B2', 'A2')


def read_archive(selection, path):
    artifact = selection['artifact']
    if not 0 < path.stat().st_size == artifact['size_in_bytes'] <= 128 << 20:
        raise ValueError('Unexpected measurements archive size')
    with path.open('rb') as source:
        if 'sha256:' + file_digest(source, 'sha256').hexdigest() != artifact['digest']:
            raise ValueError('Measurements archive differs from the selected run')
    with ZipFile(path) as archive:
        def read(name):
            hits = [e for e in archive.infolist() if e.filename == name]
            if len(hits) != 1 or not 0 < hits[0].file_size <= 256 * 1024:
                raise ValueError('Missing, ambiguous or oversized trace member: ' + name)
            return json.loads(archive.read(hits[0]))
        record = read('benchmark.json')
        if (record != selection['test'] or record['source'] != selection['source'] or
                record['run'] != selection['run']):
            raise ValueError('Archive is not the selected device observation')
        traces = {take: read(take + '-timestamps.json') for take in TAKES}
    return compare(record, traces), traces


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--traces', action='store_true', help='Also print the four verified numeric series')
    args = parser.parse_args()
    table, data = read_archive(json.loads(args.receipt.read_bytes()), args.archive)
    print(table)
    if args.traces:
        for take, stamps in data.items():
            print('::notice title=Frame timestamps ' + take + '::' + json.dumps(stamps, separators=(',', ':')))
