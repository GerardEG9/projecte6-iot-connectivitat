import csv
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp


def carrega_dades(carpeta: Path):
    coords_disp, tipus_disp, transit, importancia = [], [], [], []
    with open(carpeta / "dispositius.csv", mode="r", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            coords_disp.append([float(fila["x_m"]), float(fila["y_m"])])
            tipus_disp.append(fila["tipus"])
            transit.append(float(fila["transit_msg_h"]))
            importancia.append(float(fila["importancia"]))

    noms_ubic, coords_ubic = [], []
    with open(carpeta / "ubicacions.csv", mode="r", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            noms_ubic.append(fila["nom"])
            coords_ubic.append([float(fila["x_m"]), float(fila["y_m"])])

    params = {}
    with open(carpeta / "parametres.csv", mode="r", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            params[fila["parametre"]] = float(fila["valor"])

    R, T, K = params["R"], params["T"], int(params["K"])
    coords_disp = np.array(coords_disp)
    coords_ubic = np.array(coords_ubic)

    # Distància euclidiana (m) entre cada dispositiu i cada ubicació candidata
    dist = np.linalg.norm(coords_disp[:, None, :] - coords_ubic[None, :, :], axis=2)
    a = (dist <= R).astype(int)

    return tipus_disp, noms_ubic, a, np.array(transit), np.array(importancia), R, T, K


def construeix_matrius(a, t, w, T, K):
    n, m = a.shape
    num_vars = n * m + m

    # Neguem els pesos (-w_i) perquè scipy minimitza i el nostre objectiu és maximitzar Z
    c = np.zeros(num_vars)
    for i in range(n):
        for j in range(m):
            c[i * m + j] = -w[i]

    A_ub, b_ub = [], []

    # (R1) Assignació única per dispositiu: sum_j x_ij <= 1
    for i in range(n):
        fila = np.zeros(num_vars)
        for j in range(m):
            fila[i * m + j] = 1.0
        A_ub.append(fila)
        b_ub.append(1.0)

    # (R2) Cobertura física i activació de passarel·la: x_ij - a_ij * y_j <= 0
    for i in range(n):
        for j in range(m):
            fila = np.zeros(num_vars)
            fila[i * m + j] = 1.0
            fila[n * m + j] = -float(a[i, j])
            A_ub.append(fila)
            b_ub.append(0.0)

    # (R3) Capacitat de trànsit per passarel·la: sum_i t_i * x_ij - T * y_j <= 0
    for j in range(m):
        fila = np.zeros(num_vars)
        for i in range(n):
            fila[i * m + j] = t[i]
        fila[n * m + j] = -T
        A_ub.append(fila)
        b_ub.append(0.0)

    # (R4) Pressupost màxim de passarel·les: sum_j y_j <= K
    fila = np.zeros(num_vars)
    for j in range(m):
        fila[n * m + j] = 1.0
    A_ub.append(fila)
    b_ub.append(float(K))

    return c, np.array(A_ub), np.array(b_ub)


def resol_principal(a, t, w, T, K):
    c, A_ub, b_ub = construeix_matrius(a, t, w, T, K)
    num_vars = len(c)
    return milp(
        c=c,
        integrality=np.ones(num_vars),
        bounds=Bounds(np.zeros(num_vars), np.ones(num_vars)),
        constraints=LinearConstraint(A_ub, -np.inf, b_ub),
    )


def resol_cobertura_total(a, t, T):
    n, m = a.shape
    num_vars = n * m + m

    c = np.zeros(num_vars)
    c[n * m :] = 1.0

    files, limit_inf, limit_sup = [], [], []

    # (R1') Igualtat estricta: tots els dispositius han de quedar connectats (sum_j x_ij = 1)
    for i in range(n):
        fila = np.zeros(num_vars)
        for j in range(m):
            fila[i * m + j] = 1.0
        files.append(fila)
        limit_inf.append(1.0)
        limit_sup.append(1.0)

    # (R2) Cobertura física i activació
    for i in range(n):
        for j in range(m):
            fila = np.zeros(num_vars)
            fila[i * m + j] = 1.0
            fila[n * m + j] = -float(a[i, j])
            files.append(fila)
            limit_inf.append(-np.inf)
            limit_sup.append(0.0)

    # (R3) Capacitat de trànsit
    for j in range(m):
        fila = np.zeros(num_vars)
        for i in range(n):
            fila[i * m + j] = t[i]
        fila[n * m + j] = -T
        files.append(fila)
        limit_inf.append(-np.inf)
        limit_sup.append(0.0)

    return milp(
        c=c,
        integrality=np.ones(num_vars),
        bounds=Bounds(np.zeros(num_vars), np.ones(num_vars)),
        constraints=LinearConstraint(np.array(files), limit_inf, limit_sup),
    )


def main():
    # 1. VALIDACIÓ AMB L'EXEMPLE REDUÏT (6 dispositius, 3 ubicacions, T=3, K=2)
    a_ex = np.array([
        [1, 0, 0], [1, 0, 0], [1, 1, 0],
        [1, 1, 0], [0, 1, 1], [0, 0, 1],
    ], dtype=int)
    res_ex = resol_principal(a_ex, np.ones(6), np.ones(6), T=3.0, K=2)
    z_ex = int(round(-res_ex.fun))
    y_ex = [j + 1 for j in range(3) if round(res_ex.x[18 + j]) == 1]
    assert res_ex.status == 0 and z_ex == 5
    print(f"[1] Validació exemple petit (K=2): Z = {z_ex} (esperat: 5) | Ubicacions: {y_ex}")

    # 2. CÀRREGA DE DADES I INTEGRITAT DEL PROBLEMA REAL
    carpeta = Path(__file__).parent / "dades"
    tipus_disp, noms_ubic, a, t, w, R, T, K = carrega_dades(carpeta)
    n, m = a.shape
    num_vars = n * m + m
    aillats = int((a.sum(axis=1) == 0).sum())
    print(f"[2] Dades reals: n={n}, m={m} ({num_vars} vars binàries) | "
          f"Trànsit: {int(t.sum())}/{int(K*T)} msg/h | Aïllats: {aillats}")

    # 3. COTA SUPERIOR (RELAXACIÓ LINEAL) VS. SOLUCIÓ ÒPTIMA ENTERA (K = 3)
    c, A_ub, b_ub = construeix_matrius(a, t, w, T, K)
    res_lp = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=[(0, 1)] * num_vars, method="highs")
    res_opt = resol_principal(a, t, w, T, K)

    z_opt = int(round(-res_opt.fun))
    x_opt = np.round(res_opt.x[: n * m]).reshape((n, m)).astype(int)
    y_opt = np.round(res_opt.x[n * m :]).astype(int)
    sensors = sum(1 for i in range(n) if tipus_disp[i] == "sensor_sol" and x_opt[i].sum() == 1)
    estacions = sum(1 for i in range(n) if tipus_disp[i] == "estacio_meteo" and x_opt[i].sum() == 1)

    print(f"\n[3] Model principal (K = {K} passarel·les):")
    print(f"    Estat solver: {res_opt.status} (Òptim) | Cota relaxació lineal: {-res_lp.fun:.2f}")
    print(f"    Valor òptim Z = {z_opt} / {int(w.sum())} punts | "
          f"Connectats: {x_opt.sum()}/{n} ({sensors}/100 sensors, {estacions}/20 estacions)")
    for j in range(m):
        if y_opt[j] == 1:
            n_d = int(x_opt[:, j].sum())
            tr = int((x_opt[:, j] * t).sum())
            print(f"      -> {noms_ubic[j]:<20} {n_d:>2} disp. | {tr:>3}/{int(T)} msg/h ({tr/T*100:.1f}%)")

    # 4. ANÀLISI DE SENSIBILITAT SEGONS EL PRESSUPOST (K = 1, 2, 3, 4)
    print("\n[4] Sensibilitat segons nombre de passarel·les (K):")
    for k_val in range(1, 5):
        r_k = resol_principal(a, t, w, T, k_val)
        x_k = np.round(r_k.x[: n * m]).reshape((n, m)).astype(int)
        tr_k = int((x_k.sum(axis=1) * t).sum())
        print(f"    K = {k_val}: Z = {int(round(-r_k.fun)):>3}/140 | "
              f"Connectats = {x_k.sum():>3}/120 | Trànsit = {tr_k:>3}/{int(k_val*T)} msg/h")

    # 5. VARIANT COBERTURA TOTAL (MÍNIM DE PASSAREL·LES PER AL 100%)
    res_cob = resol_cobertura_total(a, t, T)
    y_cob = np.round(res_cob.x[n * m :]).astype(int)
    triades_cob = [noms_ubic[j] for j in range(m) if y_cob[j] == 1]
    print(f"\n[5] Variant cobertura total (100% connectats): mínim {int(round(res_cob.fun))} passarel·les")
    print(f"    Ubicacions: {', '.join(triades_cob)}")


if __name__ == "__main__":
    main()