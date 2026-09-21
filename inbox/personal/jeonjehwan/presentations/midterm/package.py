"""Create a portable presentation ZIP; Python 3 is still required to serve it."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


FILES = (
    'index.html', 'style.css', 'app.js', 'start.sh', 'start.bat',
    'README.md', 'requirements.md', 'sources.json', 'package.py',
    'assets/scenario-concept-v0.webp',
    'assets/system-architecture-navy-clean.png', 'review-checkpoints.md',
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New ZIP path outside this presentation folder')
    args = parser.parse_args()
    source = Path(__file__).resolve().parent
    output = args.output.expanduser().resolve()
    if output == source or source in output.parents:
        parser.error('Write the ZIP outside the presentation source folder.')
    contents = [(name, (source / name).read_bytes()) for name in FILES]
    with ZipFile(output, 'x', compression=ZIP_DEFLATED) as archive:
        for name, data in contents:
            info = ZipInfo('midterm/' + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100755 if name == 'start.sh' else 0o100644) << 16
            archive.writestr(info, data)
    print(f'Created {output} ({len(contents)} files). Extract and run midterm/start.sh or start.bat.')


if __name__ == '__main__':
    main()
