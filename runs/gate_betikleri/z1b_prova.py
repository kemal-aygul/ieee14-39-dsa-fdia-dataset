"""Z1B_KOSU_EKI adım 7 provası (gate R-5): özet + kilit + doğrulama, gerçek on_kayit'a yazmadan.

Kullanım: python runs/gate_betikleri/z1b_prova.py --system ieee14|ieee39 --scratch <henüz var olmayan, depo dışı scratch klasörü> --gate G --decisions D [--open-item O]...

Gerçek depodan scratch köke yalnız Z1b araçlarının okuduğu dosyalar aynı göreli yollarla kopyalanır; özet yazıcısı, kilit yazıcısı
(--dry, sonra gerçek) ve doğrulayıcı --root <scratch kök> ile koşulur. Gerçek depoya hiçbir şey yazılmaz. Çıkış 0 = prova geçti.
Doğrulayıcı on_kayit'ta bulduğu HER Z1b kilidini tam doğrular; bu yüzden _ek_Z1b kilidi zaten yazılmış sistemlerin (IEEE39 provasında IEEE14)
dosyaları da kopyalanır. Scratch başka bir sürücüde olabilir (os.path.commonpath sürücüler arası ValueError verir; kullanılmaz).
"""
import argparse, os, re, shutil, subprocess, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
COMMON = ['generator', 'on_kayit', 'plan_taslak/ZENGINLESTIRME_PLANI_Z1.md', 'runs/strata_codetest_4210c0f1']
PER = {
    'ieee14': ['runs/ieee14_strata_v1', 'runs/full_v1/points.json', 'runs/full_v1_ext_1342feda/points.json',
               'runs/static_b_0411896d/constants.json', 'runs/static_b_0411896d/manifest.json', 'runs/static_a_0411896d/manifest.json'],
    'ieee39': ['runs/ieee39_strata_v1', 'runs/ieee39_full_v1/points.json', 'runs/ieee39_full_v1_ext_297bb456/points.json',
               'runs/ieee39_static_b_88d748d4/constants.json', 'runs/ieee39_static_b_88d748d4/manifest.json',
               'runs/ieee39_static_a_88d748d4/manifest.json'],
}


def inside(child, parent):
    c = os.path.normcase(os.path.realpath(child)); p = os.path.normcase(os.path.realpath(parent))
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)


def has_z1b_lock(system):
    pat = re.compile(r'^analiz_kumesi_kilidi_%s_ek_Z1b(_[0-9a-f]{8})?\.json$' % system)
    return any(pat.match(f) for f in os.listdir(os.path.join(REPO, 'on_kayit')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--system', required=True, choices=sorted(PER)); ap.add_argument('--scratch', required=True)
    ap.add_argument('--gate', required=True); ap.add_argument('--decisions', required=True); ap.add_argument('--open-item', action='append', default=[])
    a = ap.parse_args()
    root = os.path.abspath(a.scratch)
    if inside(root, REPO) or inside(REPO, root):
        sys.exit('scratch depo içinde (ya da depo scratch içinde) olamaz')
    if os.path.exists(root):
        sys.exit(f'scratch zaten var: {root}')
    systems = [a.system] + [s for s in sorted(PER) if s != a.system and has_z1b_lock(s)]
    print('kopyalanan sistemler:', ', '.join(systems))
    for rel in COMMON + [r for s in systems for r in PER[s]]:
        src, dst = os.path.join(REPO, rel), os.path.join(root, rel)
        if not os.path.exists(src):
            sys.exit(f'kaynak yok: {rel}')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
    py = sys.executable
    d = f'runs/{a.system}_strata_v1'
    lock = ['--package', 'Z1b', '--system', a.system, '--dir', os.path.join(root, d), '--card', 'on_kayit/Z1B_KOSU_EKI.md',
            '--gate', a.gate, '--decisions', a.decisions, '--root', root]
    for o in a.open_item:
        lock += ['--open-item', o]
    steps = [
        ('ozet', [py, os.path.join(root, 'generator/write_strata_summary.py'), '--system', a.system, '--dir', os.path.join(root, d),
                  '--annex', 'on_kayit/Z1B_KOSU_EKI.md', '--root', root]),
        ('kilit --dry', [py, os.path.join(root, 'generator/write_lock_z1.py')] + lock + ['--dry']),
        ('kilit', [py, os.path.join(root, 'generator/write_lock_z1.py')] + lock),
        ('dogrulama', [py, os.path.join(root, 'generator/verify_lock_z1.py'), '--root', root, '--package', 'Z1b',
                       '--require', ','.join(f'Z1b:{s}' for s in systems)]),
    ]
    for name, cmd in steps:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding='utf-8', errors='backslashreplace')
        print(f'== {name}: çıkış {r.returncode}'); print((r.stdout or '')[-1500:]); print((r.stderr or '')[-1500:])
        if r.returncode != 0:
            print('PROVA KALDI'); sys.exit(1)
    print('PROVA GECTI')


if __name__ == '__main__':
    main()
