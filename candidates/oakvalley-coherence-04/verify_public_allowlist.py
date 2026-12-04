"""Check an explicit UTF-8 source/metadata allowlist before candidate publication.

This checker never uploads files. The allowlist lives outside the staged tree
until final freeze, and only the exact tree reported here may be published.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

MARKERS = ('/*__WORLD_BUNDLE__*/', '/*__SOURCE_QUEST_ENGINE__*/',
           '/*__QUEST_BRIDGE__*/', '/*__WORLD_RUNTIME__*/')
EXTENSIONS = {'.py', '.js', '.cjs', '.json', '.md', '.html'}
PRIVATE_PATTERNS = {
    'embedded_image_payload': re.compile(r'data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=\s]{80,}'),
    'long_encoded_payload': re.compile(r'[A-Za-z0-9+/]{512,}={0,2}'),
    'private_library_link': re.compile(r'https?://chatgpt\.com/library\?'),
    'private_library_identifier': re.compile(r'(?:file-inline-)?libfile_[A-Za-z0-9_-]+'),
    'private_library_resource': re.compile(r'(?:oai-library|library-file|mcp-resource)://'),
    'temporary_asset_url': re.compile(r'https?://[^\s\"\']*(?:blob\.core\.windows\.net|s3\.[^/]+\.amazonaws\.com|oaiusercontent\.com)[^\s\"\']*'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--allowlist', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    data = json.loads(args.allowlist.read_text(encoding='utf-8'))
    allowed = data['files'] if isinstance(data, dict) else data
    if len(allowed) != len(set(allowed)):
        raise AssertionError('The explicit publication allowlist contains duplicates.')
    for name in allowed:
        p = PurePosixPath(name)
        if p.is_absolute() or not p.parts or any(part in ('', '.', '..') for part in p.parts):
            raise AssertionError('Unsafe allowlist path: ' + name)
    actual = sorted(p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() or p.is_symlink())
    errors = [{'path': name, 'reason': 'not_on_explicit_allowlist'} for name in actual if name not in allowed]
    errors += [{'path': name, 'reason': 'missing_allowlisted_file'} for name in allowed if name not in actual]
    rows = []
    for name in actual:
        path = root / name
        if path.is_symlink():
            errors.append({'path': name, 'reason': 'symlink_not_allowed'})
            continue
        if path.suffix not in EXTENSIONS or path.name == 'bundle.json' or '-bundle.json' in path.name:
            errors.append({'path': name, 'reason': 'private_binary_or_bundle_path'})
            continue
        raw = path.read_bytes()
        try:
            content = raw.decode('utf-8')
        except UnicodeDecodeError:
            errors.append({'path': name, 'reason': 'non_utf8_bytes'})
            continue
        if '\x00' in content or raw.startswith((b'\x89PNG', b'PK\x03\x04', b'\xff\xd8\xff', b'RIFF', b'GIF8')):
            errors.append({'path': name, 'reason': 'binary_signature'})
        for reason, pattern in PRIVATE_PATTERNS.items():
            if pattern.search(content):
                errors.append({'path': name, 'reason': reason})
        if path.suffix == '.html':
            if path.name != 'index.template.html' or any(content.count(marker) != 1 for marker in MARKERS):
                errors.append({'path': name, 'reason': 'only_empty_four_marker_html_template_allowed'})
        if path.suffix == '.json':
            try:
                json.loads(content)
            except json.JSONDecodeError:
                errors.append({'path': name, 'reason': 'invalid_json'})
        rows.append({'relativePath': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
    report = {'candidateId': 'WORLD-OAKVALLEY-COHERENCE-04', 'passed': not errors,
              'fileCount': len(rows), 'totalBytes': sum(row['bytes'] for row in rows),
              'explicitAllowlist': True, 'files': rows, 'errors': errors,
              'publicationPerformed': False,
              'scope': 'Local text-only staging inspection; does not approve visuals or perform a Git mutation.'}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('passed', 'fileCount', 'totalBytes', 'errors')}, ensure_ascii=False))
    if errors:
        raise AssertionError('Public staging inspection failed.')


if __name__ == '__main__':
    main()
