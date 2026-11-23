#!/usr/bin/env python3
"""Drive paketi v1: eğitim + doğrulama arşivi için örnek yükleyici.

Kullanım:
    python ornek_yukleme.py <ieee14_egitim_dogrulama.zip>
    python ornek_yukleme.py <ieee39_egitim_dogrulama.zip>

Zip'i açmadan okur. Bağımlılık: numpy ve standart kitaplık.

Yalnız `*_egitim_dogrulama.zip` okunur. Kalibrasyon arşivi, KISITLI klasör ve
test dosyaları açılmaz. Bir grubun bölmesi K2b türevinden (split_assignment.
egitim_dogrulama.json) okunur; bölmesi `train`/`val` olmayan grubun dosyasına
dokunulmaz.
"""
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np

EGITIM_BOLMELERI = ("train", "val")  # K2b'deki bölme yazımı
DSA_ANAHTARLARI = ("y_star_prim", "y_star")  # IEEE39 birincil, IEEE14


# ---------------------------------------------------------------- yardımcılar
def json_oku(z, yol):
    return json.loads(z.read(yol).decode("utf-8"))


def kok_bul(z):
    """Arşiv kökü (ör. 'ieee14_egitim_dogrulama/')."""
    return z.namelist()[0].split("/")[0] + "/"


def npz_oku(z, yol):
    # Pickle yok: dizgi dizileri <U dtype'ıdır.
    return np.load(io.BytesIO(z.read(yol)), allow_pickle=False)


def manifest_oku(zip_yolu):
    """`<zip klasörü>/../ajan/manifest.json` varsa okur (zip içinde yoktur)."""
    yol = Path(zip_yolu).resolve().parent.parent / "ajan" / "manifest.json"
    if not yol.is_file():
        return None
    return json.loads(yol.read_text(encoding="utf-8"))


# ------------------------------------------------------------- şema ve bölme
def sema_oku(z, kok):
    """İzin listesi: IEEE39'da allow_primary (kappa_id yok), yoksa allow."""
    ad = [n for n in z.namelist()
          if n.startswith(kok) and n.endswith("1.3.0.json")
          and "feature_schema" in n]
    if len(ad) != 1:
        raise SystemExit(f"feature_schema_*1.3.0.json bulunamadı: {ad}")
    sema = json_oku(z, ad[0])
    izin = sema.get("allow_primary", sema["allow"])
    yasak = {a for liste in sema["forbid"].values() for a in liste}
    return ad[0][len(kok):], izin, yasak


def bolme_oku(z, kok):
    """Grup -> bölme; yalnız K2b türevinden. Kalibrasyon/test öğeleri karartılmıştır."""
    harita = {}
    for n in z.namelist():
        if n.startswith(kok) and n.endswith("split_assignment.egitim_dogrulama.json"):
            for oge in json_oku(z, n):
                harita[oge["group_id"]] = oge["split"]
    return harita


def dsa_etiketleri(z, kok):
    """op_id -> etiket sözlüğü (labels) ve nokta sözlüğü (points)."""
    etiket, nokta = {}, {}
    for n in z.namelist():
        if not n.startswith(kok):
            continue
        if n.endswith("labels.egitim_dogrulama.json"):
            etiket.update(json_oku(z, n))
        elif n.endswith("points.egitim_dogrulama.json"):
            for p in json_oku(z, n)["points"]:
                nokta[p["op_id"]] = p
    return etiket, nokta


# ------------------------------------------------------------ kayıt yükleme
def kayit_yukle(z, yol, izin, yasak, etiket, nokta):
    """Tek records_g<N>.npz: süz, izinli girdiyi ayır, c_A'yı hedef yap."""
    d = npz_oku(z, yol)
    alanlar = set(d.files)
    # Süzgeç: feasible = 1 ve se_code = ok (S-a'da feasible yok).
    m = d["se_code"] == "ok"
    if "feasible" in alanlar:
        m &= d["feasible"] == 1
    secilen = [a for a in izin if a in alanlar]
    eksik = [a for a in izin if a not in alanlar]
    X = {a: d[a][m] for a in secilen}
    # Kimlik sütunları girdi değildir; yalnız eşleme için ayrı tutulur.
    kimlik = {a: d[a][m] for a in ("record_id", "op_id", "group_id")}
    # DSA etiketi op_id ile eşlenir; yoksa -1.
    anahtar = next((k for k in DSA_ANAHTARLARI
                    if any(k in e for e in etiket.values())), None)
    dsa_y = np.full(m.sum(), -1, dtype=np.int64)
    dsa_G = np.full(m.sum(), -1, dtype=np.int64)
    n_etiket = n_nokta = 0
    for i, op in enumerate(kimlik["op_id"]):
        n_nokta += op in nokta
        e = etiket.get(op)
        if e is not None:
            n_etiket += 1
            if anahtar and e.get(anahtar) is not None:
                dsa_y[i] = e[anahtar]
            dsa_G[i] = e.get("G", -1)
    return {
        "X": X, "y": d["c_A"][m], "kimlik": kimlik, "dsa_y": dsa_y,
        "dsa_G": dsa_G, "dsa_anahtar": anahtar,
        "bilgi": {
            "alan_sayisi": len(alanlar), "satir": len(m), "suzgec_sonrasi": int(m.sum()),
            "eksik_izinli": eksik, "split": sorted(set(d["split"].tolist())),
            "etiketli": n_etiket, "noktali": n_nokta,
            "tamlik_disi": sorted(alanlar - set(izin) - yasak),
            "yasak_sizan": sorted(set(X) & yasak),
        },
    }


def grup_dosyalari(z, kok, bolme):
    """{('a'|'b', N): yol}; yalnız bölmesi eğitim/doğrulama olan gruplar."""
    bulunan = {}
    for n in z.namelist():
        mt = re.search(r"/(?:ieee39_)?static_([ab])_[^/]+/records_g(\d+)\.npz$", n)
        if not (n.startswith(kok) and mt):
            continue
        g = int(mt.group(2))
        if bolme.get(g) in EGITIM_BOLMELERI:  # test/kalibrasyon: sessizce geç
            bulunan[(mt.group(1), g)] = n
    return bulunan


# --------------------------------------------------------------------- ana
def ozet_yaz(ad, k):
    b = k["bilgi"]
    print(f"\n[{ad}] satır {b['satir']} -> süzgeç sonrası {b['suzgec_sonrasi']}, "
          f"kayıt alanı {b['alan_sayisi']}, split {b['split']}")
    for a, v in k["X"].items():
        print(f"  X[{a}] {v.dtype} {v.shape}")
    print(f"  izin listesinde olup kayıtta olmayan: {b['eksik_izinli']}")
    print(f"  hedef c_A {k['y'].dtype} {k['y'].shape}, sınıf sayımı "
          f"{dict(zip(*[x.tolist() for x in np.unique(k['y'], return_counts=True)]))}")
    print(f"  DSA ({k['dsa_anahtar']}): etiketli op_id {b['etiketli']}, "
          f"nokta kaydı {b['noktali']}, etiket değeri olan {(k['dsa_y'] >= 0).sum()}")
    print(f"  izinli ∩ yasak: {b['yasak_sizan']}; ne izinli ne yasak: {b['tamlik_disi']}")


def main(zip_yolu):
    # İzin listesi: yalnız eğitim + doğrulama arşivleri okunur.
    m = re.fullmatch(r"(ieee(?:14|39))_egitim_dogrulama\.zip", Path(zip_yolu).name)
    if not m:
        raise SystemExit("Yalnız ieee14_egitim_dogrulama.zip ya da ieee39_egitim_dogrulama.zip okunur.")
    manifest = manifest_oku(zip_yolu)
    if manifest:
        ad = Path(zip_yolu).name
        kayit = manifest["arsivler"].get(ad, {})
        h = hashlib.sha256()
        with open(zip_yolu, "rb") as f:  # büyük arşivler için parça parça
            for parca in iter(lambda: f.read(1 << 20), b""):
                h.update(parca)
        sha = h.hexdigest()
        if sha != kayit.get("sha256"):
            raise SystemExit(f"zip SHA manifestle uyuşmuyor ({ad}); arşiv bozuk ya da farklı sürüm.")
        print(f"manifest: kart={manifest['kart']}, commit={manifest['commit'][:10]}, zip SHA eşit")
    else:
        print("manifest.json bulunamadı (atlandı)")
    with zipfile.ZipFile(zip_yolu) as z:
        kok = kok_bul(z)
        if kok.rstrip("/") != f"{m.group(1)}_egitim_dogrulama":
            raise SystemExit(f"Arşiv kökü ({kok}) dosya adıyla uyuşmuyor.")
        sema_ad, izin, yasak = sema_oku(z, kok)
        bolme = bolme_oku(z, kok)
        etiket, nokta = dsa_etiketleri(z, kok)
        sayim = {s: sum(v == s for v in bolme.values())
                 for s in sorted(set(bolme.values()))}
        print(f"kök {kok}; şema {sema_ad}; izin listesi {len(izin)} alan")
        print(f"K2b grup sayımı (yalnız sayım): {sayim}")
        print(f"labels {len(etiket)} op_id, points {len(nokta)} op_id")
        dosyalar = grup_dosyalari(z, kok, bolme)
        gruplar = sorted({g for s, g in dosyalar if ("a", g) in dosyalar
                          and ("b", g) in dosyalar})
        if not gruplar:
            raise SystemExit("Eğitim/doğrulama grubunda S-a + S-b çifti yok.")
        g = gruplar[0]
        print(f"seçilen grup {g} (bölme {bolme[g]!r}); çiftli grup sayısı {len(gruplar)}")
        for s in ("a", "b"):
            k = kayit_yukle(z, dosyalar[(s, g)], izin, yasak, etiket, nokta)
            ozet_yaz(f"S-{s} g{g}", k)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1])
