# Bagimsiz yalniz-egitim noktasal denetim (G3 sonuc gate, IEEE39). Yalniz train gruplari acilir. Depoya yazmaz.
import json, numpy as np, re
R = r"E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset"
G = R + "/runs/ieee39_graph_v1_88d748d4"; SA = "ieee39_static_a_88d748d4"; SB = "ieee39_static_b_88d748d4"
C = json.load(open(f"{R}/runs/{SA}/constants.json", encoding="utf-8"))
GS = {int(k): v for k, v in C["group_splits"].items()}; TR = sorted(g for g, s in GS.items() if s == "train")
CM = json.load(open(G + "/channel_map.json", encoding="utf-8")); RP = json.load(open(G + "/report.json", encoding="utf-8"))
NB, NL, REF = C["NB"], C["NL"], C["REF"]; NC = len(C["KIND"]); MW = 3 * NB + 2 * NL
ncol = {n: i for i, n in enumerate(CM["node_columns"])}; ecol = {n: i for i, n in enumerate(CM["edge_columns"])}
oth = [k for k in range(NB) if k != REF]; TI = [k if k < REF else k - 1 for k in oth]; VI = [NB - 1 + k for k in oth]; RI = NB - 1 + REF
def same(a, b):
    a = np.ascontiguousarray(a); b = np.ascontiguousarray(b); return a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()
def canon(x):
    x = x.copy(); a = x[:, RI] < 0
    x[:, TI] = np.where(a[:, None], x[:, TI] + np.pi, x[:, TI]); x[:, RI] = np.where(a, -x[:, RI], x[:, RI])
    neg = x[:, VI] < 0; x[:, TI] = np.where(neg, x[:, TI] + np.pi, x[:, TI]); x[:, VI] = np.where(neg, -x[:, VI], x[:, VI])
    th = x[:, :NB - 1]; x[:, :NB - 1] = th - 2 * np.pi * np.round(th / (2 * np.pi)); return x
def kind(xraw):
    rt = xraw[:, :NB - 1]; wrap = np.any((rt - 2 * np.pi * np.round(rt / (2 * np.pi))) != rt, axis=1)
    sign = (xraw[:, RI] < 0) | np.any(xraw[:, VI] < 0, axis=1); return wrap, sign
ex = RP["stages"]["b"]["alias_examples_train"]
alias_groups = sorted({int(r.split(":")[1].split("_")[0][1:]) for k in ("sign_only", "both") for r in ex[k]})
sel = {("a", TR[0]), ("a", TR[-1]), ("b", TR[0]), ("b", TR[-1])} | {("b", g) for g in alias_groups}
opened = []
for st, g in sorted(sel):
    assert GS[g] == "train"
    sp = f"{R}/runs/{SA if st == 'a' else SB}/records_g{g}.npz"; gp = f"{G}/graph_records_s{st}_g{g}.npz"; opened += [sp, gp]
    D = np.load(sp, allow_pickle=False); Gr = np.load(gp, allow_pickle=False)
    assert set(np.unique(D["split"].astype(str))) == {"train"}
    keep = D["se_code"].astype(str) == "ok"
    if st == "b": keep &= D["feasible"] == 1
    n = int(keep.sum()); ok = {}
    ok["rid"] = np.array_equal(Gr["record_id"].astype(str), D["record_id"].astype(str)[keep])
    XN, XE = Gr["x_node"], Gr["x_edge"]
    z = np.full((n, NC), np.nan); sg = np.full((n, NC), np.nan); mk = np.zeros((n, NC)); rn = np.full((n, MW), np.nan)
    for r in CM["channels"]:
        X, cols = (XE, ecol) if r["scope"] == "edge" else (XN, ncol); c = r["channel"]; i = r["index"]
        z[:, c] = X[:, i, cols[r["z_col"]]]; sg[:, c] = X[:, i, cols[r["sigma_col"]]]; mk[:, c] = X[:, i, cols[r["mask_col"]]]
        if r["rN_col"]: rn[:, r["rN_channel"]] = X[:, i, cols[r["rN_col"]]]
    ok["z"] = same(z, D["z"][keep].astype(np.float64)); ok["sigma"] = same(sg, D["sigma"][keep].astype(np.float64))
    ok["mask"] = np.array_equal(mk != 0, D["mask_avail"][keep].astype(bool)); ok["r_N"] = same(rn, D["r_N"][keep].astype(np.float64))
    xraw = D["x_hat"][keep].astype(np.float64)
    th_nodes = XN[:, :, ncol["xhat_theta"]]; xh = np.empty((n, 2 * NB - 1)); xh[:, TI] = th_nodes[:, oth]; xh[:, NB - 1:] = XN[:, :, ncol["xhat_V"]]
    ok["xhat_canon"] = same(xh, canon(xraw)); ok["ref_theta0"] = bool((th_nodes[:, REF] == 0).all())
    ok["V_nonneg"] = bool((xh[:, NB - 1:] >= 0).all()); ok["theta_in_pi"] = bool((np.abs(xh[:, :NB - 1]) <= np.pi).all())
    w, s = kind(xraw); kc = dict(wrap_only=int((w & ~s).sum()), sign_only=int((s & ~w).sum()), both=int((w & s).sum()))
    ok["J"] = same(Gr["J"], D["J"][keep].astype(np.float64)); ok["iters"] = np.array_equal(Gr["iters"], D["iters"][keep].astype(np.int64))
    tid = D["topology_id"].astype(str)[keep]; ea = np.ones((n, NL), np.int64)
    for k, t in enumerate(tid):
        if t != "base": ea[k, C["LINE_IDX"].index(t[3:])] = 0
    ok["edge_active"] = np.array_equal(Gr["edge_active"].astype(np.int64), ea)
    ok["keys"] = sorted(Gr.files) == sorted(["record_id", "x_node", "x_edge", "edge_active", "J", "iters"])
    print(f"{st}_g{g}", "n", n, "n1", int((tid != "base").sum()), "kinds", kc, "all_ok", all(ok.values()), {k: v for k, v in ok.items() if not v})
for st, sdir in (("a", SA), ("b", SB)):
    t = dict(wrap_only=0, sign_only=0, both=0)
    for g in TR:
        p = f"{R}/runs/{sdir}/records_g{g}.npz"; opened.append(p); D = np.load(p, allow_pickle=False)
        keep = D["se_code"].astype(str) == "ok"
        if st == "b": keep &= D["feasible"] == 1
        w, s = kind(D["x_hat"][keep].astype(np.float64)); t["wrap_only"] += int((w & ~s).sum()); t["sign_only"] += int((s & ~w).sum()); t["both"] += int((w & s).sum())
    print("train kinds recomputed", st, t, "report", {k: RP["stages"][st]["splits"]["train"]["canon"][k] for k in t})
S = np.load(G + "/graph_static.npz", allow_pickle=False)
print("graph_static", dict(edge_index=np.array_equal(S["edge_index"], np.array([C["F"], C["T"]])), edge_attr=same(S["edge_attr"], np.stack([np.array(C[k], np.float64) for k in ("GHK", "BHK", "BH", "TAP", "PHI")], 1)),
      line_idx=list(S["line_idx"].astype(str)) == [str(x) for x in C["LINE_IDX"]], ref=int(S["ref_bus"][0]) == REF, gen_bus=list(S["gen_bus"]) == list(C["GEN_BUS"]),
      zi_buses=sorted(S["zi_buses"].tolist()) == sorted(C["ZI_BUS_IDX"])))
N = json.load(open(G + "/norm_train.json", encoding="utf-8")); KIND = C["KIND"]; ZI = set(C["ZI"])
vals = {k: [] for k in ("V", "P", "Pf", "Pg")}
for g in TR:
    D = np.load(f"{R}/runs/{SA}/records_g{g}.npz", allow_pickle=False); keep = D["se_code"].astype(str) == "ok"
    z = D["z"][keep].astype(np.float64); m = D["mask_avail"][keep].astype(bool)
    for k in vals:
        ch = [c for c in range(NC) if KIND[c] == k and c not in ZI]; zz = z[:, ch]; mm = m[:, ch] & np.isfinite(zz); vals[k].append(zz[mm])
for k, L in vals.items():
    v = np.concatenate(L); d = N["z"][k]
    print("norm", k, "n", v.size == d["n"], "mean_err", abs(v.mean() - d["mean"]), "std0_err", abs(v.std() - d["std"]), "minmax", v.min() == d["min"] and v.max() == d["max"])
print("opened", len(set(opened)), "all train:", all(GS[int(re.search(r"_g(\d+)\.npz$", p).group(1))] == "train" for p in opened), "alias groups", alias_groups)
