# Graf npz dosyaları → torch_geometric.data.Data (plan_taslak/GRAF_VERI_EKI_PLANI.md v0.3.1, G1; G-A1, G-A7).
# Torch isteğe bağlıdır: NumPy katmanı (build_arrays / iter_arrays) torch'suz çalışır; to_pyg / load_dataset torch yoksa ImportError verir.
#   * NaN → 0 doldurma YALNIZ burada yapılır; doldurulan sütunlar için sonlu-maske sütunu eklenir (graph_schema_1.0.json: nan_possible).
#   * Kenarlar iki yönlüdür: ilk NL kenar F→T (yön bayrağı 0), sonraki NL kenar T→F (yön bayrağı 1). Ters kenar ölçüm değerlerini (z, sigma, r_N) taşımaz
#     (0 ve sonlu-maske 0); yalnız maske sütunlarını ve statik/aktiflik alanlarını taşır (G-A1: TAP/PHI asimetriktir, yön bayrağı ayırt eder).
#   * record_id kimlik olarak Data.record_id'de durur; hiçbir düğüm/kenar özelliğine girmez.
#   * Normalizasyon uygulanmaz (norm_train.json ayrı; G-A3).
import os, json
import numpy as np

def _require_torch():
    try:
        import torch
        from torch_geometric.data import Data
    except ImportError as e:
        raise ImportError('pyg_loader.to_pyg / load_dataset torch ve torch_geometric gerektirir (kurulu değil); NumPy katmanı build_arrays torch\'suz çalışır') from e
    return torch, Data

def load_static(path):
    with np.load(path, allow_pickle=False) as d: return {k: d[k] for k in d.files}

def load_schema(path):
    with open(path, encoding='utf-8') as f: return json.load(f)

def feature_layout(static, schema):
    """Düğüm ve kenar özellik adları (sıra: statik | sütunlar | sonlu-maskeler [| aktiflik])."""
    ncols = schema['node_columns']; ecols = schema['edge_columns']
    nfin = [d['name'] + '__finite' for d in ncols if d['nan_possible']]; efin = [d['name'] + '__finite' for d in ecols if d['nan_possible']]
    node_names = [str(x) for x in static['node_attr_names']] + [d['name'] for d in ncols] + nfin
    edge_names = [str(x) for x in static['edge_attr_names']] + ['dir_reverse'] + [d['name'] for d in ecols] + efin + ['edge_active']
    for nm in node_names + edge_names:
        if nm == 'record_id' or nm.startswith('record_id'): raise ValueError('record_id özellik olamaz')
    return node_names, edge_names

def build_arrays(static, schema, rec):
    """rec: np.load(graph_records_*.npz) sözlüğü. Döner: x (n,NB,Fn), edge_index (2,2NL), edge_attr (n,2NL,Fe), J, iters, record_id, adlar."""
    xn = np.asarray(rec['x_node'], np.float64); xe = np.asarray(rec['x_edge'], np.float64); act = np.asarray(rec['edge_active'], np.float64)
    n, NB, _ = xn.shape; NL = xe.shape[1]
    ncols = schema['node_columns']; ecols = schema['edge_columns']
    # düğümler
    fin_n = [np.isfinite(xn[:, :, i]) for i, d in enumerate(ncols) if d['nan_possible']]
    xn_f = np.where(np.isfinite(xn), xn, 0.0)                                   # NaN → 0 yalnız burada
    stat = np.broadcast_to(static['node_attr'][None], (n, NB, static['node_attr'].shape[1]))
    x = np.concatenate([stat, xn_f] + [f[:, :, None].astype(np.float64) for f in fin_n], axis=2)
    # kenarlar: ileri (F→T)
    ei = np.asarray(static['edge_index'], np.int64)
    fin_e = [np.isfinite(xe[:, :, i]) for i, d in enumerate(ecols) if d['nan_possible']]
    xe_f = np.where(np.isfinite(xe), xe, 0.0)
    sa = np.broadcast_to(static['edge_attr'][None], (n, NL, static['edge_attr'].shape[1]))
    fwd = np.concatenate([sa, np.zeros((n, NL, 1)), xe_f] + [f[:, :, None].astype(np.float64) for f in fin_e] + [act[:, :, None]], axis=2)
    # ters: ölçüm değerleri (mask_avail dışı sütunlar) ve sonlu-maskeler 0
    rev = fwd.copy()
    ns = sa.shape[2]; off = ns + 1
    for j, d in enumerate(ecols):
        if d['field'] != 'mask_avail': rev[:, :, off + j] = 0.0
    rev[:, :, ns] = 1.0
    off_fin = off + len(ecols)
    rev[:, :, off_fin:off_fin + len(fin_e)] = 0.0
    edge_attr = np.concatenate([fwd, rev], axis=1)
    edge_index = np.concatenate([ei, ei[::-1]], axis=1)
    nn, en = feature_layout(static, schema)
    return dict(x=x, edge_index=edge_index, edge_attr=edge_attr, J=np.asarray(rec['J'], np.float64), iters=np.asarray(rec['iters'], np.int64),
                record_id=np.asarray(rec['record_id']).astype(str), node_feature_names=nn, edge_feature_names=en,
                edge_active=np.concatenate([act, act], axis=1))

def iter_arrays(static_path, schema_path, records_path):
    static = load_static(static_path); schema = load_schema(schema_path)
    with np.load(records_path, allow_pickle=False) as d: rec = {k: d[k] for k in d.files}
    A = build_arrays(static, schema, rec)
    for i in range(len(A['record_id'])):
        yield dict(x=A['x'][i], edge_index=A['edge_index'], edge_attr=A['edge_attr'][i], J=float(A['J'][i]), iters=int(A['iters'][i]),
                   record_id=str(A['record_id'][i]), edge_active=A['edge_active'][i])

def to_pyg(item):
    """Tek kayıt sözlüğü → torch_geometric.data.Data. record_id yalnız metadatadır (özellik değil)."""
    torch, Data = _require_torch()
    return Data(x=torch.as_tensor(item['x'], dtype=torch.float32), edge_index=torch.as_tensor(item['edge_index'], dtype=torch.long),
                edge_attr=torch.as_tensor(item['edge_attr'], dtype=torch.float32), J=torch.tensor([item['J']], dtype=torch.float32),
                iters=torch.tensor([item['iters']], dtype=torch.long), record_id=item['record_id'])

def load_dataset(graph_dir, stage, groups):
    """graph_dir klasöründeki graph_records_<sa|sb>_g<N>.npz dosyalarından Data listesi (stage 'a' | 'b')."""
    _require_torch()
    out = []
    for g in groups:
        p = os.path.join(graph_dir, f'graph_records_s{stage}_g{g}.npz')
        out += [to_pyg(it) for it in iter_arrays(os.path.join(graph_dir, 'graph_static.npz'), os.path.join(graph_dir, 'graph_schema_1.0.json'), p)]
    return out
