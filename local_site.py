#!/usr/bin/env python3
"""Build a local workshop site (release data + the web app) from a Hundekraft source tree, our patches included.

Run in WSL (python3), e.g.:
    python3 local_site.py --root "/mnt/d/src/op-1/my repos/hundekraft-vpitch" --version 3.3.1-vp1 --id vp1 \
        --output sites/3.3.1-vp1 --local-cores sites/3.3.1-local

It is build.py's set-up (the source snapshot as its own pin, no Git checks) followed by release.py's release steps
(release.json, cores.json, base/, variants/), then the published workshop web app (Pages tag) for every file the
release didn't write. --local-cores lists earlier local sites whose cores an OP-1 may run, so the workshop knows them
and updates by patch. Serve the output folder over http://localhost to use it.
"""
import argparse, copy, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument('--root', type=Path, required=True, help='Hundekraft source tree (WSL path)')
p.add_argument('--firmware', type=Path, default=Path('/mnt/c/Users/Jason/Downloads/op1_246.op1'))
p.add_argument('--toolchain', type=Path, default=Path.home() / 'bfin-wrap/bin')
p.add_argument('--version', required=True, help='product version shown by the workshop and on the boot screen')
p.add_argument('--id', required=True, help='short tag hashed into this release id')
p.add_argument('--output', type=Path, required=True)
p.add_argument('--history', type=Path, default=Path('/mnt/d/src/op-1/my repos/op1-workshop'),
               help='the workshop repository with its v3 tags (git fetch upstream --tags)')
p.add_argument('--web-tag', default='v3.3.1', help='published workshop tag the web app comes from')
p.add_argument('--local-cores', type=Path, nargs='*', default=[])
a = p.parse_args()

ROOT = a.root.resolve()
out = a.output.resolve()
if out.exists(): p.error(f'{out} exists; choose a new directory')
os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='safe.directory', GIT_CONFIG_VALUE_0='*')   # /mnt/d checkouts
manifest = json.loads((ROOT / 'PROVENANCE.json').read_text())
changed = [n for n, v in manifest['files'].items()
           if not (ROOT / n).is_file() or hashlib.sha256((ROOT / n).read_bytes()).hexdigest() != v]

# ---- build.py's set-up ----
f = a.firmware.resolve(); compiler = a.toolchain.resolve() / 'bfin-elf-gcc'; binutils = a.toolchain.resolve()
for target, actual in [(ROOT / 'firmware/op1_246.op1', f), (ROOT / 'toolchain/bfin-gcc', compiler.parent.parent),
                       (ROOT / 'toolchain/bfin', binutils.parent)]:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        if target.resolve() != actual.resolve(): p.error(f'{target} already points elsewhere; remove it')
    else: target.symlink_to(actual)
os.environ['OPMOD_DIR'] = str(ROOT / 'opmods')
sys.path[:0] = [str(ROOT / 'tools/firmware'), str(ROOT / 'tools/engines')]
import builder as B, op1r_plugins as P, runtime as R, cores, release as REL
original = f.read_bytes(); R.checked(original, 'c5315218f825f143b415ca554516541898abee843d3a236df0b54c04e1fb13a9', 'Original R246')
B.GCC = P.GCC = compiler; P.BINUTILS = binutils; B.SQLC.GCC = compiler; B.M.BINUTILS = str(binutils)
profile = copy.deepcopy(B.BASES['kennel30-plugins']); profile['source_commit'] = manifest['kennel_commit']
B.set_product_version(a.version)
P.git_head = lambda path: profile['source_commit'] if 'kennel' in str(path) else profile['commit']
P.select(profile)
stock = dict((m.name, d) for m, d in R.unpack(original))
(ROOT / 'ext/kennel/synth_sdk/display/fxgeneric.svg').write_bytes(stock['content/display/iter.svg'])
generated = ROOT / 'build/generated'
if generated.exists(): p.error(f'{generated} exists; remove it before a fresh build')
P.make_base(generated, f)

# the release identity: the snapshot's, re-hashed with our tag and the changed files, so each local core is its own
rel = json.loads((ROOT / 'expected.json').read_text())['release']
h = hashlib.sha256((rel['id'] + a.id).encode())
for n in sorted(changed):
    h.update(n.encode()); h.update((ROOT / n).read_bytes() if (ROOT / n).is_file() else b'')
rel = dict(rel, id=h.hexdigest()[:16], product=dict(R.PRODUCT))


class SnapshotBuilder(B.Builder):
    def __init__(self):
        self.profile = profile; self.catalog = copy.deepcopy(B.CATALOG); self.catalog['base'] = 'kennel30-plugins'
        for v in self.catalog['utilities']:
            text = v.pop('kennel_description', None)
            if text: v['description'] = text
        self.upstream = ROOT / profile['directory']; self.generated = generated; self.base_dir = generated / 'patcher/data'
        self.kennel_choices()
        self.base = json.loads((self.base_dir / 'manifest.json').read_text()); self.op1 = original
        self.original = R.unpack(original)
        self.members = R.apply_manifest(self.original, self.base, lambda n: (self.base_dir / n).read_bytes())
        self.release = rel
        sys.path.insert(0, str(self.upstream)); self.diff = B.module('op1r_diff', self.upstream / 'build_patch.py')


# ---- release.py's steps ----
# The snapshot leaves out op1r's README.md and docs/images (web pages only); prepare() copies them, the web app step
# below brings the published copies (OP1R-README.md, op1r-images/). Skip a copy whose source isn't there.
_copy2, _copytree = shutil.copy2, shutil.copytree
class _Sh:
    def __getattr__(self, n): return getattr(shutil, n)
    def copy2(self, src, dst, **k): return _copy2(src, dst, **k) if Path(src).exists() else None
    def copytree(self, src, dst, **k): return _copytree(src, dst, **k) if Path(src).exists() else None
B.shutil = _Sh()
builder = SnapshotBuilder()
configs = list(REL.bundle_configs(builder.catalog))
folded = {}
for config in configs:
    variant = R.variant_config(R.normalize(config, builder.catalog), builder.catalog)
    folded.setdefault(R.config_id(variant, builder.catalog), variant)
configs = list(folded.values())
out.mkdir(parents=True)
index = builder.prepare(out, configs)
index['plugin_metadata'] = REL.release_plugin_metadata(builder)
if builder.arena_terms(): index['plugin_arena'] = builder.arena_terms()
index['package'] = REL.package_terms(builder, configs)
elf = generated / 'synth_sdk/build/synth.elf'
index['core'] = REL.core_identity(elf)
for entry in index['variants'].values(): entry['core'] = REL.core_identity(elf)
km = ROOT / profile['source'] / 'synth_sdk/kn_mem.py'
if km.exists(): index['plugin_max'] = B.module('kennel_mem', km).FILE_MAX
B.json_write(out / 'release.json', index)
rows = ROOT / profile['source'] / 'synth_sdk/core_rows.json'
(out / 'cores.json').write_text(json.dumps(cores.build(original, out, a.history.resolve(),
                                                       json.loads(rows.read_text()) if rows.exists() else None,
                                                       [x.resolve() for x in a.local_cores]),
                                           separators=(',', ':')) + '\n')
for version, variant, target, why in cores.gate(json.loads((out / 'cores.json').read_text()),
                                                lambda q: (out / q).read_bytes(), index.get('plugin_max')):
    print(f'note: {version} ({variant}) -> {target} needs op1_246.op1 in the browser: {why}')
index['cores_sha256'] = R.sha256((out / 'cores.json').read_bytes())
B.json_write(out / 'release.json', index)

# ---- the web app: the published tag's files the release didn't write ----
listing = subprocess.run(['git', '-C', str(a.history), 'ls-tree', '-r', '--name-only', a.web_tag],
                         capture_output=True, text=True, check=True).stdout.split()
written = {q.relative_to(out).parts[0] for q in out.iterdir()}
for name in listing:
    if name.split('/')[0] in written: continue
    dst = out / name; dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(subprocess.run(['git', '-C', str(a.history), 'show', f'{a.web_tag}:{name}'],
                                   capture_output=True, check=True).stdout)
# ---- our changes to the web app: web-patches/*.patch, in name order (README "Web app patches"). A patch that no
# longer applies (a new --web-tag changed those lines) stops the build: update the patch, don't drop it silently ----
for patch in sorted((Path(__file__).resolve().parent / 'web-patches').glob('*.patch')):
    # patch, not git apply: sites/ is inside this repository, where git apply skips paths outside the current folder
    subprocess.run(['patch', '-p1', '--forward', '--batch', '--no-backup-if-mismatch', '-i', str(patch)], cwd=out, check=True)
    print('web patch applied:', patch.name)
shutil.rmtree(generated)
print(json.dumps({'site': str(out), 'release': rel['id'], 'version': a.version, 'changed': changed,
                  'cores': [r['version'] for r in json.loads((out / 'cores.json').read_text())['releases']]}, indent=1))
