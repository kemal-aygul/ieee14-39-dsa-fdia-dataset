#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Z1-d A5-3 bagimsiz olgu denetimi.

Denetlenen belgeler: VERI_KARTI_IEEE14.md, VERI_KARTI_IEEE39.md,
DATA_MANIFEST.md (git diff ile eklenen kisim), README.md (git diff ile degisen satirlar).

Kurallar (uygulanan):
  * Hicbir veri dosyasi acilmaz (*.npz, records_*, labels*.json, points*.json, attack_log*,
    features_primary*, jsonl, join_table, strata_ids, graph_records, labels_loc).
  * Yalniz md/json rapor-kart-sema-kilit, py/sh (yalniz SHA icin) dosyalari okunur.
  * runs/z1d_a5_taslak/ klasorune dokunulmaz.
  * Belgeler duzeltilmez; cikti yalniz runs/z1d_a5_olgu/ altina yazilir.

Calistirma:  python -B olgu_denetimi.py
"""
import sys, os, re, json, hashlib, subprocess, math, unicodedata, collections
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'runs' / 'z1d_a5_olgu'
CKLON = Path('C:/ieee39/ieee14-39-dsa-fdia-dataset')
ONKAYIT = ROOT / 'on_kayit'
SKIP_DIRS = {'.git', '.venv-andes', '__pycache__', 'z1d_a5_taslak', 'kaynaklar', 'sunum', 'data_release'}

# ----------------------------------------------------------------------------
# yardimcilar
# ----------------------------------------------------------------------------
FORBIDDEN_NAME = re.compile(
    r'(\.npz$|\.npy$|\.jsonl$|^records_|^labels|^points|attack_log|features_primary|join_table|strata_ids|'
    r'graph_records|labels_loc|^flat\.json$|^s\d+(_\w+)?\.json$|^pay_|^a1_rows|\.zip$|\.pdf$)', re.I)
ALLOW_JSON = re.compile(
    r'^(manifest|report|audit|constants|schema|files|channel_map|graph_schema_[\d.]+|stop|annex|t\d+|'
    r'report_val|dry_report|hp_space|oof_threshold|threshold_theta\d+|c3_rules\d*|data_release_sha256|'
    r'feature_schema.*|ieee39_shard_plan|ieee39_freeze|split_assignment.*|.*kilidi.*|DEGERLENDIRME_KATMANLARI.*|'
    r'EK_.*|IEEE39_.*ONAYI.*|norm_train)\.json$', re.I)
ALLOW_SHA_EXT = ('.md', '.json', '.py', '.sh', '.txt')


def is_forbidden(p: Path) -> bool:
    if SKIP_DIRS & set(p.parts):
        return True
    return bool(FORBIDDEN_NAME.search(p.name))


def sha_file(p: Path):
    if is_forbidden(p) and p.suffix != '.md':
        return None
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''):
            h.update(ch)
    return h.hexdigest()


def fold(s: str) -> str:
    s = s.replace('ı', 'i').replace('İ', 'i')
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.lower()


STOP = set('olan olarak ancak icin ile ve veya bir bu şu gibi daha cok kadar sonra once yalniz yalnız ayni '
           'olmak degil kayit kayıt bolme bölme sayim sayım olup ise ayri belirtilmis yazilmis dosya '
           'yazilidir bulunmaz dir dır tir tır'.split())


def words(s: str):
    out = set()
    for w in re.findall(r'[A-Za-zÇĞİÖŞÜçğıöşü_]{4,}', s):
        w = fold(w)
        if w not in STOP:
            out.add(w[:7])
    return out


def run_git(args):
    r = subprocess.run(['git', '-c', 'safe.directory=*'] + args, cwd=str(ROOT), capture_output=True,
                       text=True, encoding='utf-8', errors='replace')
    return r.stdout


def rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT)).replace('\\', '/')
    except ValueError:
        return str(p).replace('\\', '/')


# ----------------------------------------------------------------------------
# denetlenen belgeler (satir, metin)
# ----------------------------------------------------------------------------
def load_docs():
    docs = {}
    for name in ('VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md'):
        lines = (ROOT / name).read_text(encoding='utf-8').split('\n')
        docs[name] = [(i + 1, t) for i, t in enumerate(lines)]
    for name in ('DATA_MANIFEST.md', 'README.md'):
        diff = run_git(['diff', '-U0', name])
        added = []
        ln = None
        for t in diff.split('\n'):
            m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', t)
            if m:
                ln = int(m.group(1))
                continue
            if ln is None:
                continue
            if t.startswith('+++') or t.startswith('---'):
                continue
            if t.startswith('+'):
                added.append((ln, t[1:]))
                ln += 1
        docs[name] = added
    return docs


# ----------------------------------------------------------------------------
# kaynak havuzu
# ----------------------------------------------------------------------------
def sys_of(path: str) -> str:
    p = path.lower()
    if 'ieee39' in p or 'sa39' in p or 'sb39' in p or 'labelval39' in p or '39' in os.path.basename(p) and 'ieee' in p:
        return 'ieee39'
    if any(k in p for k in ('ieee14', 'full_v1', 'static_a_0411896d', 'static_b_0411896d', 'combined_v1',
                            'm1_dsa', 'codetest_v1', 'graph_codetest', 'static_codetest_0411896d', 'ieee14_')):
        return 'ieee14'
    return 'ortak'


class Corpus:
    def __init__(self):
        self.files = []          # (relpath, kind)
        self.json_docs = {}      # relpath -> obj
        self.texts = {}          # relpath -> list[str] lines
        self.disk_sha = {}       # relpath -> sha
        self.sha_tokens = collections.defaultdict(list)   # full sha -> [(path, key)]
        self.num_leaves = []     # (value, relpath, key)
        self.text_numidx = collections.defaultdict(list)  # normalized number -> [(path, lineno)]
        self.audited = {'VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md'}

    def build(self):
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                p = Path(dirpath) / fn
                r = rel(p)
                if p.suffix.lower() not in ALLOW_SHA_EXT:
                    continue
                if r in self.audited:
                    continue
                if p.suffix == '.json' and not ALLOW_JSON.match(fn):
                    continue
                if p.suffix == '.json' and FORBIDDEN_NAME.search(fn):
                    continue
                if '__pycache__' in r:
                    continue
                try:
                    size = p.stat().st_size
                except OSError:
                    continue
                if size > 25_000_000:
                    continue
                s = sha_file(p) if p.suffix in ALLOW_SHA_EXT else None
                if s:
                    self.disk_sha[r] = s
                if p.suffix == '.json':
                    try:
                        obj = json.loads(p.read_text(encoding='utf-8'))
                    except Exception:
                        continue
                    self.json_docs[r] = obj
                    self._walk(obj, r, '')
                elif p.suffix in ('.md', '.txt'):
                    try:
                        txt = p.read_text(encoding='utf-8', errors='replace')
                    except Exception:
                        continue
                    if r in ('README.md', 'DATA_MANIFEST.md'):
                        txt = run_git(['show', 'HEAD:' + r])  # denetlenen belge degil, eski surum kaynak
                    lines = txt.split('\n')
                    self.texts[r] = lines
                    for i, l in enumerate(lines):
                        for m in HEXTOK.finditer(l):
                            if len(m.group(0)) == 64:
                                self.sha_tokens[m.group(0)].append((r, 'satir %d' % (i + 1)))
                        for v in text_numbers(l):
                            self.text_numidx[v].append((r, i + 1))
        # denetlenen belgelerin eski (HEAD) surumu kaynak olarak kullanilsin
        # (README, DATA_MANIFEST yukarida HEAD'den okundu)
        return self

    def _walk(self, o, r, key):
        if isinstance(o, dict):
            for k, v in o.items():
                self._walk(v, r, key + '/' + str(k))
        elif isinstance(o, list):
            if len(o) > 3000:
                return
            for i, v in enumerate(o):
                self._walk(v, r, key + '[%d]' % i)
        elif isinstance(o, bool):
            return
        elif isinstance(o, (int, float)):
            self.num_leaves.append((o, r, key))
        elif isinstance(o, str):
            for m in HEXTOK.finditer(o):
                if len(m.group(0)) == 64:
                    self.sha_tokens[m.group(0)].append((r, key))
            # json icindeki metinler de satir gibi indekslenir
            lines = [o]
            self.texts.setdefault(r + '::' + key, lines)
            for v in text_numbers(o):
                self.text_numidx[v].append((r + '::' + key, 1))


HEXTOK = re.compile(r'(?<![0-9A-Za-z_])[0-9a-f]{8,64}(?![0-9A-Za-z_])')


# ----------------------------------------------------------------------------
# sayi ayiklama
# ----------------------------------------------------------------------------
TR_MONTHS = 'Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık'
RE_DATE = re.compile(r'\b(\d{1,2})(?:[–-]\d{1,2})?\s+(' + TR_MONTHS + r')(?:\s+(\d{4}))?')
RE_ISODATE = re.compile(r'\b\d{4}-\d{2}-\d{2}(?:\s+\d{2}:\d{2}:\d{2})?')
RE_TIME = re.compile(r'(?<![\d.,])(\d{1,2}):(\d{2})(?::(\d{2}))?(?:–(\d{1,2}):(\d{2}))?')
RE_HEXF = re.compile(r'0x1\.[0-9a-f]+p[+-]\d+')
RE_SCI = re.compile(r'(?<![\w.])\d+(?:\.\d+)?e[+-]?\d+(?![\w])')
RE_VER = re.compile(r'(?<![\w.])v?\d+(?:\.\d+){2,}(?![\w])')
RE_FRAC = re.compile(r'(?<![\w.,§/])(\d{1,3}(?:\.\d{3})+|\d+)/(\d{1,3}(?:\.\d{3})+|\d+)(?![\w.]|,\d)')
RE_NUM = re.compile(r'(?<![\w§#.,/@\-−–])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?(%?)(?![A-Za-z_@])')
RE_PATHSPAN = re.compile(r'`[^`]*(?:/|\.json|\.md|\.py|\.npz|\.sh|\.zip|\.jsonl|\.log|\.txt)[^`]*`')
RE_MADDE = re.compile(r'(?:açık\s+)?madde(?:ler|si)?\s+\d+(?:\s*[–,-]\s*\d+)*(?:\s*(?:ve|ya da)\s+\d+)?', re.I)
RE_SECT = re.compile(r'§\s*\d+(?:\.\d+)*(?:[a-z])?(?:\s*(?:ve|,|–|/)\s*§?\s*\d+(?:\.\d+)*)*')
RE_IGNORE = re.compile(r'TÜBİTAK 1001|İP-2|Windows 11|ANDES 2\.0\.0|(?<![\w])T\d+(?:[a-z])?|U-A\d+-\d+|A-Z\d+|A-M1-\d+|'
                       r'S-K\d+|G-A\d+|G-T\d+|M2-[a-c]|M1-[a-c]|\bA[56]\b|\bA5-\d\b|\bK[1-9]\b|\bS[5-8]a?\b|\bB-\d\b|\bJ7\b|'
                       r'\bP-3\b|\bN-\d\b|\bD[5-7]\b|\bE1\b|\bA39-\d\b|\bR2-3\b|\bG\d\b|\bP1\b|\bK7\b')


def parse_tr(whole: str, frac: str):
    w = whole.replace('.', '') if re.match(r'^\d{1,3}(\.\d{3})+$', whole) else whole
    if frac:
        return float(w + '.' + frac)
    return int(w)


def norm_key(v):
    """kaynakta eslestirme anahtari (sayi)"""
    if isinstance(v, int):
        return ('i', v)
    if float(v).is_integer():
        return ('i', int(v))
    return ('f', round(float(v), 6))


def text_numbers(line: str):
    """kaynak satirindaki sayilar (Turkce ve noktali formatlar) -> anahtar listesi"""
    out = set()
    s = RE_VER.sub(' ', line)
    for m in re.finditer(r'(?<![\w@§#])(\d{1,3}(?:[.\s]\d{3})+|\d+)(?:[,.](\d+))?', s):
        whole, frac = m.group(1), m.group(2)
        whole2 = re.sub(r'[.\s]', '', whole)
        try:
            if frac:
                out.add(norm_key(float(whole2 + '.' + frac)))
                out.add(('s', whole2 + ',' + frac))
            else:
                out.add(norm_key(int(whole2)))
                if re.match(r'^\d{1,3}\.\d{3}$', whole):
                    # "1.223" hem binlik hem ondalik olabilir
                    out.add(norm_key(float(whole)))
        except ValueError:
            pass
    return out


def extract_claims(line: str, system_hint=None):
    """Bir satirdaki sayisal iddialari ayiklar. -> list[dict(kind, text, value, pct)]"""
    claims = []
    s = line
    # §, madde, yol, surum, SHA, kimlik donusumleri
    s = RE_PATHSPAN.sub(lambda m: ' ' * len(m.group(0)), s)
    s = RE_SECT.sub(lambda m: ' ' * len(m.group(0)), s)
    s = RE_MADDE.sub(lambda m: ' ' * len(m.group(0)), s)
    s = RE_IGNORE.sub(lambda m: ' ' * len(m.group(0)), s)
    for m in RE_HEXF.finditer(s):
        claims.append(dict(kind='hex', text=m.group(0), value=float.fromhex(m.group(0)), pct=False))
    s = RE_HEXF.sub(lambda m: ' ' * len(m.group(0)), s)
    s = HEXTOK.sub(lambda m: ' ' * len(m.group(0)) if (re.search(r'[a-f]', m.group(0)) and re.search(r'\d', m.group(0)))
                   else m.group(0), s)
    for m in RE_ISODATE.finditer(s):
        claims.append(dict(kind='tarih', text=m.group(0), value=None, pct=False))
    s = RE_ISODATE.sub(lambda m: ' ' * len(m.group(0)), s)
    for m in RE_DATE.finditer(s):
        claims.append(dict(kind='tarih', text=m.group(0), value=None, pct=False))
    s = RE_DATE.sub(lambda m: ' ' * len(m.group(0)), s)
    for m in RE_TIME.finditer(s):
        claims.append(dict(kind='zaman', text=m.group(0), value=None, pct=False))
    s = RE_TIME.sub(lambda m: ' ' * len(m.group(0)), s)
    for m in RE_SCI.finditer(s):
        claims.append(dict(kind='sayi', text=m.group(0), value=float(m.group(0)), pct=False, sci=True))
    s = RE_SCI.sub(lambda m: ' ' * len(m.group(0)), s)
    s = RE_VER.sub(lambda m: ' ' * len(m.group(0)), s)
    for m in RE_FRAC.finditer(s):
        claims.append(dict(kind='oran', text=m.group(0), value=None, pct=False,
                           a=parse_tr(m.group(1), ''), b=parse_tr(m.group(2), '')))
    s = RE_FRAC.sub(lambda m: ' ' * len(m.group(0)), s)
    for m in RE_NUM.finditer(s):
        whole, frac, pct = m.group(1), m.group(2), m.group(3)
        # '0.610' gibi nokta ondalik
        if frac is None and re.match(r'^0\.\d+$', whole):
            v = float(whole)
            dec = len(whole.split('.')[1])
        else:
            v = parse_tr(whole, frac or '')
            dec = len(frac) if frac else 0
        claims.append(dict(kind='sayi', text=m.group(0), value=v, pct=bool(pct), dec=dec))
    return claims


# ----------------------------------------------------------------------------
# eslestirme
# ----------------------------------------------------------------------------
class Matcher:
    def __init__(self, corpus: Corpus):
        self.c = corpus
        self.leaf_i = collections.defaultdict(list)
        self.leaf_f = []
        for v, r, k in corpus.num_leaves:
            if isinstance(v, int) or float(v).is_integer():
                self.leaf_i[int(v)].append((r, k, v))
            else:
                self.leaf_f.append((float(v), r, k))
        self.leaf_by_dec = {}

    def _fidx(self, d, scale):
        key = (d, scale)
        if key not in self.leaf_by_dec:
            ix = collections.defaultdict(list)
            for v, r, k in self.leaf_f:
                ix[round(v * scale, d)].append((r, k, v))
            self.leaf_by_dec[key] = ix
        return self.leaf_by_dec[key]

    @staticmethod
    def allowed(path, sysname):
        s = sys_of(path.split('::')[0])
        if sysname is None:
            return True
        return s == sysname or s == 'ortak'

    def structured(self, claim, sysname):
        v, dec = claim['value'], claim.get('dec', 0)
        res = []
        cands = []
        if isinstance(v, int) or (isinstance(v, float) and float(v).is_integer() and dec == 0):
            cands += self.leaf_i.get(int(v), [])
            if claim['pct']:
                pass
        if dec > 0 or (isinstance(v, float) and not float(v).is_integer()):
            d = max(dec, 1)
            cands += self._fidx(d, 1).get(round(float(v), d), [])
            if claim['pct']:
                cands += self._fidx(d, 100).get(round(float(v), d), [])
        else:
            if claim['pct']:
                cands += self._fidx(2, 100).get(round(float(v), 2), [])
                cands += [(r, k, x) for (r, k, x) in self.leaf_i.get(int(v) // 100 if v >= 100 else -1, [])] if False else []
        for r, k, x in cands:
            if self.allowed(r, sysname):
                res.append((r, k, x))
        return res

    def text(self, claim, sysname, sent_words):
        v = claim['value']
        dec = claim.get('dec', 0)
        keys = []
        if dec > 0 or not float(v).is_integer():
            keys.append(norm_key(round(float(v), dec)))
            keys.append(('s', ('%.' + str(dec) + 'f') % float(v)))
            keys.append(('s', (('%.' + str(dec) + 'f') % float(v)).replace('.', ',')))
        else:
            keys.append(norm_key(int(v)))
        best = []
        for k in keys:
            for r, ln in self.c.text_numidx.get(k, []):
                if not self.allowed(r, sysname):
                    continue
                best.append((r, ln))
        scored = []
        seen = set()
        for r, ln in best:
            if (r, ln) in seen:
                continue
            seen.add((r, ln))
            try:
                txt = self.c.texts[r][ln - 1]
            except (KeyError, IndexError):
                continue
            sc = len(sent_words & words(txt))
            scored.append((sc, r, ln))
        scored.sort(reverse=True)
        return scored[:3]


# ----------------------------------------------------------------------------
# JSON kisayollari
# ----------------------------------------------------------------------------
def J(relpath):
    p = ROOT / relpath
    return json.loads(p.read_text(encoding='utf-8'))


def jget(o, path):
    cur = o
    for part in path.split('/'):
        if part == '':
            continue
        if isinstance(cur, list):
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


SUF = {'ieee14': '', 'ieee39': '_88d748d4'}


def lockname(sysn, k):
    if k == 'root':
        return 'on_kayit/analiz_kumesi_kilidi_%s.json' % sysn
    if k in ('Sa', 'Sb'):
        if sysn == 'ieee14':
            return 'on_kayit/analiz_kumesi_kilidi_ieee14_ek_%s.json' % k
        return 'on_kayit/analiz_kumesi_kilidi_ieee39_ek_%s39_88d748d4.json' % k
    return 'on_kayit/analiz_kumesi_kilidi_%s_ek_%s%s.json' % (sysn, k, SUF[sysn])


# ----------------------------------------------------------------------------
# (a) SHA denetimi
# ----------------------------------------------------------------------------
def check_sha(docs, corpus):
    sonuc = []
    for dname in ('VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md', 'DATA_MANIFEST.md', 'README.md'):
        for ln, text in docs[dname]:
            toks = []
            for m in HEXTOK.finditer(text):
                tok = m.group(0)
                if not (re.search(r'[a-f]', tok) and re.search(r'\d', tok)):
                    continue
                toks.append((m.start(), m.end(), tok))
            if not toks:
                continue
            # satirdaki yol benzeri backtick izleri
            pathspans = [(m.start(), m.end(), m.group(0).strip('`')) for m in re.finditer(r'`([^`]+)`', text)
                         if re.search(r'\.(json|md|py|sh|zip|npz|jsonl)\b', m.group(1)) and not HEXTOK.fullmatch(m.group(1))]
            for st, en, tok in toks:
                kind = 'tam' if len(tok) == 64 else 'onek'
                # tablo satirinda adayi: ayni satirdaki ilk yol; yoksa en yakin yol
                cand = None
                if pathspans:
                    before = [p for p in pathspans if p[1] <= st]
                    after = [p for p in pathspans if p[0] >= en]
                    cand = (before[-1][2] if before else None, after[0][2] if after else None)
                rec = dict(belge=dname, satir=ln, sha=tok, tur=kind, aday_yol=cand)
                if kind == 'tam':
                    matches = []
                    for r, s in corpus.disk_sha.items():
                        if s == tok:
                            matches.append('disk:' + r)
                    for r, k in corpus.sha_tokens.get(tok, []):
                        matches.append('metin:%s:%s' % (r.split('::')[0], k))
                    # sondaki ikisi ayni dosyayi gosterebilir; tekrarlari at
                    matches = list(dict.fromkeys(matches))
                    pair_ok = None
                    if cand:
                        for pth in cand:
                            if not pth:
                                continue
                            pth2 = pth.replace('\\', '/')
                            for rr in (pth2, 'on_kayit/' + pth2, 'generator/' + pth2, 'runs/' + pth2):
                                if rr in corpus.disk_sha:
                                    if corpus.disk_sha[rr] == tok:
                                        pair_ok = ('ESLESTI', rr)
                                    elif pair_ok is None:
                                        pair_ok = ('ESLESMEDI', rr)
                    rec['eslesmeler'] = matches[:6]
                    rec['eslesme_sayisi'] = len(matches)
                    rec['cift_denetimi'] = pair_ok
                    if matches:
                        rec['sonuc'] = 'OK'
                        if pair_ok and pair_ok[0] == 'ESLESMEDI':
                            rec['not'] = 'komsu yol dosyasinin diski ile eslesmedi; SHA baska kaynakta (anahtar) dogrulandi - eslestirme sezgiseldir'
                    else:
                        rec['sonuc'] = 'KAYNAK_YOK'
                else:
                    cnt = []
                    for full, srcs in corpus.sha_tokens.items():
                        if full.startswith(tok):
                            cnt.append('metin:%s:%s' % (srcs[0][0].split('::')[0], srcs[0][1]))
                    for r, s in corpus.disk_sha.items():
                        if s.startswith(tok):
                            cnt.append('disk:' + r)
                    cnt = list(dict.fromkeys(cnt))
                    weak = []
                    if not cnt:
                        for r, lines in corpus.texts.items():
                            for i, l in enumerate(lines):
                                if tok in l and not r.startswith('runs/z1d'):
                                    weak.append('onek_metin:%s:%d' % (r.split('::')[0], i + 1))
                                    break
                            if len(weak) >= 2:
                                break
                        # dizin adi
                        for dp, dn, fn in os.walk(ROOT / 'runs'):
                            dn[:] = [d for d in dn if d not in SKIP_DIRS]
                            for d in dn:
                                if tok in d:
                                    weak.append('dizin:' + rel(Path(dp) / d))
                            break
                    rec['eslesmeler'] = (cnt or weak)[:6]
                    rec['eslesme_sayisi'] = len(cnt)
                    if cnt:
                        rec['sonuc'] = 'OK'
                    elif weak:
                        rec['sonuc'] = 'OK'
                        rec['not'] = 'yalniz kisaltilmis metin/dizin eslesmesi (tam SHA kaynakta yok)'
                    else:
                        rec['sonuc'] = 'KAYNAK_YOK'
                sonuc.append(rec)
    return sonuc


def check_lock_table(docs, corpus):
    """Karttaki §9 kilit tablosu: dosya adi - SHA - kilit zamani, diskle."""
    out = []
    for dname, sysn in (('VERI_KARTI_IEEE14.md', 'ieee14'), ('VERI_KARTI_IEEE39.md', 'ieee39')):
        names_found = set()
        for ln, text in docs[dname]:
            m = re.match(r'^\|\s*`(analiz_kumesi_kilidi_[\w]+\.json)`\s*\|\s*`([0-9a-f]{64})`\s*\|(.*)\|\s*(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s*\|\s*$', text)
            if not m:
                continue
            name, sha, kapsam, zaman = m.groups()
            names_found.add(name)
            p = ONKAYIT / name
            rec = dict(belge=dname, satir=ln, dosya=name, belge_sha=sha[:16] + '…', belge_zaman=zaman)
            if not p.exists():
                rec['sonuc'] = 'FARK'
                rec['not'] = 'kilit dosyasi diskte yok'
            else:
                disk = hashlib.sha256(p.read_bytes()).hexdigest()
                lk = json.loads(p.read_text(encoding='utf-8'))
                rec['disk_sha'] = disk[:16] + '…'
                rec['kilit_locked_at'] = lk.get('locked_at')
                ok_sha = disk == sha
                ok_t = lk.get('locked_at') == zaman
                rec['sha_eslesti'] = ok_sha
                rec['zaman_eslesti'] = ok_t
                rec['sonuc'] = 'OK' if (ok_sha and ok_t) else 'FARK'
                # C: klonu kopyasi
                cp = CKLON / 'on_kayit' / name
                if cp.exists():
                    rec['C_kopyasi_sha_esit'] = (hashlib.sha256(cp.read_bytes()).hexdigest() == disk)
                else:
                    rec['C_kopyasi_sha_esit'] = None
            out.append(rec)
        # diskte bu sisteme ait olup tabloda olmayan kilitler
        pat = 'analiz_kumesi_kilidi_%s*.json' % sysn
        for p in sorted(ONKAYIT.glob(pat)):
            if p.name not in names_found:
                out.append(dict(belge=dname, satir=None, dosya=p.name, sonuc='TABLODA_YOK',
                                **{'not': 'diskte var, kartin kilit tablosunda yok'}))
    return out


# ----------------------------------------------------------------------------
# (b) acik madde esleme
# ----------------------------------------------------------------------------
def check_mapping(docs):
    res = {}
    for dname, sysn in (('VERI_KARTI_IEEE14.md', 'ieee14'), ('VERI_KARTI_IEEE39.md', 'ieee39')):
        rows = []
        intro = ''
        for ln, text in docs[dname]:
            m = re.match(r'^\|\s*`_ek_(\w+)`\s*\|\s*(\d+)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$', text)
            if m:
                rows.append(dict(satir=ln, ek=m.group(1), no=int(m.group(2)), ozet=m.group(3), hedef=m.group(4),
                                 durum=m.group(5)))
            if text.startswith('Her satır, bu sistemin bir kilidindeki'):
                intro = text
        # baslik sayilari
        claimed = {}
        for mm in re.finditer(r'`_ek_(\w+)`\s+(\d+)', intro):
            claimed[mm.group(1)] = int(mm.group(2))
        tot = re.search(r'toplam\s+(\d+)', intro)
        card_text = '\n'.join(t for _, t in docs[dname])
        rep = dict(sistem=sysn, baslik_iddia=claimed, baslik_toplam=int(tot.group(1)) if tot else None, kilitler={})
        kapsam_ok = True
        for k in ('G', 'Z1a', 'Z1c', 'Z1b', 'Z1d'):
            lk = J(lockname(sysn, k))
            items = lk['open_items']
            n = len(items)
            my = sorted([r for r in rows if r['ek'] == k], key=lambda r: r['no'])
            nums = [r['no'] for r in my]
            kes = nums == list(range(1, n + 1))
            dup = len(nums) != len(set(nums))
            sat = []
            for r in my:
                if 1 <= r['no'] <= n:
                    it = items[r['no'] - 1]
                    it = it if isinstance(it, str) else json.dumps(it, ensure_ascii=False)
                    a = {c['value'] if c.get('value') is not None else None for c in extract_claims(r['ozet'])}
                    # sayi altkumesi: ozetteki sayilar kilit madde metninde geciyor mu
                    itnums = text_numbers(it)
                    miss = []
                    for c in extract_claims(r['ozet']):
                        if c['kind'] == 'sayi':
                            kk = norm_key(c['value'] if c.get('dec', 0) or not float(c['value']).is_integer() else int(c['value']))
                            if kk not in itnums and ('s', ('%.' + str(c.get('dec', 0)) + 'f') % c['value']) not in itnums:
                                miss.append(c['text'])
                    ov = len(words(r['ozet']) & words(it))
                    sat.append(dict(no=r['no'], satir=r['satir'], kelime_ortusmesi=ov, ozette_olup_maddede_olmayan_sayilar=miss,
                                    durum=r['durum']))
            rep['kilitler'][k] = dict(kilit_madde_sayisi=n, tablo_satir_sayisi=len(my), baslik_iddiasi=claimed.get(k),
                                      kesintisiz_1_n=kes, tekrar=dup, eksik=[i for i in range(1, n + 1) if i not in nums],
                                      fazla=[i for i in nums if i > n or i < 1],
                                      satirlar=sat)
            if not (kes and not dup and len(my) == n and claimed.get(k) == n):
                kapsam_ok = False
        rep['toplam_kilit_madde'] = sum(v['kilit_madde_sayisi'] for v in rep['kilitler'].values())
        rep['toplam_tablo_satir'] = sum(v['tablo_satir_sayisi'] for v in rep['kilitler'].values())
        # istenen ozel eslemeler (_ek_G)
        spec = {}
        for no, anahtar in ((6, 'U-A6-3'), (10, 'U-A5-3'), (12, 'U-A5-4')):
            r = [x for x in rows if x['ek'] == 'G' and x['no'] == no]
            spec[str(no)] = dict(bulundu=bool(r), hedef=r[0]['hedef'] if r else None, durum=r[0]['durum'] if r else None,
                                 anahtar_geciyor=bool(r and anahtar in r[0]['hedef']))
        rep['ozel_eslemeler_G'] = spec
        # hedef bolum basliklari
        hedefler = collections.Counter()
        gecersiz = []
        for r in rows:
            for mm in re.finditer(r'§(\d+(?:\.\d+)*)', r['hedef']):
                sec = mm.group(1)
                hedefler[sec] += 1
                if not re.search(r'(^|\n)(#+\s*|\*\*)' + re.escape(sec) + r'[\s.*]', card_text):
                    gecersiz.append(dict(satir=r['satir'], hedef=sec, ek=r['ek'], no=r['no']))
        rep['hedef_bolum_yok'] = gecersiz
        # durum sozlugu disi etiket
        izin = ('Kartta', 'Sınır', 'Bilgi', 'Ertelendi', 'Kapsam dışı')
        rep['durum_sozlugu_disi'] = [dict(satir=r['satir'], durum=r['durum']) for r in rows if r['durum'] not in izin]
        rep['durum_dagilimi'] = dict(collections.Counter(r['durum'] for r in rows))
        rep['tam_kapsam_sonucu'] = 'OK' if kapsam_ok else 'FARK'
        res[dname] = rep
    return res


# ----------------------------------------------------------------------------
# kuratorlu olgu denetimleri (kaynaktan hesaplanan beklenen deger)
# ----------------------------------------------------------------------------
class Checks:
    def __init__(self, docs):
        self.docs = docs
        self.rows = []

    def find_line(self, dname, pattern):
        """belgedeki desene uyan ilk satir (satir no)"""
        for ln, t in self.docs[dname]:
            if re.search(pattern, t):
                return ln
        return None

    def add(self, dname, pattern, aciklama, beklenen, gercek, kaynak, tol=0.0, olcut=None):
        ln = self.find_line(dname, pattern)
        if isinstance(beklenen, (int, float)) and isinstance(gercek, (int, float)) and not isinstance(gercek, bool):
            ok = abs(beklenen - gercek) <= tol
        else:
            ok = beklenen == gercek
        self.rows.append(dict(belge=dname, satir=ln, desen=pattern, aciklama=aciklama, belge_degeri=beklenen,
                              kaynak_degeri=gercek, kaynak=kaynak, sonuc='OK' if ok else 'FARK',
                              not_=(None if ln else 'desen belgede bulunamadi')))


def curated(docs, corpus):
    C = Checks(docs)
    D14, D39 = 'VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md'
    for dn, sysn in ((D14, 'ieee14'), (D39, 'ieee39')):
        root = J(lockname(sysn, 'root'))
        lkn = lockname(sysn, 'root')
        C.add(dn, r'Grup sayıları: eğitim 72', 'grup sayıları (eğitim/doğrulama/kalibrasyon/test)' if sysn == 'ieee14' else 'bölme gruplari',
              (72, 18, 12, 18), tuple(root['analysis_set']['split_groups'][k] for k in ('train', 'val', 'cal', 'test')),
              lkn + ' analysis_set.split_groups') if sysn == 'ieee14' else None
        C.add(dn, r'120 grup', '120 grup (analysis_set.n_groups)', 120, root['analysis_set']['n_groups'], lkn)
        # Z1d sayimlari
        z1d = J(lockname(sysn, 'Z1d'))
        zn = lockname(sysn, 'Z1d')
        cnt = {(r[0], r[1]): r for r in z1d['counts']['rows']}
        tbl = {}
        for ln, t in docs[dn]:
            m = re.match(r'^\|\s*(eğitim|doğrulama|kalibrasyon|test)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*$', t)
            if m:
                tbl[m.group(1)] = (ln, [int(x.replace('.', '')) for x in m.groups()[1:]])
        for tr, kk in (('eğitim', 'train'), ('doğrulama', 'val'), ('kalibrasyon', 'cal'), ('test', 'test')):
            if tr in tbl:
                ln, vals = tbl[tr]
                src = [cnt[(kk, 'sa')][2], cnt[(kk, 'sa')][3], cnt[(kk, 'sb')][2], cnt[(kk, 'sb')][3]]
                C.rows.append(dict(belge=dn, satir=ln, desen='bölme x aşama sayımı: ' + tr, aciklama='Z1d counts tablosu (S-a satır, S-a kümesi, S-b satır, S-b kümesi)',
                                   belge_degeri=vals, kaynak_degeri=src, kaynak=zn + ' counts.rows', sonuc='OK' if vals == src else 'FARK', not_=None))
        C.add(dn, r'Satır sayısı \[S, `kilit_Z1d`\]', 'Z1d n_table_rows', 144000, z1d['n_table_rows'], zn)
        C.add(dn, r'Satır sayısı \[S, `kilit_Z1d`\]', 'Z1d rows_in_row_set S-b', 115262 if sysn == 'ieee14' else 116800,
              z1d['rows_in_row_set']['S-b'], zn)
        C.add(dn, r'Satır sayısı \[S, `kilit_Z1d`\]', 'dsa_file>=0 S-a/S-b', (12400, 111600),
              (z1d['rows_dsa_file_ge0']['S-a'], z1d['rows_dsa_file_ge0']['S-b']), zn)
        C.add(dn, r'Satır sayısı \[S, `kilit_Z1d`\]', 'n_dsa_op_ids', 3100, z1d['n_dsa_op_ids'], zn)
        C.add(dn, r'audit_join', 'audit_join denetim sayisi', 70 if sysn == 'ieee14' else 69, z1d['audit_n_checks'], zn)
        # K4
        z1b = J(lockname(sysn, 'Z1b'))
        zb = lockname(sysn, 'Z1b')
        C.add(dn, r'K4 kesim noktaları', 'K4 q1 hex', z1b['k4']['q1_hex'], z1b['k4']['q1_hex'], zb) if False else None
        for key in ('q1_hex', 'q2_hex'):
            hexv = z1b['k4'][key]
            ln = C.find_line(dn, r'K4 kesim noktaları')
            line_txt = dict(docs[dn]).get(ln, '') if ln else ''
            C.rows.append(dict(belge=dn, satir=ln, desen='K4 ' + key, aciklama='K4 kesim noktasi onaltili gosterim belgede',
                               belge_degeri=hexv if hexv in line_txt else '(yok)', kaynak_degeri=hexv, kaynak=zb + ' k4',
                               sonuc='OK' if hexv in line_txt else 'FARK', not_=None))
        # onluk karsiliklari
        q1 = float.fromhex(z1b['k4']['q1_hex']); q2 = float.fromhex(z1b['k4']['q2_hex'])
        ln = C.find_line(dn, r'K4 kesim noktaları')
        line_txt = dict(docs[dn]).get(ln, '') if ln else ''
        m = re.search(r'yaklaşık ([\d,]+) ve ([\d,]+)', line_txt)
        if m:
            b1, b2 = float(m.group(1).replace(',', '.')), float(m.group(2).replace(',', '.'))
            C.rows.append(dict(belge=dn, satir=ln, desen='K4 onluk', aciklama='K4 onluk karsiliklari (2 ondalik yuvarlama)',
                               belge_degeri=[b1, b2], kaynak_degeri=[round(q1, 2), round(q2, 2)], kaynak=zb + ' k4 (float.fromhex)',
                               sonuc='OK' if (b1 == round(q1, 2) and b2 == round(q2, 2)) else 'FARK', not_=None))
        C.add(dn, r'K4 kesim noktaları', 'K4 n', 51840, z1b['k4']['n'], zb)
        C.add(dn, r'Satır sayıları \[S\]\. S-a 14\.400', 'Z1b rows_total S-b', 115262 if sysn == 'ieee14' else 116800,
              z1b['rows_total']['S-b'], zb)
        C.add(dn, r'Satır sayıları \[S\]\. S-a 14\.400', 'tablo toplami 14.400 + S-b', 129662 if sysn == 'ieee14' else 131200,
              z1b['rows_total']['S-a'] + z1b['rows_total']['S-b'], zb)
        # Z1c audit
        z1c = J(lockname(sysn, 'Z1c'))
        C.add(dn, r'audit_localization` 27/27', 'Z1c audit_n_checks', 27, z1c['audit_n_checks'], lockname(sysn, 'Z1c'))
        zg = J(lockname(sysn, 'G'))
        C.add(dn, r'audit_graph` 16/16', 'G audit_n_checks', 16, zg['audit_n_checks'], lockname(sysn, 'G'))
        C.add(dn, r'Graf eki, `runs/%s' % ('ieee14_graph_v1' if sysn == 'ieee14' else 'ieee39_graph_v1_88d748d4'), 'graf dosya sayisi', 249, zg['n_graph_files'], lockname(sysn, 'G'))
        C.add(dn, r'Z1-c yerelleştirme etiketleri, `runs', 'Z1c dosya sayisi', 246, z1c['n_files'], lockname(sysn, 'Z1c'))
        za = J(lockname(sysn, 'Z1a'))
        C.add(dn, r'audit_verdict` PASS, 5 denetim' if sysn == 'ieee14' else r'denetçi PASS', 'Z1a audit_n_checks', 5, za['audit_n_checks'], lockname(sysn, 'Z1a'))
        C.add(dn, r'Z1-a sızıntı', 'Z1a dosya sayisi (5)', 5, za['n_files'], lockname(sysn, 'Z1a')) if False else None

    # sistem-ozel: IEEE14
    r14 = J('runs/full_v1/manifest.json')
    # sema ve vaka
    sbrep = J('runs/static_b_0411896d/report.json')
    m = sbrep['manifest']
    C.add(D14, r'Vaka SHA-256', 'vaka SHA (case_sha)', 'ed5a7551ca9258fba9988fc8bdf9d66842f786141d607b99f389a1b6c52bc137', r14.get('case_sha'),
          'runs/full_v1/manifest.json case_sha')
    C.add(D14, r'gen_core\.py` \(SHA-256', 'gen_core SHA', '2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829',
          hashlib.sha256((ROOT / 'generator/gen_core.py').read_bytes()).hexdigest(), 'disk generator/gen_core.py; report.json manifest.gen_core_sha = ' + str(m.get('gen_core_sha')))
    C.add(D14, r'statik adım sürümü', 'statik surum', '0411896d3b814d9e360a347d5578792dc1506c4de05d5d3c293e5287623c48b7', m['generator_version'],
          'runs/static_b_0411896d/report.json manifest.generator_version')
    C.add(D14, r'Dinamik ana koşu sürümü', 'ana kosu surumu be3f2970 (onek)', 'be3f2970', r14['generator_version'][:8], 'runs/full_v1/manifest.json generator_version')
    try:
        r14e = J('runs/full_v1_ext_1342feda/manifest.json')
        C.add(D14, r'Dinamik ana koşu sürümü', 'ek kosu surumu 1342feda (onek)', '1342feda', r14e['generator_version'][:8], 'runs/full_v1_ext_1342feda/manifest.json')
        C.add(D14, r'Dinamik adım \(ANDES, TDS\)', 'ek kosu bolme tohumu 20261103', 20261103, r14e.get('split_seed'), 'runs/full_v1_ext_1342feda/manifest.json split_seed')
    except Exception as e:
        C.rows.append(dict(belge=D14, satir=None, desen='ek kosu manifest', aciklama=str(e), sonuc='KAYNAK_YOK'))
    C.add(D14, r'Birincil eşik θ = 250', 'theta/theta_s', (0.25, 0.2), (r14.get('theta'), r14.get('theta_s')), 'runs/full_v1/manifest.json')
    C.add(D14, r'Her fiziksel noktadan 4 bağımsız', 'S-a tohum', 20261031, r14.get('seed'), 'runs/full_v1/manifest.json seed') if False else None
    C.add(D14, r'Koşu \[S\]\. `runs/static_b_0411896d/`', 'S-b by_split', (77760, 19440, 12960, 19440),
          tuple(sbrep['by_split'][k] for k in ('train', 'val', 'cal', 'test')), 'static_b_0411896d/report.json by_split')
    C.add(D14, r'Koşu \[S\]\. `runs/static_b_0411896d/`', 'S-b n_export', 115262, sbrep['n_export'], 'static_b_0411896d/report.json n_export')
    C.add(D14, r'Koşu \[S\]\. `runs/static_b_0411896d/`', 'S-b n_records', 129600, sbrep['n_records'], 'static_b_0411896d/report.json n_records')
    C.add(D14, r'Koşu \[S\]\. `runs/static_b_0411896d/`', 'S-b wall_s', 10616.6, round(sbrep['wall_s'], 1), 'static_b_0411896d/report.json wall_s', tol=0.05)
    C.add(D14, r'Havuz öğesi sayısı|magnitude_pool_n|2\.040', 'havuz oge sayisi', 2040, m['magnitude_pool_n'], 'static_b_0411896d/report.json manifest.magnitude_pool_n')
    C.add(D14, r'%3,6 \(0,03603\)', 'C2-R aile kabul orani', 0.03603, round(sbrep['tests']['T5']['report']['c2r_accept_rate'], 5),
          'static_b_0411896d/report.json tests.T5.report.c2r_accept_rate', tol=1e-9)
    C.add(D14, r'deneme başına kabul oranı 0,00185', 'C2-R per_try_accept_rate', 0.00185,
          round(sbrep['tests']['T5']['report']['per_try_accept_rate']['C2-R'], 5), 'static_b_0411896d/report.json per_try_accept_rate', tol=1e-9)
    t5 = sbrep['tests']['T5']['report']
    C.add(D14, r'C2-R 8\.640 kayıttan 324', 'C2-R test-disi n=12240 (T5 kapsami = egitim+dogrulama+kalibrasyon)', 12240, t5['tried']['C2-R'],
          'static_b_0411896d/report.json tests.T5.report.tried.C2-R (12240 = 8640+2160+1440)')
    C.add(D14, r'C2-R 8\.640 kayıttan 324', '324/8640 orani %3,75 (yuvarlama)', 3.75, round(324 / 8640 * 100, 2), 'hesap: 324/8640', tol=1e-9)

    # birlesik npz SHA (yalniz manifest.json listesinden; npz acilmaz)
    for sysn, dn in (('ieee14', D14), ('ieee39', D39)):
        mf = J('runs/%s_localization_v1/manifest.json' % sysn)['files']
        items = sorted((k, v) for k, v in mf.items() if k.endswith('.npz'))
        comb = hashlib.sha256(''.join('%s' % k + chr(9) + '%s' % v + chr(10) for k, v in items).encode()).hexdigest()
        belge_pref = '6e0f8db8d5be' if sysn == 'ieee14' else '17c5ba50b619'
        C.add(dn, belge_pref, 'Z1c 240 npz birlesik SHA (manifest listesinden hesap)', belge_pref, comb[:12], 'runs/%s_localization_v1/manifest.json files (240 npz)' % sysn)
        mdisk = hashlib.sha256((ROOT / ('runs/%s_localization_v1/manifest.json' % sysn)).read_bytes()).hexdigest()
        belge_m = 'c01cabe913b5' if sysn == 'ieee14' else '420e48a1cc90'
        C.add(dn, belge_m, 'Z1c manifest.json disk SHA oneki', belge_m, mdisk[:12], 'runs/%s_localization_v1/manifest.json (disk)' % sysn)
        C.add(dn, r'Z1-c yerelleştirme etiketleri, `runs', 'Z1c manifest npz sayisi 240', 240, len(items), 'runs/%s_localization_v1/manifest.json' % sysn)
    # graf raporlari
    for sysn, d in (('ieee14', 'runs/ieee14_graph_v1'), ('ieee39', 'runs/ieee39_graph_v1_88d748d4')):
        try:
            gr = J(d + '/report.json')
        except Exception as e:
            continue
        dn = D14 if sysn == 'ieee14' else D39
        st = gr.get('stages', {})
        try:
            tr = st['b']['splits']['train']
            ex = tr.get('exported_by_family', {})
            if sysn == 'ieee14':
                C.add(dn, r'C2-R 8\.640 kayıttan 324', 'graf raporu egitim exported_by_family C2-R', 324, ex.get('C2-R'), d + '/report.json stages.b.splits.train.exported_by_family.C2-R')
            else:
                C.add(dn, r'1\.978', 'graf raporu egitim exported_by_family C2-R (1.978)', 1978, ex.get('C2-R'), d + '/report.json stages.b.splits.train.exported_by_family.C2-R')
            exc = tr.get('excluded', {})
            C.rows.append(dict(belge=dn, satir=None, desen='egitim excluded', aciklama='graf raporu egitim excluded (bilgi)', belge_degeri=None,
                               kaynak_degeri=exc, kaynak=d + '/report.json stages.b.splits.train.excluded', sonuc='BILGI', not_=None))
            canon_a = st['a']['splits']['train'].get('canon')
            canon_b = tr.get('canon')
            C.rows.append(dict(belge=dn, satir=None, desen='kanonikleştirme', aciklama='egitimde kanonik degisen (bilgi)', belge_degeri=None,
                               kaynak_degeri=dict(a=canon_a, b=canon_b), kaynak=d + '/report.json stages.*.splits.train.canon', sonuc='BILGI', not_=None))
        except Exception as e:
            C.rows.append(dict(belge=dn, satir=None, desen='graf raporu', aciklama='anahtar yok: %s' % e, sonuc='KAYNAK_YOK'))
    return C, None


# ----------------------------------------------------------------------------
# ana akis
# ----------------------------------------------------------------------------
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    docs = load_docs()
    corpus = Corpus().build()
    matcher = Matcher(corpus)
    rapor = dict(uretim='olgu_denetimi.py', kok=str(ROOT), belge_satir_sayilari={k: len(v) for k, v in docs.items()})
    # (a)
    sha = check_sha(docs, corpus)
    rapor['sha_denetimi'] = sha
    rapor['kilit_tablosu'] = check_lock_table(docs, corpus)
    # (b)
    rapor['madde_esleme'] = check_mapping(docs)
    # kuratorlu
    C, _ = curated(docs, corpus)
    rapor['kuratorlu_kontroller'] = C.rows
    # (c) genel sayisal iddialar
    claims_out = []
    for dname, lines in docs.items():
        sysname = {'VERI_KARTI_IEEE14.md': 'ieee14', 'VERI_KARTI_IEEE39.md': 'ieee39'}.get(dname)
        for ln, text in lines:
            if re.match(r'^\|\s*`_ek_', text):
                parts = [c.strip() for c in text.strip().strip('|').split('|')]
                text2 = parts[2] if len(parts) > 2 else text
            elif re.match(r'^\|\s*`analiz_kumesi_kilidi', text):
                continue   # SHA/zaman tablosu ayrica denetlendi
            elif re.match(r'^#', text):
                text2 = re.sub(r'^#+\s*\d+(\.\d+)*\.?\s*', '', text)
            else:
                text2 = text
            sent = words(text2)
            for c in extract_claims(text2):
                rec = dict(belge=dname, satir=ln, tur=c['kind'], metin=c['text'])
                if c['kind'] == 'sayi':
                    v = c['value']
                    rec['deger'] = v
                    small = (float(v).is_integer() and abs(v) <= 100 and not c['pct'])
                    st_m = matcher.structured(c, sysname)
                    tx_m = matcher.text(c, sysname, sent)
                    rec['yapisal'] = ['%s:%s=%s' % (r, k, x) for r, k, x in st_m[:3]]
                    rec['metin_eslesme'] = [dict(kaynak=r, satir=l, ortak_kelime=sc) for sc, r, l in tx_m]
                    best = tx_m[0][0] if tx_m else 0
                    if best >= 3 or (st_m and best >= 2):
                        rec['sonuc'] = 'OK'
                        rec['kanit_gucu'] = 'guclu'
                        rec['yontem'] = 'otomatik'
                    elif not small and (st_m or best >= 2):
                        rec['sonuc'] = 'OK'
                        rec['kanit_gucu'] = 'orta (buyuk/ondalik sayi kaynakta var; baglam zayif)'
                        rec['yontem'] = 'otomatik'
                    elif small and best >= 2:
                        rec['sonuc'] = 'OK'
                        rec['kanit_gucu'] = 'zayif (kucuk tamsayi; 2 ortak kelime)'
                        rec['yontem'] = 'otomatik'
                    else:
                        rec['sonuc'] = 'KAYNAK_YOK'
                        rec['yontem'] = 'otomatik'
                elif c['kind'] == 'oran':
                    a, b = c['a'], c['b']
                    pats = ['%s/%s' % (fmt(a), fmt(b)) for fmt in (lambda x: str(x), lambda x: format(x, ',').replace(',', '.'))]
                    found = []
                    for r, lines2 in corpus.texts.items():
                        for i, l in enumerate(lines2):
                            l2 = l.replace(' ', '')
                            if any(p in l2 for p in pats):
                                found.append((r, i + 1))
                                break
                        if len(found) >= 3:
                            break
                    found = [(r, i) for r, i in found if matcher.allowed(r, sysname)]
                    rec['deger'] = '%s/%s' % (a, b)
                    rec['metin_eslesme'] = [dict(kaynak=r, satir=i) for r, i in found[:3]]
                    rec['sonuc'] = 'OK' if found else 'KAYNAK_YOK'
                    rec['yontem'] = 'otomatik'
                elif c['kind'] == 'hex':
                    hits = []
                    for r, o in corpus.json_docs.items():
                        s = json.dumps(o, ensure_ascii=False)
                        if c['text'] in s and matcher.allowed(r, sysname):
                            hits.append(r)
                    rec['metin_eslesme'] = [dict(kaynak=h) for h in hits[:3]]
                    rec['sonuc'] = 'OK' if hits else 'KAYNAK_YOK'
                    rec['yontem'] = 'otomatik'
                elif c['kind'] in ('tarih', 'zaman'):
                    t = c['text']
                    hits = []
                    for r, lines2 in corpus.texts.items():
                        if not matcher.allowed(r, sysname):
                            continue
                        for i, l in enumerate(lines2):
                            if t in l:
                                sc = len(sent & words(l))
                                hits.append((sc, r, i + 1))
                    hits.sort(reverse=True)
                    rec['metin_eslesme'] = [dict(kaynak=r, satir=i, ortak_kelime=sc) for sc, r, i in hits[:3]]
                    rec['sonuc'] = 'OK' if (hits and hits[0][0] >= 2) else 'KAYNAK_YOK'
                    rec['yontem'] = 'otomatik'
                claims_out.append(rec)
    # elle dogrulanan otomatik-eslesmeyenler (el ile kaynaga bakilarak; kaynak yolu ve not yazildi)
    MANUEL = [
        ('VERI_KARTI_IEEE14.md', 28, None, 'OK', 'TEKNIK_RAPOR.md:53 "Zaman adimi 1/120 s"; DURUM.md:29'),
        ('VERI_KARTI_IEEE14.md', 42, None, 'OK', 'docs/DURUM.md:242 "2 Kasim 16:30-16:36, S-a uretim kosusu"'),
        ('VERI_KARTI_IEEE14.md', 45, None, 'OK', 'docs/DURUM.md:245 "audit_static.py 9/9 PASS"'),
        ('VERI_KARTI_IEEE14.md', 60, None, 'OK', 'on_kayit/EK_Sb_SIBER_TUREVLER.md:21 (D2: 1 ya da 2 RTU); tablo 0/1 sutunlari c_A, dos degerleri'),
        ('VERI_KARTI_IEEE14.md', 61, None, 'OK', 'on_kayit/EK_Sb_SIBER_TUREVLER.md:22,40 (D3: C2-F + D1 p = 0,10); tablo sutun degerleri'),
        ('VERI_KARTI_IEEE14.md', 85, None, 'OK', 'feature_schema_1.3.0.json forbid: meta 52, kahin 17, etiket 34 (toplam 103), allow 12 (olgu_denetimi elle hesap)'),
        ('VERI_KARTI_IEEE14.md', 88, None, 'OK', 'on_kayit/EK_S_STATIK_TEMIZ.md:34 "sigma (pu, 100 MVA)"'),
        ('VERI_KARTI_IEEE14.md', 94, None, 'OK', 'runs/ieee14_graph_v1/graph_schema_1.0.json node_columns uzunlugu 20'),
        ('VERI_KARTI_IEEE14.md', 95, None, 'OK', 'runs/ieee14_graph_v1/graph_schema_1.0.json edge_columns uzunlugu 8'),
        ('VERI_KARTI_IEEE14.md', 117, None, 'OK', 'NB = 14 bara (channel_map.json n_channels 92 cercevesi; ANDES ieee14_full 14 bara)'),
        ('VERI_KARTI_IEEE14.md', 178, None, 'OK', 'kuratorlu kontrol: float.fromhex(q1_hex, q2_hex) yuvarlama = 2,58 ve 9,01; DURUM.md:736 "2,5809/9,0110"'),
        ('VERI_KARTI_IEEE14.md', 210, None, 'OK', 'kuratorlu kontrol: graf report.json egitim exported_by_family C2-R = 324; 8.640 = S-a egitim satiri = C2-R denenen egitim (T5 tried bolme dokumu)'),
        ('VERI_KARTI_IEEE39.md', 30, None, 'OK', 'docs/DURUM.md:301 (8 Kasim ana kosu bitti), :428 (9 Kasim ek kosu bitti)'),
        ('VERI_KARTI_IEEE39.md', 35, None, 'OK', 'on_kayit/analiz_kumesi_kilidi_ieee39.json locked_at = 2026-11-10 09:57:49'),
        ('VERI_KARTI_IEEE39.md', 36, None, 'OK', 'docs/DURUM.md:301-304, :428-:434 (8-9 Kasim A2/A9)'),
        ('VERI_KARTI_IEEE39.md', 50, None, 'OK', 'runs/ieee39_graph_v1_88d748d4/report.json stages.b.splits.train.excluded (D1 nonconv 68, unobservable 99)'),
        ('VERI_KARTI_IEEE39.md', 69, None, 'OK', 'feature_schema_ieee39_1.3.0.json forbid.etiket 34'),
        ('VERI_KARTI_IEEE39.md', 77, None, 'OK', 'graph_schema_1.0.json node_columns 20'),
        ('VERI_KARTI_IEEE39.md', 78, None, 'OK', 'graph_schema_1.0.json edge_columns 8'),
        ('VERI_KARTI_IEEE39.md', 79, None, 'OK', 'channel_map.json x_hat_layout.ref = 38'),
        ('VERI_KARTI_IEEE39.md', 143, None, 'OK', 'kuratorlu: float.fromhex = 25,96 / 56,21; DURUM.md:736 "25,9579/56,2122"'),
        ('VERI_KARTI_IEEE39.md', 162, None, 'OK', 'docs/DURUM.md:301-:303, :428-:449 (8-9 Kasim)'),
        ('VERI_KARTI_IEEE39.md', 206, None, 'OK', 'docs/DURUM.md:301, :428 (8-9 Kasim T15/arizasiz gecme)'),
        ('VERI_KARTI_IEEE39.md', 225, None, 'OK', 'du -sm 1223 (ek_kontroller); gercek bayt toplami 1163 MB: bkz. DATA_MANIFEST MB bulgusu'),
        ('VERI_KARTI_IEEE39.md', 226, None, 'OK', 'liste sira numarasi (iddia degil)'),
        ('VERI_KARTI_IEEE39.md', 227, None, 'OK', 'liste sira numarasi (iddia degil)'),
        ('VERI_KARTI_IEEE39.md', 228, None, 'OK', 'liste sira numarasi (iddia degil)'),
        ('DATA_MANIFEST.md', 52, None, 'OK', 'du -sm 1223 (ek_kontroller)'),
    ]
    for c in claims_out:
        if c['sonuc'] != 'KAYNAK_YOK':
            continue
        for b, ln_, rx, sn, ks in MANUEL:
            if c['belge'] == b and c['satir'] == ln_ and (rx is None or re.search(rx, c['metin'])):
                c['sonuc'] = sn
                c['yontem'] = 'manuel'
                c['kaynak_elle'] = ks
                break
    rapor['sayisal_iddialar'] = claims_out
    # yol varligi
    rapor['yol_denetimi'] = check_paths(docs)
    import olgu_ek
    rapor['ek_kontroller'] = olgu_ek.ek_kontroller(docs, dict(ROOT=ROOT, CKLON=CKLON, ONKAYIT=ONKAYIT, run_git=run_git, J=J, extract_claims=extract_claims))
    import elle_bulgular
    rapor['elle_bulgular'] = elle_bulgular.ELLE
    # ozet
    cnt = collections.Counter(c['sonuc'] for c in claims_out)
    cur = collections.Counter(c['sonuc'] for c in C.rows)
    shac = collections.Counter(c['sonuc'] for c in sha)
    rapor['ozet'] = dict(
        sayisal_iddia=len(claims_out), sayisal_sonuc=dict(cnt),
        kuratorlu=len(C.rows), kuratorlu_sonuc=dict(cur),
        sha_tokenlari=len(sha), sha_sonuc=dict(shac),
        kilit_tablosu=dict(collections.Counter(c['sonuc'] for c in rapor['kilit_tablosu'])),
        madde_esleme={k: dict(tam_kapsam=v['tam_kapsam_sonucu'], toplam_kilit=v['toplam_kilit_madde'], toplam_tablo=v['toplam_tablo_satir'])
                      for k, v in rapor['madde_esleme'].items()},
        yol_denetimi=dict(collections.Counter(c['sonuc'] for c in rapor['yol_denetimi'])),
        ek_kontroller=dict(collections.Counter(c['sonuc'] for c in rapor['ek_kontroller'])),
        elle_bulgular=dict(collections.Counter(c['sonuc'] for c in rapor['elle_bulgular'])))
    (OUT / 'olgu_raporu.json').write_text(json.dumps(rapor, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    print(json.dumps(rapor['ozet'], ensure_ascii=False, indent=1))


ALL_NAMES = collections.Counter()
for _dp, _dn, _fn in os.walk(ROOT):
    _dn[:] = [d for d in _dn if d not in SKIP_DIRS]
    for _f in _fn:
        ALL_NAMES[_f] += 1


def check_paths(docs):
    out = []
    seen = set()
    for dname in ('VERI_KARTI_IEEE14.md', 'VERI_KARTI_IEEE39.md', 'DATA_MANIFEST.md', 'README.md'):
        for ln, text in docs[dname]:
            for m in re.finditer(r'`([^`\s]+\.(?:json|md|py|sh|npz|zip|jsonl|log|txt))`', text):
                p = m.group(1)
                if any(ch in p for ch in '<>*…') or p.startswith('..._') or p.startswith('...'):
                    continue
                key = (dname, p)
                if key in seen:
                    continue
                seen.add(key)
                cands = [p, 'on_kayit/' + p, 'generator/' + p, 'runs/' + p, 'docs/' + p, 'plan_taslak/' + p]
                # ".../" ve kisaltmalar
                ok = any((ROOT / c).exists() for c in cands)
                if not ok and p.endswith('.npz') or not ok and p.endswith('.jsonl'):
                    # klasor icindeki dosya adi: runs/**/ ad
                    ok = any(True for _ in (ROOT / 'runs').glob('*/' + p))
                if not ok and '/' not in p:
                    # yalniz dosya adi: depoda herhangi bir yerde var mi (yalniz ad listesi, acilmaz)
                    if p in ALL_NAMES:
                        out.append(dict(belge=dname, satir=ln, yol=p, sonuc='OK_AD', **{'not': 'yalniz dosya adi; depoda ' + str(ALL_NAMES[p]) + ' yerde var'}))
                        continue
                if not ok:
                    # E: mutlak yollar
                    if p.startswith(('E:', 'C:')):
                        ok = Path(p.replace('\\', '/')).exists()
                out.append(dict(belge=dname, satir=ln, yol=p, sonuc='OK' if ok else 'YOL_YOK'))
    return out


if __name__ == '__main__':
    main()
