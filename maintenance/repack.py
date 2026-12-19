"""Refresh the documented files in an existing release archive and compare all member bytes."""
import copy
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import zipfile

plan = json.loads(Path('maintenance/package-plan.json').read_text())
project = plan['repository'].split('/')[-1]
source = Path('source')
out = Path('release-files')
out.mkdir(exist_ok=True)
original = Path('released')
original.mkdir(exist_ok=True)
files = {
    'AnaChroma': ['README.md', 'README_DE.md', 'docs/PRESET_EDITOR.md', 'AGENTS.md'],
    'DepthTricia': ['DEVELOPMENT.md', 'src/depthtricia/stereo_backend.py', 'AGENTS.md'],
    'Wigglinde': ['docs/DEVELOPMENT.md', 'docs/IGEV_MODEL_STUDY.md', 'docs/IGEV_REVIEW.md', 'AGENTS.md'],
}[project]
def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()

def content_map(names):
    root = project + '/'
    roots = {p.split('/')[0] for p in names if '/' in p and not p.startswith('__MACOSX/')}
    assert roots == {project}, roots
    source_roots = {p.split('/')[1] for p in names if p.startswith(root) and p.split('/')[1].lower()=='source'}
    assert len(source_roots)==1,source_roots
    prefix = root + source_roots.pop() + '/'
    changes = {prefix+p:(source/p).read_bytes() for p in files}
    for p in files:
        if root+p in names and p!='AGENTS.md':
            changes[root+p]=(source/p).read_bytes()
    if project=='AnaChroma':
        assert all(root+p in changes for p in ['README.md','README_DE.md'])
    # Some earlier packages carry the release notes under the original filename.
    notes = 'docs/releases/'+plan['tag'][1:]+'.md'
    for k in (prefix+notes,root+notes,root+'CHANGELOG.md'):
        if k in names:
            changes[k]=(source/notes).read_bytes()
    return changes

def tar_manifest(archive):
    with tarfile.open(archive, 'r:gz') as t:
        return {m.name:(m.type,m.mode,m.linkname,digest(t.extractfile(m)) if m.isfile() else None) for m in t}

def zip_manifest(archive):
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist()) == len(set(z.namelist()))
        def record(i):
            with z.open(i) as stream:
                return i.external_attr,digest(stream)
        return {i.filename:record(i) for i in z.infolist()}

def patch(before, after):
    iszip=before.suffix=='.zip'
    manifest=zip_manifest if iszip else tar_manifest
    old=manifest(before)
    changes=content_map(old)
    if iszip:
        with zipfile.ZipFile(before) as inp, zipfile.ZipFile(after,'w',compression=zipfile.ZIP_DEFLATED) as result:
            result.comment=inp.comment
            for i in inp.infolist():
                with result.open(copy.copy(i),'w',force_zip64=i.file_size>=2**31) as dest:
                    if i.filename in changes:
                        dest.write(changes[i.filename])
                    else:
                        with inp.open(i) as src:
                            shutil.copyfileobj(src,dest,2**20)
            for name in sorted(changes.keys()-old.keys()):
                result.writestr(name,changes[name])
    else:
        with tarfile.open(before,'r:gz') as inp, tarfile.open(after,'w:gz',compresslevel=6) as result:
            for i in inp:
                if i.name in changes:
                    assert i.isfile()
                    item=copy.copy(i)
                    item.size=len(changes[i.name])
                    result.addfile(item,io.BytesIO(changes[i.name]))
                else:
                    result.addfile(i,inp.extractfile(i) if i.isfile() else None)
            for name in sorted(changes.keys()-old.keys()):
                item=tarfile.TarInfo(name)
                item.size=len(changes[name])
                result.addfile(item,io.BytesIO(changes[name]))
    new=manifest(after)
    assert new.keys()==(old.keys()|changes.keys())
    for name in new:
        if name in changes:
            assert new[name][-1]==hashlib.sha256(changes[name]).hexdigest()
            if name in old:
                assert old[name][:-1]==new[name][:-1]
        else:
            assert old[name]==new[name],name
    print(after.name,len(new),'verified archive members;',sum(old.get(k)!=new[k] for k in changes),'updated',flush=True)

for name in plan['replace']:
    if name==plan.get('checksums'):
        continue
    subprocess.run(['gh','release','download',plan['tag'],'--repo',plan['repository'],'--pattern',name,'--dir',str(original)],check=True)
    with (original/name).open('rb') as f:
        assert 'sha256:'+digest(f)==plan['assets'][name],name
    patch(original/name,out/name)
    (original/name).unlink()
