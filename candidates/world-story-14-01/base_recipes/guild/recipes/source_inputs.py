"""Resolve and verify private original sheets without renaming source ZIPs.

Only known archive members are extracted. No downloads, image generation,
substitution, or edits to the user's ZIP archives are performed.
"""
from pathlib import Path
import hashlib
import os
import zipfile

PACKS = {
    'A02': {
        'archive_sha256': '844756ba8c456caa4d3fe3e4431768771021b053ad21424720d723323c570b59',
        'members': {
            'Textures/TX Village Props.png': 'e6e0ffebc06db80292da91387ea369507426043fbaaf027b32cbc53d3f7064ec',
        },
    },
    'A04': {
        'archive_sha256': 'd704da1ace748ae5d6dd26a2e821e88ab0b3192b456e708f2140645f1660d36b',
        'members': {
            'Pixel Crawler - Free Pack/Environment/Structures/Buildings/Roofs.png': '2e1ab98c501a4d711ae998933d05f586f72444abb790377cab7d268caea63b07',
            'Pixel Crawler - Free Pack/Environment/Structures/Buildings/Walls.png': 'e4af432e12f09226b8acaaa3f5b0230790a2f6c156a598c03b157a8f5d92b1a9',
            'Pixel Crawler - Free Pack/Environment/Structures/Buildings/Props.png': 'd8dacb0e07d83f74ae4ccbcc70f7a61aad57042ffa17fde55df8d3a2f5dc0e2a',
            'Pixel Crawler - Free Pack/Environment/Structures/Buildings/Shadows.png': '38fc6615b67e85ea167c3375ee84bb7559a091a37f307f0e191dd7670ee033c0',
            'Pixel Crawler - Free Pack/Environment/Props/Static/Vegetation.png': '44259a988c5f5b83ca0f15fb980a30d2f44e50e86f486df0b8ae6e68ed8bb65b',
        },
    },
}


def workspace_root(script_file):
    """Use the explicit task workspace or the parent of building_work/."""
    configured = os.environ.get('GUILD_ESTATE_WORKSPACE')
    return (Path(configured).expanduser() if configured else Path(script_file).resolve().parents[1]).resolve()


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def prepare_sources(workspace, packs=('A02', 'A04')):
    """Verify cached sheets, or extract exact members from SHA-matched ZIPs.

    Existing verified sheets require no archive read or filesystem mutation.
    Unknown/missing sources fail explicitly; there is no substitute-asset path.
    """
    workspace = Path(workspace).resolve()
    work = workspace / 'building_work'
    archive_dir = workspace / 'project' / 'local-only'
    archive_index = None
    for pack in packs:
        spec = PACKS[pack]
        expected = spec['members']
        if all((work / pack / name).is_file() and sha256(work / pack / name) == digest
               for name, digest in expected.items()):
            continue
        if archive_index is None:
            archive_index = {}
            if archive_dir.is_dir():
                for path in sorted(archive_dir.glob('*.zip')):
                    archive_index.setdefault(sha256(path), path)
        archive = archive_index.get(spec['archive_sha256'])
        if archive is None:
            raise FileNotFoundError(
                f'{pack}: verified source sheets unavailable. Place the original, unchanged ZIP '
                f'in {archive_dir}; required archive SHA-256: {spec["archive_sha256"]}. '
                'Do not rename or alter original ZIP contents; the filename itself is not used for matching.'
            )
        verified_members = {}
        with zipfile.ZipFile(archive) as bundle:
            for name, digest in expected.items():
                data = bundle.read(name)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise ValueError(f'{pack}: source member hash mismatch: {name}')
                verified_members[name] = data
        pack_root = (work / pack).resolve()
        for name, data in verified_members.items():
            destination = (pack_root / name).resolve()
            if not destination.is_relative_to(pack_root):
                raise ValueError(f'Unsafe archive member: {name}')
            if destination.is_file() and destination.read_bytes() == data:
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_name(destination.name + '.verified-part')
            temporary.write_bytes(data)
            temporary.replace(destination)
    return work


if __name__ == '__main__':
    root = workspace_root(__file__)
    prepare_sources(root)
    print(f'Verified A02/A04 original sheets under {root / "building_work"}; no candidate artwork regenerated.')
