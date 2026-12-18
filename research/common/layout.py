"""Resolve historical evidence identifiers without changing immutable records.

Active modules use qualified imports. This reader handles original path strings
inside registrations, result records and source fingerprints after relocation.
"""
from pathlib import Path
from functools import lru_cache
import fnmatch
import hashlib
import json
import tarfile

ROOT = Path(__file__).resolve().parents[2]

@lru_cache(maxsize=1)
def catalog():
    return json.loads((ROOT / 'research/evidence/catalog.json').read_text(encoding='utf-8'))

@lru_cache(maxsize=1)
def destinations():
    return {row['path']: row['destination'] for row in catalog()['records']}


def resolve(path):
    path = Path(path)
    absolute = path if path.is_absolute() else Path.cwd() / path
    try:
        rel = absolute.relative_to(ROOT).as_posix()
    except ValueError:
        return path
    return ROOT / destinations()[rel] if rel in destinations() else path


def source_dir(filename):
    rel = Path(filename).resolve().relative_to(ROOT).as_posix()
    original = next((old for old, new in destinations().items() if new == rel), rel)
    return ROOT / Path(original).parent


def glob_paths(path, pattern='*', recursive=False):
    path = Path(path)
    try:
        rel = path.resolve().relative_to(ROOT).as_posix().rstrip('/')
    except ValueError:
        return list(path.rglob(pattern) if recursive else path.glob(pattern))
    prefix = rel + '/'
    rows = [(old[len(prefix):], new) for old, new in destinations().items() if old.startswith(prefix)]
    # Only historical source/evidence directories need a compatibility lookup.
    moved = any(old != new for old, new in destinations().items() if old.startswith(prefix))
    if moved and rows:
        values = []
        for suffix, new in rows:
            if (recursive and (fnmatch.fnmatch(suffix, pattern) or fnmatch.fnmatch(Path(suffix).name, pattern))) or (not recursive and '/' not in suffix and fnmatch.fnmatch(suffix, pattern)):
                values.append(ROOT / new)
        return values
    return list(path.rglob(pattern) if recursive else path.glob(pattern))


@lru_cache(maxsize=1)
def original_sources():
    info = catalog()
    archive = ROOT / 'research/evidence' / info['source_archive']
    raw = archive.read_bytes()
    if hashlib.sha256(raw).hexdigest() != info['source_archive_sha256']:
        raise AssertionError('historical source archive changed')
    with tarfile.open(archive, 'r:gz') as tar:
        return {member.name: tar.extractfile(member).read() for member in tar.getmembers() if member.isfile()}


def original_bytes(relative):
    relative = Path(relative).as_posix()
    if relative.startswith('/') or '..' in Path(relative).parts:
        raise ValueError('historical source identifier must be relative')
    data = original_sources().get(relative)
    return data if data is not None else resolve(ROOT / relative).read_bytes()


def verify():
    """Verify original blobs, relocated evidence, and the live cipher/reference."""
    info = catalog()
    archive = ROOT / 'research/evidence' / info['source_archive']
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == info['source_archive_sha256'], 'historical source archive changed'
    source = original_sources()
    evidence = live = archived = 0
    for row in info['records']:
        old = row['path']
        if row['source_archived']:
            raw = source[old]
            archived += 1
        else:
            raw = resolve(ROOT / old).read_bytes()
            evidence += 1
        assert len(raw) == row['size'] and hashlib.sha256(raw).hexdigest() == row['sha256'], old
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert blob == row['git_blob'], old
        if row['kind'] == 'evidence' or old.startswith(('src/', 'include/')) or old in ('tests/reference.py', 'tests/vectors.json', 'tests/kat_vectors.h'):
            current = resolve(ROOT / old).read_bytes()
            # Text checkouts may use CRLF, but changing logical bytes is rejected.
            assert current == raw or (not old.endswith('.gz') and current.replace(b'\r\n', b'\n') == raw), old
            live += 1
    normative = json.loads((ROOT / 'research/evidence/normative-sections.json').read_text())
    original = source[normative['original_path']].decode('utf-8')
    section = original[original.index(normative['start_heading']):original.index(normative['end_heading'])]
    assert hashlib.sha256(section.encode()).hexdigest() == normative['sha256']
    current_spec = (ROOT / normative['original_path']).read_text(encoding='utf-8')
    assert section in current_spec, 'normative definition/API/KAT sections changed'
    return dict(status='passed',source_commit=info['source_commit'],original_source_blobs=archived,
                immutable_evidence_files=evidence,live_verified_files=live,
                historical_hashes_replaced=False,normative_sections_preserved=True)


if __name__ == '__main__':
    print(json.dumps(verify(), sort_keys=True))


def module_name(name, scope):
    if name.startswith(('research.', 'tests.', 'bench.')):
        return name
    folders = [scope]
    if scope.endswith('/phase3'):
        folders.append('research/phase2')
    folders.extend(('research', 'tests'))
    for folder in folders:
        key = folder + '/' + name.replace('.', '/') + '.py'
        if key in destinations():
            return destinations()[key][:-3].replace('/', '.')
    return name


def command_arg(value):
    if isinstance(value, Path):
        return resolve(value)
    return value

def copy_group(source, destination, **kwargs):
    import shutil
    source, destination = Path(source), Path(destination)
    if source.exists():
        return shutil.copytree(source, destination, **kwargs)
    prefix = source.resolve().relative_to(ROOT).as_posix().rstrip('/') + '/'
    rows = [(old[len(prefix):], new) for old, new in destinations().items() if old.startswith(prefix)]
    if not rows:
        raise FileNotFoundError(source)
    destination.mkdir(parents=True)
    for relative, current in rows:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / current, target)
    return destination


def tool_sources():
    """Current executable sources; excludes immutable result/source archives."""
    paths = [p for p in (ROOT / 'research').rglob('*')
             if p.is_file() and p.suffix in ('.py', '.c', '.h', '.txt')
             and 'results' not in p.relative_to(ROOT).parts]
    paths += list((ROOT / 'cmake').glob('*.cmake'))
    paths += [ROOT / 'CMakeLists.txt', ROOT / 'research/evidence/catalog.json']
    return sorted(set(paths))


def git_state(root):
    """Optional checkout metadata, without borrowing an enclosing repository."""
    import subprocess
    root = Path(root).resolve()
    try:
        lines = subprocess.check_output(
            ['git', '-C', str(root), 'rev-parse', '--show-toplevel', 'HEAD'],
            text=True, stderr=subprocess.DEVNULL).splitlines()
        if len(lines) == 2 and Path(lines[0]).resolve() == root:
            dirty = subprocess.check_output(
                ['git', '-C', str(root), 'status', '--porcelain'],
                text=True, stderr=subprocess.DEVNULL)
            return {'git_head': lines[1], 'worktree_dirty': bool(dirty.strip())}
    except (OSError, subprocess.CalledProcessError):
        pass
    return {'git_head': None, 'worktree_dirty': None}
