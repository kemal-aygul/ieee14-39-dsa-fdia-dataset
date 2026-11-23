#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Drive paketi uretici (plan_taslak/DRIVE_PAKETI_KARTI.md v0.3.1).

CLI
  --plan                      siniflandirmayi yazar, dosya kopyalamaz
  --build --out D --commit C  veri/ + ajan/sema/ + ajan/manifest.json + veri/SHA256SUMS.txt
  --kisitli --out D           release zip'lerini KISITLI_tam_veri/ altina indirir (gh), SHA dogrular
  --codetest [--out D]        sentetik mini depo + gercek veri kod sinamasi (rapor: report.json)

Hijyen (kart 3b): test satirlarina yalniz kimlik alani ayristirmak icin dokunulur; testten
hicbir deger yazilmaz/basilmaz (yalniz sayim, kimlik, SHA). Kalibrasyon satirlari yalniz
kalibrasyon turevine tasinir. X sinifi (features_primary, join_table, strata_ids, birlesik
attack_log vb.) hic acilmaz ve SHA'si hesaplanmaz.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from pathlib import Path

CARD = "plan_taslak/DRIVE_PAKETI_KARTI.md v0.4.1"
GH_REPO = "kemal-aygul/ieee14-39-dsa-fdia-dataset"
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
ZIP_LEVEL = 6
GROUP_KEY_RE = re.compile(r"^g(\d+)_")
TOKEN_RE = re.compile(r'(?<![A-Za-z0-9])g(\d+)_')
GID_RE = re.compile(r'"group_id"\s*:\s*(\d+)')
JSONL_KEY_RE = re.compile(rb'"key":\s*"([^"]*)"\s*\}\s*$')
ALLOWED_GROUP_MAPS = ("group_splits", "group_band", "points_per_group")
SPLIT_LABELS = ("train", "val", "cal", "test")
ARCH = {"ed": ("egitim_dogrulama", ("train", "val")),
        "cal": ("kalibrasyon", ("cal",))}
# turevde gorunen (aynen kalan) bolmeler
VISIBLE = {"ed": ("train", "val"), "cal": ("train", "val", "cal")}


class BuildError(Exception):
    pass


# --------------------------------------------------------------------------- yardimcilar
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def split_lines_keep(data: bytes) -> list:
    """Ham satir baytlari (satir sonu dahil); yalniz b"\\n" ayirici."""
    parts = data.split(b"\n")
    out = [x + b"\n" for x in parts[:-1]]
    if parts[-1]:
        out.append(parts[-1])
    return out


def jdump(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, indent=1).encode("utf-8")


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def git(repo: Path, *args: str, check=True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "safe.directory=*", "-C", str(repo), *args],
                          capture_output=True, check=check)


def GH_RUN(cmd: list):
    """gh cagrisi; kod sinamasinda degistirilebilir (indirme olmadan sinama)."""
    return subprocess.run(cmd, capture_output=True)


def git_show(repo: Path, commit: str, path: str) -> bytes:
    r = git(repo, "show", f"{commit}:{path}", check=False)
    if r.returncode != 0:
        raise BuildError(f"git: {path} commit {commit[:10]} icinde yok")
    return r.stdout


def git_exists(repo: Path, commit: str, path: str) -> bool:
    return git(repo, "cat-file", "-e", f"{commit}:{path}", check=False).returncode == 0


def resolve_commit(repo: Path, c: str) -> str:
    r = git(repo, "rev-parse", "--verify", f"{c}^{{commit}}", check=False)
    if r.returncode != 0:
        raise BuildError(f"commit cozulemedi: {c}")
    return r.stdout.decode().strip()


class AccessLog:
    """runs/drive_paket_v1/access_log.jsonl: yol, rol, bolme, sha. Deger yazilmaz.
    Her koşu bir baslik kaydiyla baslar: {"baslik": {zaman, commit, kip, betik_sha256}}.
    Kapatildiktan sonra gelen kayitlar dosyayi yeniden acar (kayit kaybolmaz)."""

    def __init__(self, path: Path | None):
        self.path = path
        self.n = 0
        self.fh = None
        if path is not None:
            if path.parent.name == "runs" and path.name.endswith(".log"):
                raise BuildError("gunluk 'runs/' kokune *.log yazilamaz (Y deseniyle cakisir); "
                                 "gunlukler yalniz runs/drive_paket_v1/ altina")
            path.parent.mkdir(parents=True, exist_ok=True)
            self._open()

    def _open(self):
        self.fh = open(self.path, "a", encoding="utf-8", newline="\n")

    def _write(self, obj):
        if self.path is None:
            return
        if self.fh is None:
            self._open()
        self.fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.fh.flush()

    def header(self, commit: str, kip: str):
        self._write({"baslik": {"zaman": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                "commit": commit, "kip": kip,
                                "betik_sha256": sha256_file(Path(__file__).resolve())}})

    def add(self, yol: str, rol: str, bolme: str, sha):
        assert rol in ("copy", "filter", "structural-check", "hash")
        self.n += 1
        self._write({"yol": yol, "rol": rol, "bolme": bolme, "sha": sha})

    def close(self):
        if self.fh:
            self.fh.close()
            self.fh = None


# --------------------------------------------------------------------------- yapilandirma
@dataclasses.dataclass
class K4Spec:
    path: str
    src: str            # 'release' | 'git'
    typ: str            # constants | norm_train | text | graph_static
    sema: str | None = None   # ajan/sema/ altindaki ad (yalniz sema dosyalari)


@dataclasses.dataclass
class SysCfg:
    name: str
    release_list: str
    release_total: int
    expected_release_counts: dict
    n_groups: int
    split_counts: dict
    map_files: list              # [(yol, sha)] ana, ek  (git, commit C)
    g_patterns: list             # tam eslesen regex, tek yakalama grubu = grup
    x_exact: list | None         # IEEE14: acik X listesi
    x_special_prefix: str | None  # IEEE39: gecersiz klasor on eki
    x_special_expected: int | None
    x_other_expected: int | None
    k2_runs: list                # [(run_dir, 'git'|'release')]
    k2_expected: dict            # {(run, ad): satir} ya da {}
    k2_ext_names: tuple          # (labels.json, points.json, s4_cct.jsonl)
    k4: list
    constants_keys: int
    core_zip_of: object          # path -> release zip adi (plan hedefi)
    card_file: str               # veri karti (SHA §7)
    restricted: list             # [(tag, asset)]
    git_n_expected: dict         # {'K2':..,'K2b':..,'K4':..}


K2_NAMES = ("labels.json", "points.json", "s4_cct.jsonl")
K2B_NAME = "split_assignment.json"


def g_patterns(items):
    out = []
    for folder, stem, ext in items:
        out.append(rf"{re.escape(folder)}/{re.escape(stem)}_g(\d+)\.{ext}")
    return out


def real_profile() -> dict:
    c14 = SysCfg(
        name="ieee14", release_list="release_sha256_ieee14_v2.json", release_total=847,
        expected_release_counts={"G": 840, "X": 7},
        n_groups=120, split_counts={"train": 72, "val": 18, "cal": 12, "test": 18},
        map_files=[("runs/full_v1/split_assignment.json",
                    "d7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f"),
                   ("on_kayit/split_assignment_ext.json",
                    "a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5")],
        g_patterns=g_patterns([
            ("runs/static_a_0411896d", "records", "npz"),
            ("runs/static_b_0411896d", "records", "npz"),
            ("runs/static_b_0411896d", "attack_log", "jsonl"),
            ("runs/ieee14_graph_v1", "graph_records_sa", "npz"),
            ("runs/ieee14_graph_v1", "graph_records_sb", "npz"),
            ("runs/ieee14_localization_v1", "labels_loc_sa", "npz"),
            ("runs/ieee14_localization_v1", "labels_loc_sb", "npz")]),
        x_exact=["runs/static_a_0411896d/features_primary.npz",
                 "runs/static_b_0411896d/features_primary.npz",
                 "runs/static_a_0411896d/t13b_repro_records.npz",
                 "runs/static_b_0411896d/t13b_repro_records.npz",
                 "runs/static_b_0411896d/attack_log.jsonl",
                 "runs/ieee14_join_v1/join_table.npz",
                 "runs/ieee14_strata_v1/strata_ids.npz"],
        x_special_prefix=None, x_special_expected=None, x_other_expected=None,
        k2_runs=[("runs/full_v1", "git"), ("runs/full_v1_ext_1342feda", "git")],
        k2_expected={("runs/full_v1", "points.json"): 1800, ("runs/full_v1", "labels.json"): 1550,
                     ("runs/full_v1", "s4_cct.jsonl"): 1550,
                     ("runs/full_v1_ext_1342feda", "points.json"): 1800,
                     ("runs/full_v1_ext_1342feda", "labels.json"): 1550,
                     ("runs/full_v1_ext_1342feda", "s4_cct.jsonl"): 1550},
        k2_ext_names=K2_NAMES,
        k4=[K4Spec("runs/ieee14_graph_v1/graph_static.npz", "git", "graph_static"),
            K4Spec("runs/ieee14_graph_v1/channel_map.json", "git", "text"),
            K4Spec("runs/ieee14_graph_v1/graph_schema_1.0.json", "git", "text", "ieee14_graph_schema_1.0.json"),
            K4Spec("runs/ieee14_graph_v1/norm_train.json", "git", "norm_train"),
            K4Spec("runs/ieee14_localization_v1/schema.json", "git", "text", "ieee14_localization_schema.json"),
            K4Spec("runs/static_a_0411896d/constants.json", "git", "constants"),
            K4Spec("runs/static_b_0411896d/constants.json", "git", "constants"),
            K4Spec("feature_schema.json", "git", "text", "feature_schema.json"),
            K4Spec("feature_schema_1.3.0.json", "git", "text", "feature_schema_1.3.0.json")],
        constants_keys=50,
        core_zip_of=lambda p: "ieee14_v2.zip",
        card_file="VERI_KARTI_IEEE14.md",
        restricted=[("data-ieee14-v2", "ieee14_v2.zip")],
        git_n_expected={"K2": 6, "K2b": 2, "K4": 9})
    c39 = SysCfg(
        name="ieee39", release_list="release_sha256_ieee39_v1.json", release_total=1092,
        expected_release_counts={"G": 840, "K2": 6, "K2b": 2, "K4": 7, "X": 237},
        n_groups=120, split_counts={"train": 72, "val": 18, "cal": 12, "test": 18},
        map_files=[("on_kayit/split_assignment_ieee39.json",
                    "6c414cea1adae8c41b2e0360e9ed943441c25f4184d7c3b17808f1c2e9910c17"),
                   ("on_kayit/split_assignment_ieee39_ext.json",
                    "0b7340f830fb90285a99600fdbe821df99481bad66acf9624da4fcb0a2505f04")],
        g_patterns=g_patterns([
            ("runs/ieee39_static_a_88d748d4", "records", "npz"),
            ("runs/ieee39_static_b_88d748d4", "records", "npz"),
            ("runs/ieee39_static_b_88d748d4", "attack_log", "jsonl"),
            ("runs/ieee39_graph_v1_88d748d4", "graph_records_sa", "npz"),
            ("runs/ieee39_graph_v1_88d748d4", "graph_records_sb", "npz"),
            ("runs/ieee39_localization_v1", "labels_loc_sa", "npz"),
            ("runs/ieee39_localization_v1", "labels_loc_sb", "npz")]),
        x_exact=None,
        x_special_prefix="runs/ieee39_static_a_1e2ab319/", x_special_expected=131,
        x_other_expected=106,
        k2_runs=[("runs/ieee39_full_v1", "release"), ("runs/ieee39_full_v1_ext_297bb456", "release")],
        k2_expected={("runs/ieee39_full_v1", "points.json"): 1800,
                     ("runs/ieee39_full_v1", "labels.json"): 1550,
                     ("runs/ieee39_full_v1", "s4_cct.jsonl"): 4641,
                     ("runs/ieee39_full_v1_ext_297bb456", "points.json"): 1800,
                     ("runs/ieee39_full_v1_ext_297bb456", "labels.json"): 1550,
                     ("runs/ieee39_full_v1_ext_297bb456", "s4_cct.jsonl"): 4637},
        k2_ext_names=K2_NAMES,
        k4=[K4Spec("runs/ieee39_graph_v1_88d748d4/graph_static.npz", "release", "graph_static"),
            K4Spec("runs/ieee39_graph_v1_88d748d4/channel_map.json", "release", "text"),
            K4Spec("runs/ieee39_graph_v1_88d748d4/graph_schema_1.0.json", "release", "text", "ieee39_graph_schema_1.0.json"),
            K4Spec("runs/ieee39_graph_v1_88d748d4/norm_train.json", "release", "norm_train"),
            K4Spec("runs/ieee39_localization_v1/schema.json", "release", "text", "ieee39_localization_schema.json"),
            K4Spec("runs/ieee39_static_a_88d748d4/constants.json", "release", "constants"),
            K4Spec("runs/ieee39_static_b_88d748d4/constants.json", "release", "constants"),
            K4Spec("feature_schema_ieee39.json", "git", "text", "feature_schema_ieee39.json"),
            K4Spec("feature_schema_ieee39_1.3.0.json", "git", "text", "feature_schema_ieee39_1.3.0.json")],
        constants_keys=56,
        core_zip_of=lambda p: ("ieee39_v1_static_b.zip"
                               if p.startswith("runs/ieee39_static_b_88d748d4/") else "ieee39_v1_core.zip"),
        card_file="VERI_KARTI_IEEE39.md",
        restricted=[("data-ieee39-v1", "ieee39_v1_core.zip"), ("data-ieee39-v1", "ieee39_v1_static_b.zip")],
        git_n_expected={"K2": 0, "K2b": 0, "K4": 2})
    return {"ieee14": c14, "ieee39": c39}


# --------------------------------------------------------------------------- baglam
class Ctx:
    def __init__(self, repo: Path, commit: str, profile: dict, log: AccessLog,
                 groups: dict | None = None, kod_sinamasi: bool = False, kip: str = "belirsiz"):
        self.repo = repo
        self.commit = commit
        self.profile = profile
        self.log = log
        self.groups = groups          # {'ieee14': {2,3}, ...} ya da None
        self.kod_sinamasi = kod_sinamasi
        self.releases = {}            # sistem -> {yol: sha}
        self.smaps = {}               # sistem -> {grup: bolme}
        self.rows = {}                # sistem -> [satir]
        self.run_groups = {}          # (sistem, run) -> {grup}
        self.map_runs = {}            # sistem -> [ana koşu grup kumesi, ek koşu grup kumesi]
        self.kip = kip
        self.log.header(commit, kip)


def load_release_lists(ctx: Ctx):
    for name, cfg in ctx.profile.items():
        p = ctx.repo / cfg.release_list
        if not p.is_file():
            raise BuildError(f"release listesi yok: {cfg.release_list}")
        ctx.releases[name] = json.loads(p.read_text(encoding="utf-8"))


def load_split_maps(ctx: Ctx):
    """Bolme haritalari commit C'den (git show); SHA kart 3a degerleriyle eslesmeli (D0)."""
    for name, cfg in ctx.profile.items():
        smap = {}
        ctx.map_runs[name] = []
        for path, want in cfg.map_files:
            mset = set()
            b = git_show(ctx.repo, ctx.commit, path)
            got = sha256_bytes(b)
            ctx.log.add(path, "hash", "harita", got)
            if got != want:
                raise BuildError(f"bolme haritasi SHA uyusmuyor: {path}")
            for it in json.loads(b):
                g, sp = it["group_id"], it["split"]
                if sp not in SPLIT_LABELS:
                    raise BuildError(f"{path}: grup {g} bilinmeyen bolme")
                if g in smap:
                    raise BuildError(f"{path}: grup {g} yinelenen")
                smap[g] = sp
                mset.add(g)
            ctx.map_runs[name].append(mset)
        if sorted(smap) != list(range(cfg.n_groups)):
            raise BuildError(f"{cfg.name}: harita grup kumesi 0..{cfg.n_groups - 1} degil")
        counts = {s: sum(1 for v in smap.values() if v == s) for s in SPLIT_LABELS}
        if counts != cfg.split_counts:
            raise BuildError(f"{cfg.name}: bolme sayilari {counts} beklenen {cfg.split_counts} degil")
        ctx.smaps[name] = smap


# --------------------------------------------------------------------------- siniflandirma
def _row(path, source, cls, system, **kw):
    r = {"path": path, "source": source, "cls": cls, "system": system,
         "group": None, "split": None, "run": None, "fname": None}
    r.update(kw)
    return r


def classify_system(ctx: Ctx, cfg: SysCfg) -> list:
    rel = ctx.releases[cfg.name]
    smap = ctx.smaps[cfg.name]
    g_rx = [re.compile(p) for p in cfg.g_patterns]
    exact = {}  # release'te tablo sinifi olan tekil dosyalar
    for run, src in cfg.k2_runs:
        if src == "release":
            for n in cfg.k2_ext_names:
                exact[f"{run}/{n}"] = ("K2", run, n)
            exact[f"{run}/{K2B_NAME}"] = ("K2b", run, K2B_NAME)
    for k in cfg.k4:
        if k.src == "release":
            exact[k.path] = ("K4", k)
    rows = []
    g_groups = [set() for _ in g_rx]
    x_special = 0
    x_other = 0
    for path in sorted(rel):
        hit = None
        for i, rx in enumerate(g_rx):
            m = rx.fullmatch(path)
            if m:
                hit = (i, int(m.group(1)))
                break
        if hit:
            i, g = hit
            if g not in smap:
                raise BuildError(f"tabloda olmayan grup numarasi: {path}")
            if g in g_groups[i]:
                raise BuildError(f"yinelenen G dosyasi: {path}")
            g_groups[i].add(g)
            rows.append(_row(path, "release", "G", cfg.name, group=g, split=smap[g]))
        elif path in exact:
            e = exact[path]
            if e[0] == "K4":
                rows.append(_row(path, "release", "K4", cfg.name, k4=e[1]))
            else:
                rows.append(_row(path, "release", e[0], cfg.name, run=e[1], fname=e[2]))
        elif cfg.x_exact is not None:
            if path in cfg.x_exact:
                rows.append(_row(path, "release", "X", cfg.name))
            else:
                raise BuildError(f"{cfg.name}: tabloda olmayan release dosyasi: {path}")
        else:
            if re.search(r"_g\d+\.", path) and not path.startswith(cfg.x_special_prefix):
                raise BuildError(f"{cfg.name}: tabloda olmayan grup basina dosya: {path}")
            if path.startswith(cfg.x_special_prefix):
                x_special += 1
            else:
                x_other += 1
            rows.append(_row(path, "release", "X", cfg.name))
    for i, s in enumerate(g_groups):
        if s != set(range(cfg.n_groups)):
            raise BuildError(f"{cfg.name}: G deseni {i} grup kumesi eksik/fazla ({len(s)})")
    missing = [p for p in exact if p not in rel]
    if missing:
        raise BuildError(f"{cfg.name}: tabloda adi gecen release dosyasi listede yok: {missing[0]}")
    if cfg.x_exact is not None:
        absent = [p for p in cfg.x_exact if p not in rel]
        if absent:
            raise BuildError(f"{cfg.name}: acik X dosyasi release'te yok: {absent[0]}")
    else:
        if x_special != cfg.x_special_expected:
            raise BuildError(f"{cfg.name}: gecersiz klasor X sayisi {x_special} != {cfg.x_special_expected}")
        if x_other != cfg.x_other_expected:
            raise BuildError(f"{cfg.name}: diger X sayisi {x_other} != {cfg.x_other_expected}")
    # git kaynakli dosyalar (yalniz adi gecenler)
    for run, src in cfg.k2_runs:
        if src == "git":
            for n in cfg.k2_ext_names:
                rows.append(_row(f"{run}/{n}", "git", "K2", cfg.name, run=run, fname=n))
            rows.append(_row(f"{run}/{K2B_NAME}", "git", "K2b", cfg.name, run=run, fname=K2B_NAME))
    for k in cfg.k4:
        if k.src == "git":
            rows.append(_row(k.path, "git", "K4", cfg.name, k4=k))
    for r in rows:
        if r["source"] == "git" and not git_exists(ctx.repo, ctx.commit, r["path"]):
            raise BuildError(f"{cfg.name}: git dosyasi commit icinde yok: {r['path']}")
    # sayim denetimi
    rc = {}
    for r in rows:
        if r["source"] == "release":
            rc[r["cls"]] = rc.get(r["cls"], 0) + 1
    if len(rel) != cfg.release_total:
        raise BuildError(f"{cfg.name}: release toplami {len(rel)} != {cfg.release_total}")
    if sum(rc.values()) != cfg.release_total or rc != cfg.expected_release_counts:
        raise BuildError(f"{cfg.name}: sinif sayilari {rc} != beklenen {cfg.expected_release_counts}")
    gc = {}
    for r in rows:
        if r["source"] == "git":
            gc[r["cls"]] = gc.get(r["cls"], 0) + 1
    for cls, want in cfg.git_n_expected.items():
        if gc.get(cls, 0) != want:
            raise BuildError(f"{cfg.name}: git {cls} sayisi {gc.get(cls, 0)} != {want}")
    return rows


def classify_all(ctx: Ctx):
    load_release_lists(ctx)
    load_split_maps(ctx)
    for name, cfg in ctx.profile.items():
        ctx.rows[name] = classify_system(ctx, cfg)


def archive_names(name: str, which: str):
    nm = ARCH[which][0]
    return f"{name}_{nm}.zip", f"{name}_{nm}"


def targets_of(ctx: Ctx, cfg: SysCfg, r: dict) -> str:
    n = cfg.name
    if r["cls"] == "G":
        sp = r["split"]
        if sp in ("train", "val"):
            z, root = archive_names(n, "ed")
            return f"veri/{z}!{root}/{r['path']}"
        if sp == "cal":
            z, root = archive_names(n, "cal")
            return f"veri/{z}!{root}/{r['path']}"
        return "- (test: ekip arsivlerine girmez)"
    if r["cls"] in ("K2", "K2b"):
        outs = []
        for w in ("ed", "cal"):
            z, root = archive_names(n, w)
            outs.append(f"veri/{z}!{root}/{derived_rel(r['path'], w)}")
        return " | ".join(outs)
    if r["cls"] == "K4":
        outs = []
        for w in ("ed", "cal"):
            z, root = archive_names(n, w)
            outs.append(f"veri/{z}!{root}/{r['path']}")
        return " | ".join(outs)
    if r["source"] == "release":
        return f"KISITLI_tam_veri/{cfg.core_zip_of(r['path'])} (release; ekip arsivlerine girmez)"
    return f"commit {ctx.commit[:10]} (git; ekip arsivlerine girmez)"


def derived_rel(path: str, which: str) -> str:
    stem, ext = os.path.splitext(path)
    return f"{stem}.{ARCH[which][0]}{ext}"


def cmd_plan(ctx: Ctx, out=sys.stdout) -> dict:
    classify_all(ctx)
    summary = {}
    out.write("# kart: " + CARD + f"; commit {ctx.commit}\n")
    out.write("yol\tkaynak\tsinif\thedef\n")
    for name, cfg in ctx.profile.items():
        rows = ctx.rows[name]
        for r in rows:
            out.write(f"{r['path']}\t{r['source']}\t{r['cls']}\t{targets_of(ctx, cfg, r)}\n")
        rc = {}
        for r in rows:
            key = (r["source"], r["cls"])
            rc[key] = rc.get(key, 0) + 1
        n_git_tree = len(git(ctx.repo, "ls-tree", "-r", "--name-only", ctx.commit).stdout.splitlines())
        summary[name] = {
            "release_toplam": cfg.release_total,
            "release_sinif": {c: n for (s, c), n in sorted(rc.items()) if s == "release"},
            "git_adi_gecen": {c: n for (s, c), n in sorted(rc.items()) if s == "git"},
        }
        out.write(f"# TOPLAM {name}: release {cfg.release_total} dosya = "
                  + ", ".join(f"{c} {n}" for c, n in summary[name]["release_sinif"].items())
                  + "; git adi gecen "
                  + ", ".join(f"{c} {n}" for c, n in summary[name]["git_adi_gecen"].items())
                  + "\n")
    out.write(f"# git agaci toplam dosya (commit {ctx.commit[:10]}): {n_git_tree}; "
              "adi gecmeyen git dosyalari X (ekip arsivlerine girmez)\n")
    out.write("# DURUM: tablo toplamlari ve sinif sayilari tutuyor; tabloda olmayan release dosyasi yok\n")
    # yerel dosyalar (kart 8.3): git'te ve release'te olmayan dosyalar; fail-closed
    loc = classify_local_repo(ctx.repo, ctx.releases)
    for pth in sorted(loc["siniflar"]):
        cls, desen, _why = loc["siniflar"][pth]
        hedef = ("KISITLI_tam_veri/yerel_ekler.zip!yerel_ekler/" + pth if cls == "Y" else
                 "KISITLI_tam_veri/ (release zip'inin yerel kopyasi; SHA veri karti §7 ile esit olmali)"
                 if cls == "XR" else "- (pakete girmez; manifestte yol/SHA/gerekce)")
        out.write(f"{pth}\tyerel\t{cls}\t{hedef}\n")
    out.write(f"# YEREL sayilar: {loc['sayilar']} (beklenen Y {LOCAL_EXPECTED['Y']}, XS {LOCAL_EXPECTED['XS']} "
              f"+ uretimde artan, XR {LOCAL_EXPECTED['XR']}); release listelerinden dislanan {loc['dislanan_release']}\n")
    summary["yerel"] = loc["sayilar"]
    return summary


# --------------------------------------------------------------------------- kaynak okuma
def load_release_file(ctx: Ctx, system: str, path: str, bolme: str) -> tuple[bytes, str]:
    p = ctx.repo / path
    if not p.is_file():
        raise BuildError(f"release dosyasi diskte yok: {path}")
    data = p.read_bytes()
    sha = sha256_bytes(data)
    ctx.log.add(path, "hash", bolme, sha)
    if sha != ctx.releases[system][path]:
        raise BuildError(f"release SHA uyusmuyor: {path}")
    return data, sha


def load_source(ctx: Ctx, r: dict, bolme: str) -> tuple[bytes, str]:
    if r["source"] == "release":
        return load_release_file(ctx, r["system"], r["path"], bolme)
    data = git_show(ctx.repo, ctx.commit, r["path"])
    sha = sha256_bytes(data)
    ctx.log.add(r["path"], "hash", bolme, sha)
    return data, sha


# --------------------------------------------------------------------------- sizinti taramasi
def leak_scan(path: str, data: bytes, forbidden: set, allow_gid_forbidden: bool = False):
    """Metin turevlerinde yasakli grup belirteci (g<N>_ ya da "group_id": N) taramasi.
    Yalniz kimlik ve konum yazilir."""
    t = data.decode("utf-8", errors="replace")
    for m in TOKEN_RE.finditer(t):
        if int(m.group(1)) in forbidden:
            raise BuildError(f"{path}: yasakli grup belirteci g{m.group(1)}_ (konum {m.start()})")
    if not allow_gid_forbidden:
        for m in GID_RE.finditer(t):
            if int(m.group(1)) in forbidden:
                raise BuildError(f"{path}: yasakli group_id {m.group(1)} (konum {m.start()})")


def groups_of(smap: dict, which: set) -> set:
    return {g for g, s in smap.items() if s in which}


# --------------------------------------------------------------------------- K2 suzme
def _group_of_id(s: str, where: str) -> int:
    m = GROUP_KEY_RE.match(s)
    if not m:
        raise BuildError(f"{where}: kimlik grup oneki tasimiyor")
    return int(m.group(1))


def _new_stats(ids=False) -> dict:
    st = {"parent": 0, "train": 0, "val": 0, "cal": 0, "test_atlanan": 0,
          "altkume_disi": 0, "cal_yazilmayan": 0, "kept_ed": 0, "kept_cal": 0}
    if ids:
        st["ids_ed"] = []
        st["ids_cal"] = []
    return st


def _route(sp: str, g: int, keep, st: dict):
    """Satirin hedef turevini dondurur ('ed' | 'cal' | None) ve sayaclari gunceller.
    keep=None: tam uretim. keep=kume: kod sinamasi; yalniz listedeki (train) gruplarin satirlari
    .egitim_dogrulama turevine yazilir, kalibrasyon satirlari hicbir arsive yazilmaz."""
    if sp == "test":
        st["test_atlanan"] += 1
        return None
    st[sp] += 1
    if keep is None:
        return "ed" if sp in ("train", "val") else "cal"
    if sp == "cal":
        st["cal_yazilmayan"] += 1
        return None
    if g in keep:
        return "ed"
    st["altkume_disi"] += 1
    return None


def filter_dict(data: bytes, smap: dict, run_groups: set, path: str, keep=None):
    d = json.loads(data.decode("utf-8"))
    if not isinstance(d, dict):
        raise BuildError(f"{path}: ust duzey sozluk degil")
    ed, cal = {}, {}
    st = _new_stats(ids=True)
    for i, (k, v) in enumerate(d.items()):
        st["parent"] += 1
        g = _group_of_id(k, f"{path} oge {i}")
        if g not in run_groups:
            raise BuildError(f"{path}: oge {i} grup {g} kosunun grup kumesinde degil")
        sp = smap[g]
        if not isinstance(v, dict) or v.get("group_id") != g or v.get("split") != sp:
            raise BuildError(f"{path}: oge {i} (grup {g}) group_id/split tutarsiz")
        w = _route(sp, g, keep, st)
        if w == "ed":
            ed[k] = v
            st["ids_ed"].append(k)
        elif w == "cal":
            cal[k] = v
            st["ids_cal"].append(k)
    st["kept_ed"], st["kept_cal"] = len(ed), len(cal)
    return jdump(ed), jdump(cal), st


def filter_points(data: bytes, smap: dict, run_groups: set, path: str, keep=None):
    d = json.loads(data.decode("utf-8"))
    if not isinstance(d, dict) or list(d.keys()) != ["points"]:
        raise BuildError(f"{path}: ust duzey alanlar yalniz 'points' degil (X'e alinmali, kart yeniden gate)")
    ed, cal = [], []
    st = _new_stats()
    for i, p in enumerate(d["points"]):
        st["parent"] += 1
        op = p.get("op_id") if isinstance(p, dict) else None
        if not isinstance(op, str):
            raise BuildError(f"{path}: oge {i} op_id yok")
        g = _group_of_id(op, f"{path} oge {i}")
        if g not in run_groups:
            raise BuildError(f"{path}: oge {i} grup {g} kosunun grup kumesinde degil")
        sp = smap[g]
        if p.get("group_id") != g or p.get("split") != sp:
            raise BuildError(f"{path}: oge {i} (grup {g}) group_id/split tutarsiz")
        if "parent_id" in p:
            if _group_of_id(str(p["parent_id"]), f"{path} oge {i}") != g:
                raise BuildError(f"{path}: oge {i} (grup {g}) parent_id baska grupta")
        w = _route(sp, g, keep, st)
        if w == "ed":
            ed.append(p)
        elif w == "cal":
            cal.append(p)
    st["kept_ed"], st["kept_cal"] = len(ed), len(cal)
    return jdump({"points": ed}), jdump({"points": cal}), st


def filter_jsonl(data: bytes, smap: dict, run_groups: set, path: str, keep=None):
    ed, cal = [], []
    st = _new_stats(ids=True)
    for i, line in enumerate(split_lines_keep(data)):
        if not line.strip():
            raise BuildError(f"{path}: satir {i} bos")
        st["parent"] += 1
        m = JSONL_KEY_RE.search(line)   # yalniz kimlik alani ('key') ayristirilir
        if not m:
            raise BuildError(f"{path}: satir {i} 'key' alani bulunamadi")
        key = m.group(1).decode("utf-8")
        op = key.split("|", 1)[0]
        g = _group_of_id(op, f"{path} satir {i}")
        if g not in run_groups:
            raise BuildError(f"{path}: satir {i} grup {g} kosunun grup kumesinde degil")
        sp = smap[g]
        w = _route(sp, g, keep, st)
        if w == "ed":
            ed.append(line)
            st["ids_ed"].append(op)
        elif w == "cal":
            cal.append(line)
            st["ids_cal"].append(op)
    st["kept_ed"], st["kept_cal"] = len(ed), len(cal)
    return b"".join(ed), b"".join(cal), st


def filter_k2b(data: bytes, smap: dict, path: str):
    items = json.loads(data.decode("utf-8"))
    if not isinstance(items, list):
        raise BuildError(f"{path}: dizi degil")
    out = {"ed": [], "cal": []}
    st = {"parent": 0, "train": 0, "val": 0, "cal": 0, "test_atlanan": 0, "test_karartilan": 0}
    for i, it in enumerate(items):
        st["parent"] += 1
        g = it.get("group_id")
        if g not in smap or it.get("split") != smap[g]:
            raise BuildError(f"{path}: oge {i} group_id/split harita ile tutarsiz")
        sp = smap[g]
        hidden = {"group_id": g, "band": it["band"], "split": sp}
        for w in ("ed", "cal"):
            out[w].append(it if sp in VISIBLE[w] else hidden)
        if sp == "test":
            st["test_karartilan"] += 1
            st["test_atlanan"] += 1
        else:
            st[sp] += 1
    return jdump(out["ed"]), jdump(out["cal"]), st


# --------------------------------------------------------------------------- K4 yapisal denetim
def _walk(o, fn, path=""):
    fn(o, path)
    if isinstance(o, dict):
        for k, v in o.items():
            _walk(v, fn, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _walk(v, fn, f"{path}[{i}]")


def check_k4(ctx: Ctx, cfg: SysCfg, spec: K4Spec, data: bytes) -> dict:
    smap = ctx.smaps[cfg.name]
    train = groups_of(smap, {"train"})
    forbid = groups_of(smap, {"cal", "test"})
    info = {}
    path = spec.path
    gid_digits = {str(i) for i in range(cfg.n_groups)}

    def err(msg):
        raise BuildError(f"K4 yapisal denetim FAIL {path}: {msg}")

    if spec.typ == "graph_static":
        import numpy as np
        import io
        expect = ["edge_attr", "edge_attr_names", "edge_index", "gen_bus", "line_idx",
                  "node_attr", "node_attr_names", "ref_bus", "zi_buses", "zi_channels"]
        z = np.load(io.BytesIO(data), allow_pickle=False)
        names = sorted(z.files)
        if names != expect:
            err(f"diziler {names} beklenen 10 dizi degil")
        for n in names:
            a = z[n]
            if a.dtype.kind == "U":
                for s in a.ravel().tolist():
                    mm = TOKEN_RE.search(str(s))
                    if mm and int(mm.group(1)) in forbid:
                        err(f"dizgi dizisi {n} grup belirteci tasiyor")
        info["diziler"] = names
        return info
    t = data.decode("utf-8")
    for m in TOKEN_RE.finditer(t):
        if int(m.group(1)) in forbid:
            err(f"yasakli grup belirteci g{m.group(1)}_ (konum {m.start()})")
    for m in GID_RE.finditer(t):
        err(f"group_id belirteci (konum {m.start()})")
    if spec.typ == "text":
        json.loads(t)
        return info
    d = json.loads(t)
    if spec.typ == "norm_train":
        gs = d.get("groups")
        if not isinstance(gs, list) or not set(gs) <= train:
            err("groups egitim kumesinin alt kumesi degil")
        if not str(d.get("scope", "")).startswith("S-a train only"):
            err("scope 'S-a train only' ile baslamiyor")
        return info
    if spec.typ == "constants":
        if not isinstance(d, dict) or len(d) != cfg.constants_keys:
            err(f"ust duzey anahtar sayisi {len(d)} != {cfg.constants_keys}")
        info["anahtarlar"] = list(d.keys())

        def chk(o, p):
            if isinstance(o, dict) and o:
                ks = set(o.keys())
                if ks <= gid_digits:
                    name = p.rsplit("/", 1)[-1]
                    if p.count("/") != 1 or name not in ALLOWED_GROUP_MAPS:
                        err(f"izin listesi disi grup anahtarli sozluk: {p or '/'}")
                    for k2, v in o.items():
                        if name == "group_splits":
                            if v not in SPLIT_LABELS:
                                err(f"{name}: deger bolme etiketi degil")
                        elif isinstance(v, bool) or not isinstance(v, int):
                            err(f"{name}: deger tam sayi (bant/sayim) degil")
                if "group_id" in ks:
                    err(f"group_id anahtari: {p}")
            if isinstance(o, str) and TOKEN_RE.search(o):
                err(f"grup belirteci tasiyan metin: {p}")

        _walk(d, chk)
        for k, v in d.items():
            if k in ALLOWED_GROUP_MAPS:
                continue
            if isinstance(v, (list, dict)) and len(v) == cfg.n_groups:
                err(f"{k}: uzunluk grup sayisina esit (bolme basina deger listesi olabilir)")
        return info
    err("bilinmeyen K4 turu")


# --------------------------------------------------------------------------- girdi / zip
class Entry:
    def __init__(self, arc, data, src_path, src_kind, cls, splits, extra=None):
        self.arc = arc
        self.data = data
        self.src_path = src_path
        self.src_kind = src_kind
        self.cls = cls
        self.splits = splits
        self.extra = extra or {}
        self.sha = sha256_bytes(data) if data is not None else None
        self.size = len(data) if data is not None else None


def entry_to_manifest(e: Entry) -> dict:
    d = {"arsiv_ici_yol": e.arc, "kaynak_yolu": e.src_path, "kaynak_turu": e.src_kind,
         "sinif": e.cls, "bolme_kumesi": e.splits, "sha256": e.sha, "boyut": e.size}
    d.update(e.extra)
    return d


def write_zip(path: Path, entries: list):
    tmp = path.with_name(path.name + ".part")
    if tmp.exists():
        tmp.unlink()
    arcs = [e.arc for e in entries]
    if len(set(arcs)) != len(arcs):
        raise BuildError(f"{path.name}: yinelenen arsiv yolu")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for e in sorted(entries, key=lambda x: x.arc):
            zi = zipfile.ZipInfo(e.arc, date_time=ZIP_DATE)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3
            zi.external_attr = 0o100644 << 16
            zf.writestr(zi, e.data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=ZIP_LEVEL)
    os.replace(tmp, path)


# --------------------------------------------------------------------------- build
def build_system(ctx: Ctx, cfg: SysCfg) -> dict:
    smap = ctx.smaps[cfg.name]
    rows = ctx.rows[cfg.name]
    sel = ctx.groups.get(cfg.name) if ctx.groups else None
    forbid = {"ed": groups_of(smap, {"cal", "test"}), "cal": groups_of(smap, {"test"})}
    entries = {"ed": [], "cal": []}
    stats = {"g_test_dokunulmadi": 0, "g_altkume_disi": 0, "k2": {}, "k4": {}}
    roots = {w: archive_names(cfg.name, w)[1] for w in ("ed", "cal")}
    # kosu grup kumeleri: K2b ebeveynlerinden
    k2b_rows = {r["run"]: r for r in rows if r["cls"] == "K2b"}
    k2b_cache = {}
    for run, r in k2b_rows.items():
        data, psha0 = load_source(ctx, r, "karisik")
        k2b_cache[run] = (data, psha0)
        ctx.run_groups[(cfg.name, run)] = {it["group_id"] for it in json.loads(data.decode("utf-8"))}
    for r in rows:
        cls = r["cls"]
        if cls == "G":
            g, sp = r["group"], r["split"]
            if sp == "test":
                stats["g_test_dokunulmadi"] += 1          # test G dosyasina dokunulmaz
                continue
            if sel is not None and g not in sel:
                stats["g_altkume_disi"] += 1
                continue
            data, sha = load_release_file(ctx, cfg.name, r["path"], sp)
            w = "ed" if sp in ("train", "val") else "cal"
            ctx.log.add(r["path"], "copy", sp, sha)
            entries[w].append(Entry(f"{roots[w]}/{r['path']}", data, r["path"], "release", "G", [sp]))
        elif cls == "K4":
            spec = r["k4"]
            data, sha = load_source(ctx, r, "-")
            info = check_k4(ctx, cfg, spec, data)
            ctx.log.add(r["path"], "structural-check", "-", sha)
            ctx.log.add(r["path"], "copy", "-", sha)
            for w in ("ed", "cal"):
                ex = {"yapisal_denetim": "gecti"}
                ex.update({k: v for k, v in info.items()})
                entries[w].append(Entry(f"{roots[w]}/{r['path']}", data, r["path"], r["source"], "K4", [], ex))
            stats["k4"][r["path"]] = info
        elif cls in ("K2", "K2b"):
            run, fname = r["run"], r["fname"]
            if cls == "K2b":
                data, psha = k2b_cache[run]
            else:
                data, psha = load_source(ctx, r, "karisik")
            rg = ctx.run_groups[(cfg.name, run)]
            if cls == "K2b":
                ed_b, cal_b, st = filter_k2b(data, smap, r["path"])
                rule = ("K2b: egitim+dogrulama ogeleri aynen; kalibrasyon ve test ogelerinde yalniz "
                        "group_id/band/split (turev .egitim_dogrulama); kalibrasyon turevinde kalibrasyon da aynen")
            else:
                fn = {"labels.json": filter_dict, "points.json": filter_points,
                      "s4_cct.jsonl": filter_jsonl}[fname]
                ed_b, cal_b, st = fn(data, smap, rg, r["path"], keep=sel)
                rule = ("K2: grubu train/val olan satirlar .egitim_dogrulama, cal olanlar .kalibrasyon turevine; "
                        "test satirlari atlanir; sira korunur")
                if sel is not None:
                    rule += ("; KOD SINAMASI: yalniz listedeki egitim gruplarinin satirlari .egitim_dogrulama "
                             "turevine yazildi, kalibrasyon satirlari hicbir arsive yazilmadi "
                             "(.kalibrasyon turevi bos)")
            want = cfg.k2_expected.get((run, fname)) if cls == "K2" else None
            if want is not None and st["parent"] != want:
                raise BuildError(f"{r['path']}: ebeveyn satir sayisi {st['parent']} != kart D4 {want}")
            if st["parent"] != st["train"] + st["val"] + st["cal"] + st["test_atlanan"]:
                raise BuildError(f"{r['path']}: satir sayilari toplanmiyor")
            for w, b in (("ed", ed_b), ("cal", cal_b)):
                leak_scan(derived_rel(r["path"], w), b, forbid[w],
                          allow_gid_forbidden=(cls == "K2b"))
                if cls == "K2b":
                    # karartilmis ogelerde alpha/lj kalmamali
                    for it in json.loads(b.decode("utf-8")):
                        if it["split"] not in VISIBLE[w] and set(it) != {"group_id", "band", "split"}:
                            raise BuildError(f"{r['path']}: karartma eksik (grup {it['group_id']})")
                own = st.get("kept_ed", 0) if w == "ed" else st.get("kept_cal", 0)
                ex = {"ebeveyn_yolu": r["path"], "ebeveyn_sha256": psha, "kural": rule,
                      "satir_sayilari": {
                          "bu_turev": own if cls == "K2" else st["parent"],
                          "altkume_disi_atlanan": st.get("altkume_disi", 0),
                          "kalibrasyon_yazilmayan": st.get("cal_yazilmayan", 0),
                          "egitim_dogrulama": st["train"] + st["val"], "train": st["train"],
                          "val": st["val"], "kalibrasyon": st["cal"],
                          "ebeveyn_toplam": st["parent"],
                          ("test_karartilan" if cls == "K2b" else "test_atlanan"): st["test_atlanan"]}}
                arc_rel = derived_rel(r["path"], w)
                if arc_rel in ctx.releases[cfg.name] or git_exists(ctx.repo, ctx.commit, arc_rel):
                    raise BuildError(f"{arc_rel}: turev adi kilitli/kaynak bir yolla cakisiyor")
                ctx.log.add(r["path"], "filter", ARCH[w][0], sha256_bytes(b))
                entries[w].append(Entry(f"{roots[w]}/{arc_rel}", b, r["path"], r["source"],
                                        cls, list(VISIBLE[w]) if cls == "K2b" else list(ARCH[w][1]), ex))
            ctx.log.add(r["path"], "filter", "test", None)    # yalniz atlama; deger/sha yok
            stats["k2"][r["path"]] = {k: v for k, v in st.items() if not k.startswith("ids_")}
            stats.setdefault("k2_ids", {})[r["path"]] = {"ed": st.get("ids_ed"), "cal": st.get("ids_cal")}
    # K4 metin turevi sizinti taramasi: grup belirteci yok (yukarida check_k4)
    return {"entries": entries, "stats": stats}


def expected_g_counts(ctx: Ctx, cfg: SysCfg) -> dict:
    smap = ctx.smaps[cfg.name]
    sel = ctx.groups.get(cfg.name) if ctx.groups else None
    n_pat = len(cfg.g_patterns)
    out = {}
    for w, sps in (("ed", ("train", "val")), ("cal", ("cal",))):
        gs = groups_of(smap, set(sps))
        if sel is not None:
            gs = gs & sel
        out[w] = len(gs) * n_pat
    return out


def refuse_overwrite(out: Path, names: list):
    for n in names:
        p = out / n
        if p.exists():
            raise BuildError(f"cikti zaten var, ezilmez: {p}")


def cmd_build(ctx: Ctx, out: Path) -> dict:
    if ctx.groups is not None:
        if not any(x.lower().startswith("codetest") for x in out.parts):
            raise BuildError("--groups yalniz '.../codetest*/...' altindaki cikti dizinine yazilabilir")
        for name, gs in ctx.groups.items():
            if name not in ctx.profile:
                raise BuildError(f"--groups: bilinmeyen sistem {name}")
        if set(ctx.groups) != set(ctx.profile):
            raise BuildError("--groups her sistem icin verilmeli")
    classify_all(ctx)
    if ctx.groups is not None:
        for name, gs in ctx.groups.items():
            if not gs:
                raise BuildError(f"--groups: {name} icin bos grup listesi")
            bad = [g for g in sorted(gs) if g not in ctx.smaps[name] or ctx.smaps[name][g] != "train"]
            if bad:
                raise BuildError(f"--groups: {name} icin egitim (train) grubu olmayan grup(lar): {bad}")
    zips = [f"veri/{archive_names(n, w)[0]}" for n in ctx.profile for w in ("ed", "cal")]
    sema_names = sorted({k.sema for c in ctx.profile.values() for k in c.k4 if k.sema})
    refuse_overwrite(out, zips + ["veri/SHA256SUMS.txt", "ajan/manifest.json"]
                     + [f"ajan/sema/{s}" for s in sema_names])
    (out / "veri").mkdir(parents=True, exist_ok=True)
    (out / "ajan" / "sema").mkdir(parents=True, exist_ok=True)
    # git kapsami temiz mi (bilgi)
    gpaths = sorted({r["path"] for rs in ctx.rows.values() for r in rs if r["source"] == "git"})
    st = git(ctx.repo, "status", "--porcelain", "--", *gpaths, check=False).stdout.decode()
    git_temiz = (st.strip() == "")
    kis, kis_blok = None, None
    kp = out / "KISITLI_tam_veri" / "SHA256SUMS.txt"
    if kp.is_file():      # --kisitli once kosulduysa KISITLI zip SHA'lari, Y ve XR/XS listeleri manifeste girer
        kis = {}
        for ln in kp.read_text(encoding="utf-8").splitlines():
            h, _, nm = ln.partition("  ")
            kis[nm] = h
        kay = getattr(ctx, "kisitli_kayit", None)
        if kay is None or not Path(kay).is_file():
            raise BuildError("KISITLI_tam_veri/SHA256SUMS.txt var ama kisitli kaydi yok (--kisitli-kayit)")
        kd = json.loads(Path(kay).read_text(encoding="utf-8"))
        if kd["commit"] != ctx.commit:
            raise BuildError("kisitli kaydinin commit'i build commit'inden farkli")
        if kd["zip_sha256"] != kis:
            raise BuildError("kisitli kaydi ile KISITLI_tam_veri/SHA256SUMS.txt uyusmuyor")
        for nm, h in kis.items():
            if not (out / "KISITLI_tam_veri" / nm).is_file() or sha256_file(out / "KISITLI_tam_veri" / nm) != h:
                raise BuildError(f"KISITLI_tam_veri/{nm}: SHA256SUMS ile diskteki dosya uyusmuyor")
        if not kd["release_atlandi"] and len(kis) != 5:
            raise BuildError(f"KISITLI SHA256SUMS bes zip listelemeli, {len(kis)} var")
        kis_blok = {"commit": kd["commit"], "release_atlandi": kd["release_atlandi"],
                    "zip_sha256": kd["zip_sha256"], "zip_boyut": kd["zip_boyut"],
                    "zip_kaynak": kd["zip_kaynak"], "yerel": kd["yerel"]}
    manifest = {"kart": CARD, "commit": ctx.commit,
                "uretici": {"betik": "generator/drive_paket.py",
                            "betik_sha256": sha256_file(Path(__file__).resolve()),
                            "python": sys.version, "zlib_derleme": zlib.ZLIB_VERSION,
                            "zlib_calisma": zlib.ZLIB_RUNTIME_VERSION, "zip_sikistirma_duzeyi": ZIP_LEVEL},
                "git_kapsam_temiz": git_temiz,
                "kisitli_zip_sha256": kis,
                "kisitli": kis_blok,
                "kod_sinamasi": (None if not ctx.kod_sinamasi else
                                 {"groups": {k: sorted(v) for k, v in (ctx.groups or {}).items()},
                                  "k2_egitim_dogrulama": "yalniz listedeki egitim gruplarinin satirlari",
                                  "k2_kalibrasyon_turevleri": "bos (kalibrasyon satirlari hicbir arsive yazilmadi)",
                                  "k2b_turevleri": "tum gruplar (karti birebir)"}),
                "arsivler": {}, "sema": [], "kaynak_toplamlari": {}}
    sums = []
    all_stats = {}
    sema_done = {}
    for name, cfg in ctx.profile.items():
        res = build_system(ctx, cfg)
        ex = expected_g_counts(ctx, cfg)
        all_stats[name] = res["stats"]
        manifest["kaynak_toplamlari"][name] = {
            "release_dosya": cfg.release_total, "siniflar": cfg.expected_release_counts,
            "g_test_dokunulmayan_dosya": res["stats"]["g_test_dokunulmadi"],
            "g_altkume_disi_dosya": res["stats"]["g_altkume_disi"]}
        for w in ("ed", "cal"):
            es = res["entries"][w]
            ng = sum(1 for e in es if e.cls == "G")
            if ng != ex[w]:
                raise BuildError(f"{name} {w}: G dosya sayisi {ng} != beklenen {ex[w]}")
            zname, root = archive_names(name, w)
            write_zip(out / "veri" / zname, es)
            zsha = sha256_file(out / "veri" / zname)
            ctx.log.add(f"veri/{zname}", "hash", ARCH[w][0], zsha)
            sums.append((zsha, zname))
            manifest["arsivler"][zname] = {
                "kok": root + "/", "sha256": zsha, "boyut": (out / "veri" / zname).stat().st_size,
                "girdi_sayisi": len(es), "g_dosya_sayisi": ng,
                "girdiler": [entry_to_manifest(e) for e in sorted(es, key=lambda x: x.arc)]}
        for k in cfg.k4:
            if k.sema:
                sema_done[k.sema] = (cfg.name, k)
    # ajan/sema: sema turu K4 dosyalarinin bayt esit kopyalari
    row_by_path = {(n, r["path"]): r for n, rs in ctx.rows.items() for r in rs}
    for sname in sorted(sema_done):
        sysname, k = sema_done[sname]
        r = row_by_path[(sysname, k.path)]
        data, sha = load_source(ctx, r, "-")
        ctx.log.add(k.path, "copy", "-", sha)
        (out / "ajan" / "sema" / sname).write_bytes(data)
        manifest["sema"].append({"ajan_yolu": f"ajan/sema/{sname}", "kaynak_yolu": k.path,
                                 "kaynak_turu": k.src, "sinif": "K4", "sha256": sha, "boyut": len(data)})
    sums.sort(key=lambda x: x[1])
    (out / "veri" / "SHA256SUMS.txt").write_bytes(
        "".join(f"{s}  {n}\n" for s, n in sums).encode("utf-8"))
    (out / "ajan" / "manifest.json").write_bytes(jdump(manifest) + b"\n")
    ctx.log.close()
    return {"manifest": manifest, "stats": all_stats}


# --------------------------------------------------------------------------- kisitli
def expected_restricted_sha(repo: Path, cfg: SysCfg) -> dict:
    t = (repo / cfg.card_file).read_text(encoding="utf-8")
    m = re.search(r"^## 7\. .*?(?=^## \d+\.|\Z)", t, re.S | re.M)
    if not m:
        raise BuildError(f"{cfg.card_file}: §7 bulunamadi")
    sec = m.group(0)
    out = {}
    for tag, asset in cfg.restricted:
        mm = re.search(rf"`{re.escape(asset)}`[^`]*?SHA-256 `([0-9a-f]{{64}})`", sec)
        if not mm:
            raise BuildError(f"{cfg.card_file} §7: {asset} SHA'si bulunamadi")
        out[asset] = mm.group(1)
    return out


# --------------------------------------------------------------------------- yerel dosyalar (kart 8.3)
LOCAL_EXPECTED = {"Y": 1784, "XS": 116, "XR": 3}
LOCAL_RULES = [
    ("Y", "runs/*.log", "Kosu konsol ve adim gunlukleri"),
    ("Y", "runs/*_konsol.log", "Kosu konsol gunlukleri"),
    ("Y", "runs/labelval39_dry_K*.json", "L-val kuru kosu ciktilari"),
    ("Y", "runs/ieee14_baseline_v1/oof_t*.npz", "A6 taban cercevesi, yalniz egitim OOF skorlari"),
    ("Y", "runs/ieee39_baseline_v1/**", "A6 IEEE39 kosu klasoru (git'te izlenmeyenler)"),
    ("XR", "data_release/ieee14_v2.zip", "Release zip'inin yerel kopyasi"),
    ("XR", "data_release/ieee39_v1_core.zip", "Release zip'inin yerel kopyasi"),
    ("XR", "data_release/ieee39_v1_static_b.zip", "Release zip'inin yerel kopyasi"),
    ("XS", "data_release/ieee14_static_v1.zip",
     "Silinmis eski release; icerigi ieee14_v2.zip'te ayni SHA'larla"),
    ("XS", "data_release/ieee14_static_v1.zip.sha256", "Silinmis eski release'in SHA dosyasi"),
    ("Y", "runs/*_smoke_*/**", "[K, A-D7] gecici sinama/smoke ciktilari"),
    ("Y", "runs/*codetest*/**", "[K, A-D7] kod sinamasi ciktilari"),
    ("Y", "runs/m1b_dry_*/**", "[K, A-D7] M1-b kuru kosu ciktilari"),
    ("Y", "runs/m1b_codetest/**", "[K, A-D7] M1-b kod sinamasi ciktilari"),
    ("Y", "runs/ieee39_graph_v1_88d748d4_g6/**", "[K, A-D7] graf g6 sinama ciktilari"),
    ("Y", "runs/gate_betikleri/**", "[K, A-D7] gate betigi ciktilari"),
    ("XS", "runs/drive_paket_v1/**", "Bu paketin uretim ciktilari; uretim sirasinda degisir"),
]


def glob_re(pat: str):
    """`*` yol parcasi icinde (/ gecmez); `**` her derinlik."""
    out, i = [], 0
    while i < len(pat):
        if pat.startswith("**", i):
            out.append(".*")
            i += 2
        elif pat[i] == "*":
            out.append("[^/]*")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    return re.compile("".join(out))


def list_local_files(repo: Path, release_paths: set) -> tuple[list, int]:
    """git status --ignored --porcelain -z -uall: yalniz '!!' ve '??', dizinler haric,
    release listelerindeki yollar haric. Donus: (yollar, dislanan release dosyasi sayisi)."""
    r = git(repo, "status", "--ignored", "--porcelain", "-z", "-uall")
    toks = r.stdout.split(b"\0")
    out, dis, i = [], 0, 0
    while i < len(toks):
        rec = toks[i]
        i += 1
        if not rec:
            continue
        xy, path = rec[:2], rec[3:].decode("utf-8")
        if xy[:1] in (b"R", b"C"):
            i += 1                          # yeniden adlandirma: ikinci belirteci atla
        if xy not in (b"??", b"!!") or path.endswith("/"):
            continue
        if path in release_paths:
            dis += 1
            continue
        out.append(path)
    return out, dis


def classify_local(paths: list, rules=None) -> dict:
    """Fail-closed: hicbir sinifa uymayan ya da birden cok sinifa uyan dosya varsa durur.
    Ayni sinif icindeki desenler orturebilir."""
    rules = rules or LOCAL_RULES
    rx = [(c, pat, why, glob_re(pat)) for c, pat, why in rules]
    res, none, multi = {}, [], []
    for pth in paths:
        hits = [(c, pat, why) for c, pat, why, r in rx if r.fullmatch(pth)]
        classes = sorted({h[0] for h in hits})
        if not hits:
            none.append(pth)
        elif len(classes) > 1:
            multi.append((pth, classes))
        else:
            res[pth] = (classes[0], hits[0][1], hits[0][2])
    if none or multi:
        msg = []
        if none:
            msg.append(f"{len(none)} yerel dosya tabloda yok (ilk 10: {sorted(none)[:10]})")
        if multi:
            msg.append(f"{len(multi)} yerel dosya birden cok sinifa uyuyor (ilk 10: {sorted(multi)[:10]})")
        raise BuildError("yerel siniflandirma durdu: " + "; ".join(msg))
    return res


def classify_local_repo(repo: Path, releases: dict, rules=None) -> dict:
    rel = set()
    for v in releases.values():
        rel |= set(v)
    paths, dis = list_local_files(repo, rel)
    cl = classify_local(paths, rules)
    sayilar = {}
    for c, _, _ in cl.values():
        sayilar[c] = sayilar.get(c, 0) + 1
    sayilar["toplam"] = len(cl)
    return {"siniflar": cl, "sayilar": sayilar, "dislanan_release": dis}


def _stream_hash(src: Path, dst=None) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with open(src, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
            n += len(chunk)
            if dst is not None:
                dst.write(chunk)
    return h.hexdigest(), n


# --------------------------------------------------------------------------- kisitli
def expected_restricted_sha(repo: Path, cfg: SysCfg) -> dict:
    t = (repo / cfg.card_file).read_text(encoding="utf-8")
    m = re.search(r"^## 7\. .*?(?=^## \d+\.|\Z)", t, re.S | re.M)
    if not m:
        raise BuildError(f"{cfg.card_file}: §7 bulunamadi")
    sec = m.group(0)
    out = {}
    for tag, asset in cfg.restricted:
        mm = re.search(rf"`{re.escape(asset)}`[^`]*?SHA-256 `([0-9a-f]{{64}})`", sec)
        if not mm:
            raise BuildError(f"{cfg.card_file} §7: {asset} SHA'si bulunamadi")
        out[asset] = mm.group(1)
    return out


def cmd_kisitli(repo: Path, out: Path, profile: dict, log: AccessLog, commit: str,
                kayit_path: Path, atla_release: bool = False, rules=None) -> dict:
    """KISITLI_tam_veri/: uc release zip'i (yerel kopya SHA esitse bayt kopya, degilse gh), depo_tam_<C8>.zip
    (git archive, degistirilmeden), yerel_ekler.zip (Y sinifi), SHA256SUMS.txt. Dosyalar acilip ayristirilmaz;
    yalniz kopyalanir ve hash'lenir. Kayit (yol/SHA/gerekce) kayit_path'e yazilir; --build manifeste ekler."""
    dest = out / "KISITLI_tam_veri"
    c8 = commit[:8]
    want = {}
    assets = []
    for cfg in profile.values():
        want.update(expected_restricted_sha(repo, cfg))
        assets += list(cfg.restricted)
    depo_name = f"depo_tam_{c8}.zip"
    zip_names = ([] if atla_release else [a for _, a in assets]) + [depo_name, "yerel_ekler.zip"]
    refuse_overwrite(dest, zip_names + ["SHA256SUMS.txt"])
    if kayit_path.exists():
        raise BuildError(f"kisitli kaydi zaten var, ezilmez: {kayit_path}")
    # --- yerel siniflandirma ONCE (cikti dizini henuz yok; calisan gunluk XS'tir)
    releases = {}
    for name, cfg in profile.items():
        releases[name] = json.loads((repo / cfg.release_list).read_text(encoding="utf-8"))
    loc = classify_local_repo(repo, releases, rules)
    cl = loc["siniflar"]
    # --- .gitattributes kontrolu
    ga = git_show(repo, commit, ".gitattributes")
    if ga.strip() != b"* -text":
        raise BuildError("commit icindeki .gitattributes '* -text' degil")
    dest.mkdir(parents=True, exist_ok=True)
    zsha, zsize, kaynak = {}, {}, {}
    # --- (a) release zip'leri
    if not atla_release:
        for tag, asset in assets:
            local = repo / "data_release" / asset
            dst = dest / asset
            done = False
            if local.is_file():
                lsha, _ = _stream_hash(local)
                log.add(f"data_release/{asset}", "hash", "XR", lsha)
                if lsha == want[asset]:
                    with open(dst, "wb") as f:
                        csha, n = _stream_hash(local, f)
                    if csha != want[asset]:
                        raise BuildError(f"{asset}: kopya SHA'si uyusmuyor")
                    log.add(f"KISITLI_tam_veri/{asset}", "copy", "kisitli", csha)
                    zsha[asset], zsize[asset], kaynak[asset] = csha, n, "yerel_kopya (data_release/)"
                    done = True
            if not done:
                r = GH_RUN(["gh", "release", "download", tag, "--repo", GH_REPO, "--dir", str(dest),
                            "--pattern", asset])
                if r.returncode != 0:
                    raise BuildError(f"gh release download {tag} {asset} basarisiz: "
                                     f"{r.stderr.decode(errors='replace')[:200]}")
                if not dst.is_file():
                    raise BuildError(f"indirilen varlik yok: {asset}")
                dsha, n = _stream_hash(dst)
                log.add(f"KISITLI_tam_veri/{asset}", "hash", "kisitli", dsha)
                if dsha != want[asset]:
                    raise BuildError(f"{asset}: SHA {dsha} veri karti §7 degeri {want[asset]} ile uyusmuyor")
                zsha[asset], zsize[asset], kaynak[asset] = dsha, n, "gh release download"
    # --- (b) depo_tam_<C8>.zip: git archive, degistirilmeden
    dz = dest / depo_name
    r = git(repo, "-c", "core.autocrlf=false", "archive", "--format=zip", "--prefix=depo_tam/",
            "-o", str(dz), commit, check=False)
    if r.returncode != 0 or not dz.is_file():
        raise BuildError(f"git archive basarisiz: {r.stderr.decode(errors='replace')[:200]}")
    zsha[depo_name], zsize[depo_name] = _stream_hash(dz)
    log.add(f"KISITLI_tam_veri/{depo_name}", "hash", "kisitli", zsha[depo_name])
    kaynak[depo_name] = f"git archive {commit}"
    # --- (c) yerel_ekler.zip
    ysira = sorted(p for p, v in cl.items() if v[0] == "Y")
    yz = dest / "yerel_ekler.zip"
    tmp = yz.with_name(yz.name + ".part")
    ykayit = []
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for pth in ysira:
            src = repo / pth
            size = src.stat().st_size
            zi = zipfile.ZipInfo("yerel_ekler/" + pth, date_time=ZIP_DATE)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi._compresslevel = ZIP_LEVEL
            zi.create_system = 3
            zi.external_attr = 0o100644 << 16
            zi.file_size = size
            with zf.open(zi, "w", force_zip64=size >= (1 << 31)) as dst:
                sha, n = _stream_hash(src, dst)
            if n != size:
                raise BuildError(f"{pth}: okuma sirasinda boyut degisti")
            log.add(pth, "copy", "yerel", sha)
            ykayit.append({"yol": pth, "sha256": sha, "boyut": n, "desen": cl[pth][1]})
    os.replace(tmp, yz)
    zsha["yerel_ekler.zip"], zsize["yerel_ekler.zip"] = _stream_hash(yz)
    log.add("KISITLI_tam_veri/yerel_ekler.zip", "hash", "kisitli", zsha["yerel_ekler.zip"])
    kaynak["yerel_ekler.zip"] = "Y sinifi dosyalarin bayt esit kopyalari"
    # --- XR / XS kaydi (yol, SHA, gerekce; deger yok)
    live = {x.resolve() for x in (log.path, kayit_path) if x is not None}
    xr, xs = [], []
    for pth in sorted(p for p, v in cl.items() if v[0] in ("XR", "XS")):
        cls, desen, why = cl[pth]
        ent = {"yol": pth, "gerekce": why}
        if (repo / pth).resolve() in live:
            ent.update({"sha256": None, "sha_notu": "uretim sirasinda degisir (calisan gunluk/kayit)"})
        else:
            sha, n = _stream_hash(repo / pth)
            log.add(pth, "hash", cls, sha)
            ent.update({"sha256": sha, "boyut": n})
        (xr if cls == "XR" else xs).append(ent)
    # --- (d) SHA256SUMS: kisitli klasorundeki zip'ler
    (dest / "SHA256SUMS.txt").write_bytes(
        "".join(f"{zsha[n]}  {n}\n" for n in sorted(zsha)).encode("utf-8"))
    sayilar = dict(loc["sayilar"])
    fark = {k: sayilar.get(k, 0) - v for k, v in LOCAL_EXPECTED.items()} if rules is None else None
    kayit = {"kart": CARD, "commit": commit, "commit8": c8,
             "gitattributes": "* -text", "release_atlandi": atla_release,
             "zip_sha256": {n: zsha[n] for n in sorted(zsha)},
             "zip_boyut": {n: zsize[n] for n in sorted(zsize)},
             "zip_kaynak": {n: kaynak[n] for n in sorted(kaynak)},
             "yerel": {"sayilar": sayilar, "beklenen": LOCAL_EXPECTED, "fark_beklenene": fark,
                       "release_listelerinden_dislanan": loc["dislanan_release"],
                       "y": ykayit, "xr": xr, "xs": xs}}
    kayit_path.parent.mkdir(parents=True, exist_ok=True)
    kayit_path.write_bytes(jdump(kayit) + b"\n")
    log.close()
    return kayit


# =========================================================================== KOD SINAMASI
def _write(p: Path, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b if isinstance(b, bytes) else b.encode("utf-8"))


def synth_profile(n=12) -> tuple[dict, dict]:
    """Sentetik mini profil: ayni desenler, 12 grup (6 train, 2 val, 2 cal, 2 test)."""
    prof = real_profile()
    split = {}
    for g in range(n):
        split[g] = ("train" if g < 6 else "val" if g < 8 else "cal" if g < 10 else "test")
    counts = {s: sum(1 for v in split.values() if v == s) for s in SPLIT_LABELS}
    for cfg in prof.values():
        cfg.n_groups = n
        cfg.split_counts = counts
        cfg.k2_expected = {}
    prof["ieee14"].release_total = 7 * n + 7
    prof["ieee14"].expected_release_counts = {"G": 7 * n, "X": 7}
    prof["ieee39"].x_special_expected = 3
    prof["ieee39"].x_other_expected = 5
    prof["ieee39"].release_total = 7 * n + 6 + 2 + 7 + 3 + 5
    prof["ieee39"].expected_release_counts = {"G": 7 * n, "K2": 6, "K2b": 2, "K4": 7, "X": 8}
    return prof, split


def synth_fixture(root: Path, prof: dict, split: dict) -> dict:
    """Sahte depo: release dosyalari diskte (git disi), git dosyalari commit'te."""
    import numpy as np
    n = len(split)
    TM = "TESTMARK_987654.321"
    ruins = {"ieee14": [("runs/full_v1", [0, 1, 2, 6, 8, 10]),
                        ("runs/full_v1_ext_1342feda", [3, 4, 5, 7, 9, 11])],
             "ieee39": [("runs/ieee39_full_v1", [0, 1, 2, 6, 8, 10]),
                        ("runs/ieee39_full_v1_ext_297bb456", [3, 4, 5, 7, 9, 11])]}
    git_files = []
    release = {"ieee14": {}, "ieee39": {}}
    maps = {}

    def put_release(sysn, path, b):
        _write(root / path, b)
        release[sysn][path] = sha256_bytes(b if isinstance(b, bytes) else b.encode())

    def fake_value(g):
        return TM if split[g] == "test" else (g * 1.5 + 0.25)

    for sysn, cfg in prof.items():
        # G dosyalari
        for pat in cfg.g_patterns:
            for g in range(n):
                path = pat.replace(r"(\d+)", str(g)).replace(r"\.", ".")
                body = f"G:{path}:{fake_value(g)}".encode()
                put_release(sysn, path, body)
        # K2 kosulari
        for ri, (run, groups) in enumerate(ruins[sysn]):
            labels, points, s4 = {}, [], []
            for g in groups:
                sp = split[g]
                for d in (0, 1):
                    op = f"g{g}_d{d}"
                    labels[op] = {"unit": "cycle", "v": fake_value(g), "G": 1, "split": sp, "group_id": g}
                    s4.append((op, d))
                    points.append({"alpha": fake_value(g), "lj": [fake_value(g)], "op_id": op,
                                   **({"parent_id": f"g{g}_d0"} if d else {}),
                                   "group_id": g, "band": 0, "split": sp})
                op = f"g{g}_d0_n14"
                labels[op] = {"unit": "cycle", "v": fake_value(g), "split": sp, "group_id": g}
                s4.append((op, 2))
                points.append({"alpha": fake_value(g), "op_id": op, "parent_id": f"g{g}_d0",
                               "group_id": g, "band": 0, "split": sp})
            lines = []
            for op, d in s4:
                key = op if sysn == "ieee14" else f"{op}|Line_4@2"
                lines.append((json.dumps({"kappa": "Line_1@1", "cct": fake_value(int(op[1:].split('_')[0])),
                                          "key": key}) + "\r\n").encode())
            parts = {"labels.json": json.dumps(labels, indent=1).replace("\n", "\r\n").encode(),
                     "points.json": json.dumps({"points": points}, indent=1).replace("\n", "\r\n").encode(),
                     "s4_cct.jsonl": b"".join(lines)}
            allg = [{"group_id": g, "band": 0, "alpha": fake_value(g), "lj": [fake_value(g)], "split": split[g]}
                    for g in sorted(groups)]
            parts["split_assignment.json"] = json.dumps(allg, indent=1).replace("\n", "\r\n").encode()
            for fn, b in parts.items():
                if cfg.k2_runs[ri][1] == "git":
                    _write(root / run / fn, b)
                    git_files.append(f"{run}/{fn}")
                else:
                    put_release(sysn, f"{run}/{fn}", b)
        # harita dosyalari: main ve ek (iki kosunun birlesimi)
        for mi, (mp, _sha) in enumerate(cfg.map_files):
            groups = ruins[sysn][mi][1]
            allg = [{"group_id": g, "band": 0, "alpha": fake_value(g), "lj": [fake_value(g)], "split": split[g]}
                    for g in sorted(groups)]
            b = json.dumps(allg, indent=1).replace("\n", "\r\n").encode()
            _write(root / mp, b)
            git_files.append(mp)
            cfg.map_files[mi] = (mp, sha256_bytes(b))
            maps[mp] = b
        # K4
        trains = sorted(g for g in range(n) if split[g] == "train")
        for k in cfg.k4:
            if k.typ == "graph_static":
                import io
                bio = io.BytesIO()
                np.savez(bio, edge_attr=np.zeros((2, 2)), edge_attr_names=np.array(["a", "b"]),
                         edge_index=np.zeros((2, 2), dtype=np.int64), gen_bus=np.array([1]),
                         line_idx=np.array(["Line_1"]), node_attr=np.zeros((2, 2)),
                         node_attr_names=np.array(["x"]), ref_bus=np.array([0]),
                         zi_buses=np.array([1]), zi_channels=np.array([2]))
                b = bio.getvalue()
            elif k.typ == "constants":
                d = {"group_splits": {str(g): split[g] for g in range(n)},
                     "group_band": {str(g): 0 for g in range(n)}, "thr": {"a": 1}}
                if sysn == "ieee39":
                    d["points_per_group"] = {str(g): 30 for g in range(n)}
                i = 0
                while len(d) < cfg.constants_keys:
                    d[f"K{i}"] = [i, i + 1]
                    i += 1
                b = json.dumps(d, indent=1).encode()
            elif k.typ == "norm_train":
                b = json.dumps({"groups": trains, "scope": "S-a train only (sentetik)", "n_records": 5}).encode()
            else:
                b = json.dumps({"schema": k.path, "note": "sentetik sema"}).encode()
            if k.src == "git":
                _write(root / k.path, b)
                git_files.append(k.path)
            else:
                put_release(sysn, k.path, b)
        # X dosyalari
        xb = f"X:{TM}".encode()
        if sysn == "ieee14":
            for p in cfg.x_exact:
                put_release(sysn, p, xb)
        else:
            for p in ("runs/ieee39_static_a_1e2ab319/records_g0.npz", "runs/ieee39_static_a_1e2ab319/constants.json",
                      "runs/ieee39_static_a_1e2ab319/features_primary.npz"):
                put_release(sysn, p, xb)
            for p in ("runs/ieee39_join_v1/join_table.npz", "runs/ieee39_strata_v1/strata_ids.npz",
                      "runs/ieee39_static_b_88d748d4/attack_log.jsonl",
                      "runs/ieee39_static_a_88d748d4/features_primary.npz", "runs/ieee39_combined_v1/report.json"):
                put_release(sysn, p, xb)
    for sysn, cfg in prof.items():
        _write(root / cfg.release_list, json.dumps(release[sysn], indent=1))
    # git deposu
    for p in ("feature_schema.json", "feature_schema_1.3.0.json", "feature_schema_ieee39.json",
              "feature_schema_ieee39_1.3.0.json"):
        if p not in git_files:
            _write(root / p, json.dumps({"schema": p}))
            git_files.append(p)
    # kart 8: .gitattributes, veri kartlari (§7 SHA), data_release kopyalari, yerel dosyalar
    _write(root / ".gitattributes", "* -text\n")
    git_files.append(".gitattributes")
    for cfg in prof.values():
        git_files.append(cfg.release_list)
    assets = {"ieee14_v2.zip": b"sentetik release ieee14", "ieee39_v1_core.zip": b"sentetik release core",
              "ieee39_v1_static_b.zip": b"sentetik release static_b"}
    for nm, b in assets.items():
        _write(root / "data_release" / nm, b)
    sh = {k: sha256_bytes(v) for k, v in assets.items()}
    _write(root / "VERI_KARTI_IEEE14.md",
           f"# kart\n\n## 6. onceki\n\nmetin\n\n## 7. Dagitim durumu\n\n- Release: `ieee14_v2.zip` arsivindedir "
           f"(847 dosya; 1 MB; SHA-256 `{sh['ieee14_v2.zip']}`).\n\n## 8. sonraki\n")
    _write(root / "VERI_KARTI_IEEE39.md",
           f"# kart\n\n## 7. Dagitim durumu\n\n- Release: `ieee39_v1_core.zip` (840 dosya; 1 MB; SHA-256 "
           f"`{sh['ieee39_v1_core.zip']}`); `ieee39_v1_static_b.zip` (252 dosya; 1 MB; SHA-256 "
           f"`{sh['ieee39_v1_static_b.zip']}`).\n\n## 8. sonraki\n")
    git_files += ["VERI_KARTI_IEEE14.md", "VERI_KARTI_IEEE39.md"]
    y_files = ["runs/a_konsol.log", "runs/b.log", "runs/labelval39_dry_K0.json", "runs/ieee14_baseline_v1/oof_t1.npz",
               "runs/ieee39_baseline_v1/sub/x.bin", "runs/foo_smoke_1/f.txt", "runs/bar_codetest_2/g.txt",
               "runs/m1b_dry_x/h.txt", "runs/m1b_codetest/i.txt", "runs/ieee39_graph_v1_88d748d4_g6/j.txt",
               "runs/gate_betikleri/g1/k.txt"]
    xs_files = ["data_release/ieee14_static_v1.zip", "data_release/ieee14_static_v1.zip.sha256",
                "runs/drive_paket_v1/codetest/x.json", "runs/drive_paket_v1/y_smoke_1/z.txt"]
    for i, pth in enumerate(y_files + xs_files):
        _write(root / pth, f"yerel:{pth}:{TM if i % 2 else 'v'}".encode())
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "codetest")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "--", *sorted(set(git_files)))
    git(root, "commit", "-q", "-m", "sentetik")
    return {"TM": TM, "release": release, "assets": assets, "y_files": sorted(y_files), "xs_files": sorted(xs_files)}


def _zip_members(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        return {i.filename: z.read(i.filename) for i in z.infolist()}


def verify_outputs(ctx: Ctx, out: Path, res: dict, full_check=True) -> list:
    """Bagimsiz (uretici kodundan ayri yazilmis) kontroller; yalniz kimlik ve sayim."""
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"kontrol": name, "ok": bool(cond), "ayrinti": detail})

    manifest = res["manifest"]
    for sysn, cfg in ctx.profile.items():
        smap = ctx.smaps[sysn]
        mem = {w: _zip_members(out / "veri" / archive_names(sysn, w)[0]) for w in ("ed", "cal")}
        cal_g = {g for g, s in smap.items() if s == "cal"}
        test_g = {g for g, s in smap.items() if s == "test"}
        # (a) dosya adlari
        for w in ("ed", "cal"):
            root = archive_names(sysn, w)[1] + "/"
            names = list(mem[w])
            ok(f"{sysn}/{w}: yollar goreli, benzersiz, kok onekli",
               all(n.startswith(root) and not n.startswith("/") and ".." not in n for n in names)
               and len(set(names)) == len(names))
            gnames = []
            for n in names:
                m = re.search(r"_g(\d+)\.(npz|jsonl)$", n)
                if m:
                    gnames.append(int(m.group(1)))
            ok(f"{sysn}/{w}: G dosya adlarinda test grubu yok", not (set(gnames) & test_g))
            if w == "ed":
                ok(f"{sysn}/ed: G dosya adlarinda kalibrasyon grubu yok", not (set(gnames) & cal_g))
            else:
                ok(f"{sysn}/cal: G dosyalari yalniz kalibrasyon", set(gnames) <= cal_g)
            # (d) X dosyalari yok
            bad = [n for n in names if re.search(r"features_primary|join_table|strata_ids|t13b_repro_records", n)
                   or n.endswith("attack_log.jsonl")]
            ok(f"{sysn}/{w}: X dosyalari yok", not bad)
            # kilitli yol ile ayni ad yok
            locked = set(ctx.releases[sysn]) | {r["path"] for r in ctx.rows[sysn] if r["source"] == "git"}
            ok(f"{sysn}/{w}: turev adlari kilitli yolla cakismiyor",
               all(not (".egitim_dogrulama." in n or ".kalibrasyon." in n) or n[len(root):] not in locked
                   for n in names))
        # bayt esitligi (G, K4)
        for w in ("ed", "cal"):
            root = archive_names(sysn, w)[1] + "/"
            for r in ctx.rows[sysn]:
                if r["cls"] == "G" and r["split"] != "test":
                    inw = ("ed" if r["split"] in ("train", "val") else "cal")
                    sel = ctx.groups.get(sysn) if ctx.groups else None
                    if inw == w and (sel is None or r["group"] in sel):
                        src = (ctx.repo / r["path"]).read_bytes()
                        if mem[w].get(root + r["path"]) != src:
                            ok(f"{sysn}/{w}: G bayt esit {r['path']}", False)
                            break
                elif r["cls"] == "K4":
                    src = (git_show(ctx.repo, ctx.commit, r["path"]) if r["source"] == "git"
                           else (ctx.repo / r["path"]).read_bytes())
                    if mem[w].get(root + r["path"]) != src:
                        ok(f"{sysn}/{w}: K4 bayt esit {r['path']}", False)
                        break
            else:
                ok(f"{sysn}/{w}: G ve K4 kopyalari bayt esit", True)
        # D3: suzme dogrulugu (bagimsiz yeniden turetme; yalniz kimlik)
        for r in ctx.rows[sysn]:
            if r["cls"] not in ("K2", "K2b"):
                continue
            parent = (git_show(ctx.repo, ctx.commit, r["path"]) if r["source"] == "git"
                      else (ctx.repo / r["path"]).read_bytes())
            for w in ("ed", "cal"):
                arc = archive_names(sysn, w)[1] + "/" + derived_rel(r["path"], w)
                got = mem[w].get(arc)
                if got is None:
                    ok(f"{r['path']}/{w}: turev var", False)
                    continue
                vis = set(VISIBLE[w]) if r["cls"] == "K2b" else set(ARCH[w][1])
                fn = r["fname"]
                sel_v = ctx.groups.get(sysn) if ctx.groups else None

                def keep(gid, w=w, vis=vis, sel_v=sel_v):
                    if sel_v is None:
                        return smap[gid] in vis
                    return w == "ed" and smap[gid] == "train" and gid in sel_v
                if r["cls"] == "K2b":
                    P = json.loads(parent)
                    G = json.loads(got)
                    good = len(P) == len(G) and all(
                        (a == b) if smap[a["group_id"]] in vis else
                        (b == {"group_id": a["group_id"], "band": a["band"], "split": smap[a["group_id"]]})
                        for a, b in zip(P, G))
                    ok(f"{r['path']}: K2b {w} karartma birebir", good, f"{len(G)} oge")
                elif fn == "labels.json":
                    P = json.loads(parent)
                    exp = [(k, canon(v)) for k, v in P.items() if keep(int(GROUP_KEY_RE.match(k).group(1)))]
                    G = json.loads(got)
                    ok(f"{r['path']}: {w} (anahtar,deger,sira) esit",
                       exp == [(k, canon(v)) for k, v in G.items()], f"{len(exp)} satir")
                elif fn == "points.json":
                    P = json.loads(parent)["points"]
                    exp = [canon(p) for p in P if keep(int(GROUP_KEY_RE.match(p["op_id"]).group(1)))]
                    G = [canon(p) for p in json.loads(got)["points"]]
                    ok(f"{r['path']}: {w} oge esit", exp == G, f"{len(exp)} satir")
                else:
                    exp = [ln for ln in split_lines_keep(parent)
                           if keep(int(GROUP_KEY_RE.match(
                               JSONL_KEY_RE.search(ln).group(1).decode().split("|")[0]).group(1)))]
                    ok(f"{r['path']}: {w} ham satir bayti esit", b"".join(exp) == got, f"{len(exp)} satir")
        # D5 (b): kimlik alanlari beklenen bolmelerde
        for w in ("ed", "cal"):
            allowed = set(g for g, s in smap.items() if s in (("train", "val") if w == "ed" else ("cal",)))
            if ctx.groups:
                allowed = (allowed & ctx.groups[sysn]) if w == "ed" else set()
            for n, b in mem[w].items():
                if n.endswith(".egitim_dogrulama.json") or n.endswith(".kalibrasyon.json") or \
                        n.endswith(".egitim_dogrulama.jsonl") or n.endswith(".kalibrasyon.jsonl"):
                    if "split_assignment" in n:
                        continue
                    ids = [int(m.group(1)) for m in TOKEN_RE.finditer(b.decode("utf-8"))]
                    ok(f"{n}: grup belirteclerinin tamami beklenen bolmede", set(ids) <= allowed,
                       f"{len(ids)} belirtec")
        # test hijyeni: sentetikte isaretci deger hicbir arsivde yok
        if getattr(ctx, "marker", None):
            hit = [n for w in mem for n, b in mem[w].items() if ctx.marker.encode() in b]
            ok(f"{sysn}: test isaretci degeri arsivlerde yok", not hit, f"{len(hit)} dosyada")
    return checks


def d4_report(ctx: Ctx, out: Path, res: dict) -> list:
    """Karttaki D4 sayilariyla karsilastirma (gercek veri). Yalniz sayim.
    Altkume kipinde (ctx.groups): ebeveyn toplamlari/bolme sayilari tam beklenir; turevde yazilan
    satirlar yalniz listedeki gruplar kadar, kalibrasyon turevi bos beklenir."""
    rep = []

    def cmp(name, expected, actual):
        rep.append({"kontrol": name, "beklenen": expected, "gercek": actual, "ok": expected == actual})

    for sysn, cfg in ctx.profile.items():
        smap = ctx.smaps[sysn]
        stats = res["stats"][sysn]["k2"]
        sel = ctx.groups.get(sysn) if ctx.groups else None
        for run, src in cfg.k2_runs:
            rg = ctx.run_groups[(sysn, run)]
            ng = {s: sum(1 for g in rg if smap[g] == s) for s in SPLIT_LABELS}
            sel_run = (sel & rg) if sel is not None else None
            # s4_plan.json (X): yalniz n1_split sayimi ve n1_subset kimlik sayimi; gunluge kaydedilir
            plan_path = f"{run}/s4_plan.json"
            if src == "git":
                pb = git_show(ctx.repo, ctx.commit, plan_path)
            else:
                pb = (ctx.repo / plan_path).read_bytes()
                if sha256_bytes(pb) != ctx.releases[sysn][plan_path]:
                    raise BuildError(f"{plan_path}: SHA uyusmuyor")
            ctx.log.add(plan_path, "structural-check", "n1_split", sha256_bytes(pb))
            plan = json.loads(pb)
            del pb
            n1 = plan["n1_split"]
            n1_ids = list(plan["n1_subset"])
            del plan
            n1_by_split = {s: sum(1 for k in n1_ids if smap[int(GROUP_KEY_RE.match(k).group(1))] == s)
                           for s in SPLIT_LABELS}
            cmp(f"{sysn}/{run}: n1_subset kimlik sayilari bolme basina = n1_split", n1, n1_by_split)
            rep.append({"kontrol": f"{sysn}/{run}: kosudaki grup sayilari (bilgi)", "beklenen": None,
                        "gercek": ng, "ok": True})
            p = stats[f"{run}/points.json"]
            for sp in ("train", "val", "cal"):
                cmp(f"{sysn}/{run}: points ebeveyn {sp} = 30 x grup", 30 * ng[sp], p[sp])
            cmp(f"{sysn}/{run}: points test atlanan = 30 x grup", 30 * ng["test"], p["test_atlanan"])
            cmp(f"{sysn}/{run}: points toplam", 1800, p["parent"])
            lab = stats[f"{run}/labels.json"]
            ids = res["stats"][sysn]["k2_ids"][f"{run}/labels.json"]
            cmp(f"{sysn}/{run}: labels toplam", 1550, lab["parent"])
            cmp(f"{sysn}/{run}: labels test atlanan = 25 x grup + n1_split[test]",
                25 * ng["test"] + n1["test"], lab["test_atlanan"])
            s4 = stats[f"{run}/s4_cct.jsonl"]
            s4ids = res["stats"][sysn]["k2_ids"][f"{run}/s4_cct.jsonl"]
            for w in ("ed", "cal"):
                cmp(f"{sysn}/{run}: s4_cct {w} op_id kumesi = labels anahtar kumesi",
                    sorted(set(ids[w])), sorted(set(s4ids[w])))
            cmp(f"{sysn}/{run}: s4_cct toplam", cfg.k2_expected[(run, "s4_cct.jsonl")], s4["parent"])
            if sysn == "ieee14":
                cmp(f"{sysn}/{run}: s4_cct satir sayisi = labels satir sayisi (ebeveyn, bolme basina)",
                    {s: lab[s] for s in ("train", "val", "cal", "test_atlanan")},
                    {s: s4[s] for s in ("train", "val", "cal", "test_atlanan")})
            k2b = stats[f"{run}/split_assignment.json"]
            cmp(f"{sysn}/{run}: K2b oge sayisi (kosu grup sayisi)", len(rg), k2b["parent"])
            # turevde yazilan satirlar
            if sel is None:
                for w, sps in (("ed", ("train", "val")), (("cal"), ("cal",))):
                    g1 = sum(1 for k in ids[w] if not k.endswith("_n14"))
                    n1c = sum(1 for k in ids[w] if k.endswith("_n14"))
                    cmp(f"{sysn}/{run}: labels {w} G=1 kismi = 25 x grup", 25 * sum(ng[s] for s in sps), g1)
                    cmp(f"{sysn}/{run}: labels {w} N-1 kismi = n1_split", sum(n1[s] for s in sps), n1c)
            else:
                cmp(f"{sysn}/{run}: [altkume] secilen gruplar bu kosuda ve egitim", True,
                    bool(sel_run) and all(smap[g] == "train" for g in sel_run))
                cmp(f"{sysn}/{run}: [altkume] points ed yazilan = 30 x secilen grup",
                    30 * len(sel_run), p["kept_ed"])
                g1 = sum(1 for k in ids["ed"] if not k.endswith("_n14"))
                n1c = sum(1 for k in ids["ed"] if k.endswith("_n14"))
                n1_exp = sum(1 for k in n1_ids if int(GROUP_KEY_RE.match(k).group(1)) in sel_run)
                cmp(f"{sysn}/{run}: [altkume] labels ed G=1 kismi = 25 x secilen grup", 25 * len(sel_run), g1)
                cmp(f"{sysn}/{run}: [altkume] labels ed N-1 kismi = n1_subset (secilen gruplar)", n1_exp, n1c)
                if sysn == "ieee14":
                    cmp(f"{sysn}/{run}: [altkume] s4_cct ed satir = labels ed satir", lab["kept_ed"], s4["kept_ed"])
                else:   # IEEE39: key = op_id|kappa, op_id basina en fazla 3 kappa
                    cmp(f"{sysn}/{run}: [altkume] s4_cct ed satir <= 3 x labels ed satir ve op_id kumeleri esit",
                        True, len(ids["ed"]) <= s4["kept_ed"] <= 3 * lab["kept_ed"])
                for fnm in ("points.json", "labels.json", "s4_cct.jsonl"):
                    cmp(f"{sysn}/{run}: [altkume] {fnm} kalibrasyon turevi bos (yazilan satir)", 0,
                        stats[f"{run}/{fnm}"]["kept_cal"])
        tot_pts = sum(stats[f"{run}/points.json"]["parent"] for run, _ in cfg.k2_runs)
        tot_lab = sum(stats[f"{run}/labels.json"]["parent"] for run, _ in cfg.k2_runs)
        cmp(f"{sysn}: toplam nokta (veri karti)", 3600, tot_pts)
        cmp(f"{sysn}: toplam DSA anahtari (veri karti)", 3100, tot_lab)
        # G dosya sayilari
        z_ed = out / "veri" / archive_names(sysn, "ed")[0]
        z_cal = out / "veri" / archive_names(sysn, "cal")[0]
        for z, w, sps in ((z_ed, "ed", ("train", "val")), (z_cal, "cal", ("cal",))):
            with zipfile.ZipFile(z) as zf:
                ng_files = sum(1 for n in zf.namelist() if re.search(r"_g\d+\.(npz|jsonl)$", n))
            gs = groups_of(smap, set(sps))
            exp_full = len(gs) * len(cfg.g_patterns)
            exp_sub = len(gs & sel) * len(cfg.g_patterns) if sel is not None else exp_full
            cmp(f"{sysn}/{w}: G dosya sayisi (kod sinamasi altkumesi)", exp_sub, ng_files)
            rep.append({"kontrol": f"{sysn}/{w}: tam paket G dosya sayisi (kart D4; altkume sinamasinda bilgi)",
                        "beklenen": 630 if w == "ed" else 84, "gercek": exp_full,
                        "ok": exp_full == (630 if w == "ed" else 84)})
    return rep


def verify_kisitli(repo: Path, commit: str, dest: Path, kd: dict) -> list:
    """Kisitli klasor dogrulamasi (D8a/D8b benzeri); yalniz bayt karsilastirma ve hash, ayristirma yok."""
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"kontrol": name, "ok": bool(cond), "ayrinti": detail})

    c8 = commit[:8]
    ga = git_show(repo, commit, ".gitattributes").strip()
    ok(".gitattributes (commit) '* -text'", ga == b"* -text")
    sums = dict((l.split("  ")[1], l.split("  ")[0]) for l in (dest / "SHA256SUMS.txt").read_text().splitlines())
    ok("SHA256SUMS listelenen zip'ler diskle esit", all(sha256_file(dest / n) == h for n, h in sums.items()),
       f"{len(sums)} zip")
    ok("klasor izin listesi", {x.name for x in dest.iterdir()} == set(sums) | {"SHA256SUMS.txt"})
    lst = git(repo, "ls-tree", "-r", "--name-only", commit).stdout.decode().splitlines()
    with zipfile.ZipFile(dest / f"depo_tam_{c8}.zip") as z:
        zn = [n for n in z.namelist() if not n.endswith("/")]
        ok("depo_tam: girdi listesi ls-tree ile esit",
           sorted(n[len("depo_tam/"):] for n in zn) == sorted(lst) and len(set(zn)) == len(zn), f"{len(zn)} girdi")
        bad = [n for n in zn if z.read(n) != git_show(repo, commit, n[len("depo_tam/"):])]
        ok("depo_tam: her girdi git show ile bayt esit", not bad, f"{len(bad)} uyusmayan")
    y = {e["yol"]: e for e in kd["yerel"]["y"]}
    with zipfile.ZipFile(dest / "yerel_ekler.zip") as z:
        names = z.namelist()
        ok("yerel_ekler: arsiv yollari benzersiz ve 'yerel_ekler/' onekli",
           len(set(names)) == len(names) and all(n.startswith("yerel_ekler/") for n in names))
        ok("yerel_ekler: girdi kumesi = kayittaki Y listesi", sorted(n[len("yerel_ekler/"):] for n in names) == sorted(y))
        mism = []
        for n in names:
            h = hashlib.sha256()
            with z.open(n) as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            pth = n[len("yerel_ekler/"):]
            if h.hexdigest() != y[pth]["sha256"] or sha256_file(repo / pth) != y[pth]["sha256"]:
                mism.append(pth)
        ok("yerel_ekler: her girdi diskteki dosyayla bayt esit (SHA)", not mism, f"{len(mism)} uyusmayan")
    ok("Y sayisi kartin 1.784 beklentisiyle", kd["yerel"]["sayilar"].get("Y") == LOCAL_EXPECTED["Y"],
       f"gercek {kd['yerel']['sayilar'].get('Y')}")
    ok("XR sayisi 3", kd["yerel"]["sayilar"].get("XR") == LOCAL_EXPECTED["XR"])
    ok("XS sayisi >= 116 (uretimde artar)", kd["yerel"]["sayilar"].get("XS", 0) >= LOCAL_EXPECTED["XS"],
       f"gercek {kd['yerel']['sayilar'].get('XS')}")
    return checks


def pick_codetest_groups(ctx: Ctx) -> dict:
    """Her sistemde ana koşudan (ilk harita dosyasi) ve ek koşudan (ikinci) birer egitim grubu
    (en kucuk numarali train); bolme haritasi commit C'den (load_split_maps)."""
    out = {}
    for name in ctx.profile:
        pick = set()
        for mset in ctx.map_runs[name]:
            tr = sorted(g for g in mset if ctx.smaps[name][g] == "train")
            if not tr:
                raise BuildError(f"{name}: kosuda egitim grubu yok")
            pick.add(tr[0])
        out[name] = pick
    return out


def run_codetest(repo: Path, outdir: Path, commit: str):
    outdir.mkdir(parents=True, exist_ok=True)
    report = {"kart": CARD, "commit": commit, "sentetik": {}, "gercek": {}}
    # ------------------------------------------------------------------ (1) sentetik
    tmp = Path(tempfile.mkdtemp(prefix="drive_paket_synth_"))
    try:
        prof, split = synth_profile()
        fx = synth_fixture(tmp, prof, split)
        c = resolve_commit(tmp, "HEAD")
        syn = {"testler": []}

        def t(name, cond, detail=""):
            syn["testler"].append({"test": name, "ok": bool(cond), "ayrinti": detail})

        def mk(repo_dir, out_sub, groups=None):
            log = AccessLog(outdir / "sentetik_erisim_gunlugu.jsonl")
            ctx = Ctx(repo_dir, c, synth_profile_clone(prof), log, groups=groups,
                      kip="codetest-sentetik" + ("-altkume" if groups else ""))
            ctx.marker = fx["TM"]
            return ctx

        def synth_profile_clone(p):
            import copy
            return copy.deepcopy(p)

        # plan
        import io
        buf = io.StringIO()
        ctx = mk(tmp, "plan")
        summ = cmd_plan(ctx, out=buf)
        txt = buf.getvalue()
        t("plan: sinif toplamlari", summ["ieee14"]["release_sinif"] == {"G": 84, "X": 7}
          and summ["ieee39"]["release_sinif"] == {"G": 84, "K2": 6, "K2b": 2, "K4": 7, "X": 8}, str(summ))
        t("plan: ciktida test isaretci degeri yok", fx["TM"] not in txt)
        t("plan: tum siniflar var", all(f"\t{k}\t" in txt for k in ("G", "K2", "K2b", "K4", "X")))
        ctx.log.close()
        # build iki kez (belirlenimcilik)
        outs = []
        shas = []
        for i in (1, 2):
            o = outdir / f"sentetik_cikti_{i}"
            if o.exists():
                shutil.rmtree(o)
            ctx = mk(tmp, o)
            ctx.kod_sinamasi = False
            res = cmd_build(ctx, o)
            outs.append((o, res, ctx))
            shas.append({n: a["sha256"] for n, a in res["manifest"]["arsivler"].items()})
        t("belirlenimcilik: iki uretimde arsiv SHA'lari ayni", shas[0] == shas[1], str(shas[0]))
        t("belirlenimcilik: manifest.json bayt esit",
          (outs[0][0] / "ajan/manifest.json").read_bytes() == (outs[1][0] / "ajan/manifest.json").read_bytes())
        chk = verify_outputs(outs[1][2], outs[0][0], outs[0][1])
        syn["bagimsiz_kontroller"] = chk
        t("bagimsiz kontroller", all(x["ok"] for x in chk), f"{len(chk)} kontrol, {sum(1 for x in chk if not x['ok'])} basarisiz")
        # altkume kipi (--groups): her kosudan bir train grubu; K2 daraltilir, kalibrasyon turevi bos
        ctx0 = mk(tmp, None)
        load_split_maps(ctx0)
        ssel = pick_codetest_groups(ctx0)
        ctx0.log.close()
        o = outdir / "sentetik_altkume_cikti"
        if o.exists():
            shutil.rmtree(o)
        ctx = mk(tmp, o, groups=ssel)
        ctx.kod_sinamasi = True
        res = cmd_build(ctx, o)
        chk2 = verify_outputs(ctx, o, res)
        syn["altkume_bagimsiz_kontroller"] = chk2
        t("altkume kipi: bagimsiz kontroller", all(x["ok"] for x in chk2),
          f"{len(chk2)} kontrol; secim={ {k: sorted(v) for k, v in ssel.items()} }")
        t("altkume kipi: kalibrasyon K2 turevleri bos",
          all(e["satir_sayilari"]["bu_turev"] == 0
              for ar in res["manifest"]["arsivler"].values() for e in ar["girdiler"]
              if e["sinif"] == "K2" and e["arsiv_ici_yol"].split("/", 1)[0].endswith("_kalibrasyon")))
        for bad_name, badg in (("val", 6), ("cal", 8), ("test", 10)):
            try:
                cb = mk(tmp, None, groups={"ieee14": {badg}, "ieee39": {0}})
                cmd_build(cb, outdir / f"sentetik_red_{bad_name}")
                t(f"altkume kipi: {bad_name} grubu reddedilir", False)
            except BuildError as e:
                t(f"altkume kipi: {bad_name} grubu reddedilir", "train" in str(e))
        # ezme reddi
        try:
            ctx = mk(tmp, outs[0][0])
            cmd_build(ctx, outs[0][0])
            t("var olan cikti ezilmez", False)
        except BuildError as e:
            t("var olan cikti ezilmez", "ezilmez" in str(e))
        # sentetik SHA256SUMS
        sums = (outs[0][0] / "veri/SHA256SUMS.txt").read_text().splitlines()
        t("SHA256SUMS dort arsivi listeler ve dosya SHA'siyla tutar",
          len(sums) == 4 and all(sha256_file(outs[0][0] / "veri" / l.split("  ")[1]) == l.split("  ")[0] for l in sums))
        # ---------------- kart 8: kisitli klasor (depo_tam, yerel_ekler, SHA256SUMS), Y/XS/XR siniflandirmasi
        orig_gh = GH_RUN

        def gh_forbidden(cmd):
            raise BuildError("gh cagrilmamaliydi")
        globals()["GH_RUN"] = gh_forbidden
        pc = synth_profile_clone(prof)

        def mkis(name, repo_dir=tmp, rules=None, commit_=None, atla=False):
            o = outdir / name
            log = AccessLog(outdir / f"{name}_gunluk.jsonl")
            cc = commit_ or resolve_commit(repo_dir, "HEAD")
            log.header(cc, "codetest-sentetik-kisitli")
            kd = cmd_kisitli(repo_dir, o, synth_profile_clone(prof), log, cc, outdir / f"{name}_kayit.json",
                             atla_release=atla, rules=rules)
            return o, kd, cc

        def copy_repo():
            d = Path(tempfile.mkdtemp(prefix="drive_paket_k_"))
            shutil.copytree(tmp, d / "r")
            return d

        try:
            o1, kd1, cc = mkis("sentetik_kisitli_1")
            o2, kd2, _ = mkis("sentetik_kisitli_2")
            dest = o1 / "KISITLI_tam_veri"
            c8 = cc[:8]
            exp_files = {"ieee14_v2.zip", "ieee39_v1_core.zip", "ieee39_v1_static_b.zip", f"depo_tam_{c8}.zip",
                         "yerel_ekler.zip", "SHA256SUMS.txt"}
            t("kisitli: klasor izin listesi (bes zip + SHA256SUMS)", {x.name for x in dest.iterdir()} == exp_files)
            sums = dict((l.split("  ")[1], l.split("  ")[0]) for l in (dest / "SHA256SUMS.txt").read_text().splitlines())
            t("kisitli: SHA256SUMS bes zip'i listeler ve diskle esit",
              len(sums) == 5 and all(sha256_file(dest / n) == h for n, h in sums.items()))
            t("kisitli: release zip'leri yerel kopyayla bayt esit, kaynak yerel kopya",
              all((dest / n).read_bytes() == (tmp / "data_release" / n).read_bytes() for n in fx["assets"])
              and all(kd1["zip_kaynak"][n].startswith("yerel_kopya") for n in fx["assets"]))
            # depo_tam (D8a benzeri)
            lst = git(tmp, "ls-tree", "-r", "--name-only", cc).stdout.decode().splitlines()
            with zipfile.ZipFile(dest / f"depo_tam_{c8}.zip") as z:
                zn = [n for n in z.namelist() if not n.endswith("/")]
                same = sorted(n[len("depo_tam/"):] for n in zn) == sorted(lst) and len(set(zn)) == len(zn)
                eq = all(z.read(n) == git_show(tmp, cc, n[len("depo_tam/"):]) for n in zn)
            t("kisitli: depo_tam girdi listesi ls-tree ile ve her girdi git show ile bayt esit", same and eq,
              f"{len(zn)} girdi")
            # yerel_ekler (D8b benzeri)
            with zipfile.ZipFile(dest / "yerel_ekler.zip") as z:
                yn = sorted(z.namelist())
                yeq = all(z.read(n) == (tmp / n[len("yerel_ekler/"):]).read_bytes() for n in yn)
            t("kisitli: yerel_ekler girdi kumesi = Y dosyalari ve bayt esit",
              yn == sorted("yerel_ekler/" + x for x in fx["y_files"]) and yeq, f"{len(yn)} girdi")
            sy = kd1["yerel"]["sayilar"]
            t("kisitli: sayilar Y/XS/XR", sy["Y"] == len(fx["y_files"]) and sy["XS"] == len(fx["xs_files"])
              and sy["XR"] == 3, str(sy))
            t("kisitli: XS (runs/drive_paket_v1/codetest/..) Y'ye dusmuyor (* '/' gecmez)",
              not any(e["yol"].startswith("runs/drive_paket_v1/") for e in kd1["yerel"]["y"])
              and glob_re("runs/*codetest*/**").fullmatch("runs/drive_paket_v1/codetest/x.json") is None
              and classify_local(["runs/drive_paket_v1/codetest/x.json"])["runs/drive_paket_v1/codetest/x.json"][0] == "XS")
            t("kisitli: Y kaydi SHA'lari diskle esit",
              all(sha256_file(tmp / e["yol"]) == e["sha256"] for e in kd1["yerel"]["y"]))
            t("kisitli: XR/XS kaydi yol+SHA+gerekce, deger yok",
              all(set(e) >= {"yol", "gerekce", "sha256"} for e in kd1["yerel"]["xr"] + kd1["yerel"]["xs"]))
            t("kisitli: release listesindeki dosyalar Y/XS/XR'ye girmedi",
              not (set(e["yol"] for e in kd1["yerel"]["y"]) & set(fx["release"]["ieee14"]) ))
            t("kisitli: belirlenimcilik (depo_tam ve yerel_ekler SHA'lari iki uretimde ayni)",
              all(kd1["zip_sha256"][n] == kd2["zip_sha256"][n] for n in (f"depo_tam_{c8}.zip", "yerel_ekler.zip")))
            # build: manifeste bes zip SHA'si, Y ve XR/XS listeleri
            cb = mk(tmp, None)
            cb.kisitli_kayit = outdir / "sentetik_kisitli_1_kayit.json"
            rb = cmd_build(cb, o1)
            mf = rb["manifest"]
            t("build manifesti: bes zip SHA'si", mf["kisitli_zip_sha256"] == kd1["zip_sha256"]
              and len(mf["kisitli_zip_sha256"]) == 5)
            t("build manifesti: Y listesi (yol+SHA) ve XR/XS listeleri",
              [(e["yol"], e["sha256"]) for e in mf["kisitli"]["yerel"]["y"]]
              == [(e["yol"], e["sha256"]) for e in kd1["yerel"]["y"]]
              and len(mf["kisitli"]["yerel"]["xr"]) == 3 and len(mf["kisitli"]["yerel"]["xs"]) == len(fx["xs_files"]))
            try:
                cb2 = mk(tmp, None)
                cmd_build(cb2, o2)
                t("build: kisitli kaydi yoksa durur", False)
            except BuildError as e:
                t("build: kisitli kaydi yoksa durur", "kisitli kaydi yok" in str(e))
            # negatifler
            try:
                mkis("sentetik_kisitli_neg_iki_sinif", rules=LOCAL_RULES + [("XS", "runs/*.log", "x")])
                t("negatif: iki sinifa uyan dosya", False)
            except BuildError as e:
                t("negatif: iki sinifa uyan dosya", "birden cok sinifa" in str(e), str(e)[:100])
            d = copy_repo()
            try:
                _write(d / "r" / "docs" / "rogue.txt", "x")
                try:
                    mkis("sentetik_kisitli_neg_siniflanamayan", repo_dir=d / "r")
                    t("negatif: siniflanamayan yerel dosya", False)
                except BuildError as e:
                    t("negatif: siniflanamayan yerel dosya", "tabloda yok" in str(e), str(e)[:100])
            finally:
                shutil.rmtree(d, ignore_errors=True)
            d = copy_repo()
            try:
                (d / "r" / "data_release" / "ieee14_v2.zip").write_bytes(b"bozuk")
                try:
                    mkis("sentetik_kisitli_neg_sha", repo_dir=d / "r")
                    t("negatif: yerel XR SHA uyusmazligi -> gh'ye duser", False)
                except BuildError as e:
                    t("negatif: yerel XR SHA uyusmazligi -> gh'ye duser", "gh cagrilmamaliydi" in str(e))

                def gh_fake(cmd):
                    dd = Path(cmd[cmd.index("--dir") + 1])
                    pat = cmd[cmd.index("--pattern") + 1]
                    (dd / pat).write_bytes(fx["assets"][pat])
                    return subprocess.CompletedProcess(cmd, 0, b"", b"")
                globals()["GH_RUN"] = gh_fake
                o3, kd3, _ = mkis("sentetik_kisitli_gh", repo_dir=d / "r")
                t("kisitli: SHA uyusmazliginda gh indirmesi ve SHA dogrulamasi",
                  kd3["zip_kaynak"]["ieee14_v2.zip"] == "gh release download"
                  and kd3["zip_sha256"]["ieee14_v2.zip"] == sha256_bytes(fx["assets"]["ieee14_v2.zip"]))

                def gh_bad(cmd):
                    dd = Path(cmd[cmd.index("--dir") + 1])
                    (dd / cmd[cmd.index("--pattern") + 1]).write_bytes(b"yanlis")
                    return subprocess.CompletedProcess(cmd, 0, b"", b"")
                globals()["GH_RUN"] = gh_bad
                try:
                    mkis("sentetik_kisitli_neg_gh_sha", repo_dir=d / "r")
                    t("negatif: gh indirmesinin SHA'si uyusmuyor", False)
                except BuildError as e:
                    t("negatif: gh indirmesinin SHA'si uyusmuyor", "uyusmuyor" in str(e))
                globals()["GH_RUN"] = gh_forbidden
            finally:
                shutil.rmtree(d, ignore_errors=True)
            d = copy_repo()
            try:
                _write(d / "r" / ".gitattributes", "* text=auto\n")
                git(d / "r", "add", "--", ".gitattributes")
                git(d / "r", "commit", "-q", "-m", "gitattributes")
                try:
                    mkis("sentetik_kisitli_neg_gitattributes", repo_dir=d / "r")
                    t("negatif: .gitattributes '* -text' degil", False)
                except BuildError as e:
                    t("negatif: .gitattributes '* -text' degil", "gitattributes" in str(e))
            finally:
                shutil.rmtree(d, ignore_errors=True)
            try:
                mkis("sentetik_kisitli_1")
                t("negatif: var olan kisitli cikti ezilmez", False)
            except BuildError as e:
                t("negatif: var olan kisitli cikti ezilmez", "ezilmez" in str(e))
            try:
                AccessLog(tmp / "runs" / "x.log")
                t("negatif: runs/ kokune *.log gunlugu yazilamaz", False)
            except BuildError as e:
                t("negatif: runs/ kokune *.log gunlugu yazilamaz", "runs/" in str(e))
            plan_buf = io.StringIO()
            psum = cmd_plan(mk(tmp, None), out=plan_buf)
            t("plan: yerel siniflandirma sayilari (Y/XS/XR)",
              psum["yerel"] == {"Y": len(fx["y_files"]), "XS": len(fx["xs_files"]), "XR": 3,
                                "toplam": len(fx["y_files"]) + len(fx["xs_files"]) + 3})
        finally:
            globals()["GH_RUN"] = orig_gh
        # negatif durumlar (fail-closed)
        def neg(name, mutate, expect, phase="build"):
            d = Path(tempfile.mkdtemp(prefix="drive_paket_neg_"))
            try:
                shutil.copytree(tmp, d / "r")
                mutate(d / "r")
                o = d / "out"
                ctx = Ctx(d / "r", resolve_commit(d / "r", "HEAD"), synth_profile_clone(prof), AccessLog(None))
                try:
                    if phase == "plan":
                        cmd_plan(ctx, out=io.StringIO())
                    else:
                        cmd_build(ctx, o)
                    t(f"negatif: {name}", False, "hata beklenirken gecti")
                except BuildError as e:
                    t(f"negatif: {name}", expect in str(e), str(e)[:120])
            finally:
                shutil.rmtree(d, ignore_errors=True)

        def add_unlisted(r):
            lst = json.loads((r / "release_sha256_ieee14_v2.json").read_text())
            lst["runs/static_a_0411896d/extra.bin"] = "0" * 64
            (r / "release_sha256_ieee14_v2.json").write_text(json.dumps(lst))
        neg("tabloda olmayan release dosyasi", add_unlisted, "tabloda olmayan", "plan")

        def corrupt_g(r):
            p = r / "runs/static_a_0411896d/records_g0.npz"
            p.write_bytes(p.read_bytes() + b"x")
        neg("yanlis SHA (G dosyasi)", corrupt_g, "SHA uyusmuyor")

        def missing_g(r):
            (r / "runs/static_a_0411896d/records_g1.npz").unlink()
        neg("eksik dosya", missing_g, "diskte yok")

        def points_extra(r):
            p = r / "runs/ieee39_full_v1/points.json"
            d = json.loads(p.read_bytes())
            d["ekstra"] = 1
            b = json.dumps(d, indent=1).encode()
            p.write_bytes(b)
            lst = json.loads((r / "release_sha256_ieee39_v1.json").read_text())
            lst["runs/ieee39_full_v1/points.json"] = sha256_bytes(b)
            (r / "release_sha256_ieee39_v1.json").write_text(json.dumps(lst))
        neg("points.json ust duzeyinde ek alan", points_extra, "yalniz 'points'")

        def k4_token(r):
            p = r / "runs/ieee39_graph_v1_88d748d4/channel_map.json"
            b = json.dumps({"x": "g10_d0"}).encode()      # g10 = test grubu
            p.write_bytes(b)
            lst = json.loads((r / "release_sha256_ieee39_v1.json").read_text())
            lst["runs/ieee39_graph_v1_88d748d4/channel_map.json"] = sha256_bytes(b)
            (r / "release_sha256_ieee39_v1.json").write_text(json.dumps(lst))
        neg("K4 dosyasinda test grubu belirteci", k4_token, "yasakli grup belirteci")

        def k4_valuelist(r):
            p = r / "runs/ieee39_static_a_88d748d4/constants.json"
            d = json.loads(p.read_bytes())
            d["EKSTRA_HARITA"] = {str(g): 0.5 for g in range(12)}
            d.pop(next(k for k in d if k.startswith("K")))
            b = json.dumps(d, indent=1).encode()
            p.write_bytes(b)
            lst = json.loads((r / "release_sha256_ieee39_v1.json").read_text())
            lst["runs/ieee39_static_a_88d748d4/constants.json"] = sha256_bytes(b)
            (r / "release_sha256_ieee39_v1.json").write_text(json.dumps(lst))
        neg("K4 constants'ta izin listesi disi grup anahtarli harita", k4_valuelist, "K4 yapisal denetim FAIL")

        def row_mismatch(r):
            p = r / "runs/ieee39_full_v1/labels.json"
            d = json.loads(p.read_bytes())
            k = next(iter(d))
            d[k]["group_id"] = 99
            b = json.dumps(d, indent=1).encode()
            p.write_bytes(b)
            lst = json.loads((r / "release_sha256_ieee39_v1.json").read_text())
            lst["runs/ieee39_full_v1/labels.json"] = sha256_bytes(b)
            (r / "release_sha256_ieee39_v1.json").write_text(json.dumps(lst))
        neg("K2 satirinda group_id tutarsiz", row_mismatch, "group_id/split tutarsiz")

        def wrong_map(r):
            p = r / "on_kayit/split_assignment_ieee39.json"
            p.write_bytes(p.read_bytes() + b" ")
            git(r, "add", "--", "on_kayit/split_assignment_ieee39.json")
            git(r, "commit", "-q", "-m", "harita bozuldu")
        neg("bolme haritasi SHA'si uyusmuyor", wrong_map, "SHA uyusmuyor")
        syn["gecti"] = all(x["ok"] for x in syn["testler"])
        report["sentetik"] = syn
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ------------------------------------------------------------------ (2) gercek veri
    ctx_sel = Ctx(repo, commit, real_profile(), AccessLog(outdir / "access_log_secim.jsonl"),
                  kip="codetest-grup-secimi")
    load_split_maps(ctx_sel)
    groups = pick_codetest_groups(ctx_sel)
    ctx_sel.log.close()
    real = {"groups": {k: sorted(v) for k, v in groups.items()},
            "grup_secimi": "her sistemde ana kosudan (ilk harita dosyasi) ve ek kosudan birer egitim (train) grubu; "
                           "bolme haritasi commit C'den",
            "k2_kapsami": "K2 satirlari yalniz secilen gruplara daraltildi; K2b turevleri tum gruplari tasir",
            "kalibrasyon_k2_turevleri": "BOS: kod sinamasinda kalibrasyon satirlari hicbir arsive yazilmadi; "
                                        "kalibrasyon zip'lerinde K2 turevleri bos (labels {}, points {points: []}, "
                                        "s4_cct 0 bayt); K4 ve K2b disinda icerik yok"}
    runs = []
    for i in (1, 2):
        o = outdir / f"gercek_cikti_{i}"
        if o.exists():
            raise BuildError(f"kod sinamasi ciktisi zaten var, ezilmez: {o}")
        log = AccessLog(outdir / f"access_log_run{i}.jsonl")
        ctx = Ctx(repo, commit, real_profile(), log, groups=groups, kod_sinamasi=True,
                  kip="codetest-gercek-build --groups")
        res = cmd_build(ctx, o)
        runs.append((o, res, ctx))
    shas = [{n: a["sha256"] for n, a in r[1]["manifest"]["arsivler"].items()} for r in runs]
    real["belirlenimcilik"] = {
        "arsiv_sha_ayni": shas[0] == shas[1],
        "manifest_bayt_esit": (runs[0][0] / "ajan/manifest.json").read_bytes() == (runs[1][0] / "ajan/manifest.json").read_bytes(),
        "sha256_uretim1": shas[0], "sha256_uretim2": shas[1]}
    o, res, ctx = runs[0]
    d4 = d4_report(ctx, o, res)        # s4_plan.json okumalari gunluge yazilir (gunluk yeniden acilir)
    ctx.log.close()
    real["d4_karsilastirma"] = d4
    chk = verify_outputs(ctx, o, res)
    real["bagimsiz_kontroller"] = {"toplam": len(chk), "basarisiz": [x for x in chk if not x["ok"]],
                                   "ok": all(x["ok"] for x in chk)}
    real["turev_satir_sayilari"] = {
        sysn: {p: v for p, v in res["stats"][sysn]["k2"].items()} for sysn in ctx.profile}
    real["arsiv_girdi_ozeti"] = {
        zn: {"sha256": a["sha256"], "boyut": a["boyut"], "girdi": a["girdi_sayisi"], "g_dosya": a["g_dosya_sayisi"]}
        for zn, a in res["manifest"]["arsivler"].items()}
    real["constants_anahtar_sayilari"] = {
        p: len(info["anahtarlar"]) for sysn in ctx.profile
        for p, info in res["stats"][sysn]["k4"].items() if "anahtarlar" in info}
    real["gecti"] = (real["belirlenimcilik"]["arsiv_sha_ayni"] and real["belirlenimcilik"]["manifest_bayt_esit"]
                     and all(x["ok"] for x in d4 if "tam paket" not in x["kontrol"]) and real["bagimsiz_kontroller"]["ok"])
    # ---- kart 8: gercek depoda --kisitli (release zip'leri atlanir: yalniz depo_tam + yerel_ekler)
    kruns = []
    for i in (1, 2):
        o = outdir / f"gercek_kisitli_{i}"
        lg = AccessLog(outdir / f"access_log_kisitli{i}.jsonl")
        lg.header(commit, "codetest-gercek-kisitli --atla-release")
        kd = cmd_kisitli(repo, o, real_profile(), lg, commit, outdir / f"gercek_kisitli_{i}_kayit.json",
                         atla_release=True)
        kruns.append((o, kd))
    kchk = verify_kisitli(repo, commit, kruns[0][0] / "KISITLI_tam_veri", kruns[0][1])
    kd0 = kruns[0][1]
    c8 = commit[:8]
    kres = {
        "release_zipleri": "ATLANDI (kod sinamasi; --atla-release): kopyalanmadi, indirilmedi; SHA256SUMS yalniz iki zip",
        "depo_tam": {"ad": f"depo_tam_{c8}.zip", "sha256": kd0["zip_sha256"][f"depo_tam_{c8}.zip"],
                     "boyut": kd0["zip_boyut"][f"depo_tam_{c8}.zip"]},
        "yerel_ekler": {"sha256": kd0["zip_sha256"]["yerel_ekler.zip"], "boyut": kd0["zip_boyut"]["yerel_ekler.zip"]},
        "yerel_sayilar": kd0["yerel"]["sayilar"], "beklenen": kd0["yerel"]["beklenen"],
        "fark_beklenene": kd0["yerel"]["fark_beklenene"],
        "release_listelerinden_dislanan": kd0["yerel"]["release_listelerinden_dislanan"],
        "belirlenimcilik": {n: kruns[0][1]["zip_sha256"][n] == kruns[1][1]["zip_sha256"][n]
                            for n in (f"depo_tam_{c8}.zip", "yerel_ekler.zip")},
        "kontroller": kchk, "ok": all(x["ok"] for x in kchk)}
    real["kisitli"] = kres
    real["gecti"] = bool(real["gecti"] and kres["ok"] and all(kres["belirlenimcilik"].values()))
    # plan toplamlari (gercek)
    import io
    buf = io.StringIO()
    pctx = Ctx(repo, commit, real_profile(), AccessLog(outdir / "access_log_plan.jsonl"), kip="codetest-plan")
    real["plan_ozeti"] = cmd_plan(pctx, out=buf)
    pctx.log.close()
    report["gercek"] = real
    report["genel_gecti"] = bool(report["sentetik"].get("gecti") and real["gecti"])
    (outdir / "report.json").write_bytes(jdump(report) + b"\n")
    return report


# --------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--kisitli", action="store_true")
    mode.add_argument("--codetest", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--commit")
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--access-log", type=Path, default=None)
    ap.add_argument("--kisitli-kayit", type=Path, default=None,
                    help="--kisitli'nin yazdigi / --build'in okudugu kayit (varsayilan runs/drive_paket_v1/kisitli_kayit.json)")
    ap.add_argument("--atla-release", action="store_true",
                    help="yalniz kod sinamasi: release zip'lerini kopyalama/indirme (cikti 'codetest' altinda olmali)")
    ap.add_argument("--groups", nargs="+", metavar="SISTEM=N,N",
                    help="yalniz kod sinamasi: yalniz TRAIN gruplari; G dosyalari ve K2 satirlari yalniz bu gruplardan, kalibrasyon K2 turevleri bos (ornek: ieee14=2,60 ieee39=0,61)")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    default_log = repo / "runs" / "drive_paket_v1" / "access_log.jsonl"
    try:
        if a.codetest:
            out = (a.out or (repo / "runs" / "drive_paket_v1" / "codetest_r2")).resolve()
            commit = resolve_commit(repo, a.commit or "HEAD")
            rep = run_codetest(repo, out, commit)
            print(f"kod sinamasi: genel_gecti={rep['genel_gecti']} rapor={out / 'report.json'}")
            return 0 if rep["genel_gecti"] else 1
        if a.plan:
            commit = resolve_commit(repo, a.commit or "HEAD")
            ctx = Ctx(repo, commit, real_profile(), AccessLog((a.access_log or default_log).resolve()), kip="plan")
            cmd_plan(ctx)
            ctx.log.close()
            return 0
        if a.build:
            if not a.out or not a.commit:
                ap.error("--build icin --out ve --commit gerekli")
            commit = resolve_commit(repo, a.commit)
            groups = None
            if a.groups:
                groups = {}
                for tok in a.groups:
                    s, _, lst = tok.partition("=")
                    groups[s] = {int(x) for x in lst.split(",") if x != ""}
            log = AccessLog((a.access_log or default_log).resolve())
            ctx = Ctx(repo, commit, real_profile(), log, groups=groups, kod_sinamasi=groups is not None,
                      kip="build" + (" --groups (kod sinamasi)" if groups else ""))
            ctx.kisitli_kayit = (a.kisitli_kayit or (repo / "runs" / "drive_paket_v1" / "kisitli_kayit.json")).resolve()
            res = cmd_build(ctx, a.out.resolve())
            m = res["manifest"]
            print(f"build tamam: commit {commit}")
            for n, ar in m["arsivler"].items():
                print(f"  {n}  {ar['sha256']}  {ar['boyut']} bayt  girdi={ar['girdi_sayisi']} (G={ar['g_dosya_sayisi']})")
            return 0
        if a.kisitli:
            if not a.out:
                ap.error("--kisitli icin --out gerekli")
            outp = a.out.resolve()
            if a.atla_release and not any(x.lower().startswith("codetest") for x in outp.parts):
                raise BuildError("--atla-release yalniz '.../codetest*/...' altindaki cikti icin")
            commit = resolve_commit(repo, a.commit or "HEAD")
            log = AccessLog((a.access_log or default_log).resolve())
            log.header(commit, "kisitli" + (" --atla-release (kod sinamasi)" if a.atla_release else ""))
            kp = (a.kisitli_kayit or (repo / "runs" / "drive_paket_v1" / "kisitli_kayit.json")).resolve()
            kd = cmd_kisitli(repo, outp, real_profile(), log, commit, kp, atla_release=a.atla_release)
            for n, h in kd["zip_sha256"].items():
                print(f"  {n}  {h}  {kd['zip_boyut'][n]} bayt")
            print(f"  yerel: {kd['yerel']['sayilar']} beklenen {kd['yerel']['beklenen']}")
            return 0
    except BuildError as e:
        print(f"HATA: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
