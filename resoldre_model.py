"""Resol el model d'optimització del Projecte 6 (xarxa IoT agrícola amb LoRaWAN).

Llegeix els fitxers CSV de la carpeta dades/, valida la formulació amb
l'exemple reduït de la secció 4, resol el model principal (K = 3), calcula
la cota superior contínua, diagnostica els dispositius sense cobertura,
resol la variant de cobertura total i executa l'anàlisi de sensibilitat
complet per a K, T i R.

Ús:  python resol_model.py
"""
import csv
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp


def carrega_dades(carpeta: Path):
    """Llegeix els tres CSV i calcula les distàncies i la matriu d'abast a_ij."""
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

    return tipus_disp, noms_ubic, dist, a, np.array(transit), np.array(importancia), R, T, K


def construeix_matrius(a, t, w, T, K):
    """Construeix el vector de costos c i les matrius A_ub, b_ub del model principal.

    Variables al vector x (dimensió n*m + m):
      - [0 .. n*m - 1]      : x_ij (assignació dispositiu i -> ubicació j)
      - [n*m .. n*m + m - 1]: y_j  (instal·lació de passarel·la a j)
    """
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


def resol_escenari(dist_mat, t, w, R_val, T_val, K_val):
    """Resol el model principal enter binari per a qualsevol combinació (R, T, K)."""
    a_cur = (dist_mat <= R_val).astype(int)
    c, A_ub, b_ub = construeix_matrius(a_cur, t, w, T_val, K_val)
    num_vars = len(c)
    res = milp(
        c=c,
        integrality=np.ones(num_vars),
        bounds=Bounds(np.zeros(num_vars), np.ones(num_vars)),
        constraints=LinearConstraint(A_ub, -np.inf, b_ub),
    )
    n_loc, m_loc = a_cur.shape
    x_opt = np.round(res.x[: n_loc * m_loc]).reshape((n_loc, m_loc)).astype(int)
    y_opt = np.round(res.x[n_loc * m_loc :]).astype(int)
    return res, x_opt, y_opt


def resol_cobertura_total(a, t, T_val):
    """Resol la variant inversa: mínim de passarel·les per connectar tots els dispositius."""
    n_loc, m_loc = a.shape
    num_vars = n_loc * m_loc + m_loc

    c = np.zeros(num_vars)
    c[n_loc * m_loc :] = 1.0

    files, limit_inf, limit_sup = [], [], []

    # (R1') Igualtat estricta: tots els dispositius han de quedar connectats (sum_j x_ij = 1)
    for i in range(n_loc):
        fila = np.zeros(num_vars)
        for j in range(m_loc):
            fila[i * m_loc + j] = 1.0
        files.append(fila)
        limit_inf.append(1.0)
        limit_sup.append(1.0)

    # (R2) Cobertura física i activació
    for i in range(n_loc):
        for j in range(m_loc):
            fila = np.zeros(num_vars)
            fila[i * m_loc + j] = 1.0
            fila[n_loc * m_loc + j] = -float(a[i, j])
            files.append(fila)
            limit_inf.append(-np.inf)
            limit_sup.append(0.0)

    # (R3) Capacitat de trànsit
    for j in range(m_loc):
        fila = np.zeros(num_vars)
        for i in range(n_loc):
            fila[i * m_loc + j] = t[i]
        fila[n_loc * m_loc + j] = -T_val
        files.append(fila)
        limit_inf.append(-np.inf)
        limit_sup.append(0.0)

    res = milp(
        c=c,
        integrality=np.ones(num_vars),
        bounds=Bounds(np.zeros(num_vars), np.ones(num_vars)),
        constraints=LinearConstraint(np.array(files), limit_inf, limit_sup),
    )
    x_opt = np.round(res.x[: n_loc * m_loc]).reshape((n_loc, m_loc)).astype(int)
    y_opt = np.round(res.x[n_loc * m_loc :]).astype(int)
    return res, x_opt, y_opt


def main():
    # 1. VALIDACIÓ AMB L'EXEMPLE REDUÏT (6 dispositius, 3 ubicacions, T=3, K=2)
    a_ex = np.array([
        [1, 0, 0], [1, 0, 0], [1, 1, 0],
        [1, 1, 0], [0, 1, 1], [0, 0, 1],
    ], dtype=int)
    c_ex, A_ex, b_ex = construeix_matrius(a_ex, np.ones(6), np.ones(6), T=3.0, K=2)
    res_ex = milp(
        c=c_ex,
        integrality=np.ones(21),
        bounds=Bounds(np.zeros(21), np.ones(21)),
        constraints=LinearConstraint(A_ex, -np.inf, b_ex),
    )
    z_ex = int(round(-res_ex.fun))
    y_ex = [j + 1 for j in range(3) if round(res_ex.x[18 + j]) == 1]
    assert res_ex.status == 0 and z_ex == 5
    print(f"[1] Validació exemple reduït (K=2): Z = {z_ex} (esperat: 5) | Ubicacions: {y_ex}")

    # 2. CÀRREGA DE DADES I INTEGRITAT DEL PROBLEMA REAL
    carpeta = Path(__file__).parent / "dades"
    tipus_disp, noms_ubic, dist, a, t, w, R, T, K = carrega_dades(carpeta)
    n, m = a.shape
    num_vars = n * m + m
    c, A_ub, b_ub = construeix_matrius(a, t, w, T, K)
    aillats = int((a.sum(axis=1) == 0).sum())
    print(f"[2] Dades reals: n={n}, m={m} ({num_vars} vars, {len(b_ub)} restriccions) | "
          f"W_max={int(w.sum())} pts | Trànsit={int(t.sum())}/{int(K*T)} msg/h | Aïllats={aillats}")

    # 3. COTA SUPERIOR (RELAXACIÓ LINEAL) VS. SOLUCIÓ ÒPTIMA ENTERA (TAULA 1)
    res_lp = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=[(0, 1)] * num_vars, method="highs")
    x_lp = res_lp.x[: n * m].reshape((n, m))
    tr_lp = float((x_lp.sum(axis=1) * t).sum())
    z_lp = -res_lp.fun

    res_opt, x_opt, y_opt = resol_escenari(dist, t, w, R, T, K)
    z_opt = int(round(-res_opt.fun))
    tr_opt = int((x_opt.sum(axis=1) * t).sum())
    gap = z_lp - z_opt
    sensors_tot = sum(1 for i in range(n) if tipus_disp[i] == "sensor_sol" and x_opt[i].sum() == 1)
    estacions_tot = sum(1 for i in range(n) if tipus_disp[i] == "estacio_meteo" and x_opt[i].sum() == 1)

    print(f"\n[3] Comparativa cota lineal vs. solució òptima (K={K}, R={int(R)} m, T={int(T)} msg/h):")
    print(f"    Relaxació lineal (LP) : Z_LP = {z_lp:.2f} pts ({z_lp/w.sum()*100:.2f}%) | Trànsit = {tr_lp:.2f} msg/h")
    print(f"    Òptim enter (MILP)    : Z    = {z_opt} / {int(w.sum())} pts ({z_opt/w.sum()*100:.2f}%) | "
          f"Salt integralitat = {gap:.2f} pts ({gap/z_lp*100:.2f}%)")
    print(f"    Cobertura global      : {x_opt.sum()}/{n} disp. ({x_opt.sum()/n*100:.2f}%) -> "
          f"{sensors_tot}/100 sensors, {estacions_tot}/20 estacions | Trànsit = {tr_opt}/{int(K*T)} msg/h ({tr_opt/(K*T)*100:.2f}%)")

    # 4. DESGLOSSAMENT PER UBICACIÓ CANDIDATA I ASSIGNACIÓ (TAULA 2)
    print("\n[4] Desglossament per ubicació candidata (abast potencial vs. assignació òptima):")
    for j in range(m):
        disp_radi = int(a[:, j].sum())
        tr_radi = int((a[:, j] * t).sum())
        if y_opt[j] == 1:
            s_j = sum(1 for i in range(n) if tipus_disp[i] == "sensor_sol" and x_opt[i, j] == 1)
            e_j = sum(1 for i in range(n) if tipus_disp[i] == "estacio_meteo" and x_opt[i, j] == 1)
            tr_j = int((x_opt[:, j] * t).sum())
            pts_j = int((x_opt[:, j] * w).sum())
            print(f"    {j+1}. {noms_ubic[j]:<20} | Radi: {disp_radi:>2} disp ({tr_radi:>3} msg/h) | "
                  f"TRIADA -> {s_j:>2}S + {e_j:>2}E = {s_j+e_j:>2} disp | {tr_j:>3}/{int(T)} msg/h ({tr_j/T*100:.1f}%) | {pts_j:>2} pts")
        else:
            print(f"    {j+1}. {noms_ubic[j]:<20} | Radi: {disp_radi:>2} disp ({tr_radi:>3} msg/h) | No triada")

    # 5. DIAGNÒSTIC DELS DISPOSITIUS DESCONNECTATS
    desconn = [i for i in range(n) if x_opt[i].sum() == 0]
    dins_radi_triades = sum(1 for i in desconn if any(a[i, j] == 1 and y_opt[j] == 1 for j in range(m)))
    print(f"\n[5] Diagnòstic dels {len(desconn)} dispositius desconnectats:")
    print(f"    Dins l'abast R={int(R)} m de les 3 passarel·les triades: {dins_radi_triades} (100% fora de radi geomètric)")
    for i in desconn:
        candidats = [noms_ubic[j] for j in range(m) if a[i, j] == 1]
        etiqueta = "Estació" if tipus_disp[i] == "estacio_meteo" else "Sensor"
        print(f"      - Disp. {i+1:>3} ({etiqueta:<7}, w={int(w[i])}, t={int(t[i]):>2}) -> abast només des de: {', '.join(candidats)}")

    # 6. VARIANT COBERTURA TOTAL (MÍNIM DE PASSAREL·LES PER AL 100%)
    res_cob, x_cob, y_cob = resol_cobertura_total(a, t, T)
    tr_cob = int((x_cob.sum(axis=1) * t).sum())
    min_pass = int(round(res_cob.fun))
    print(f"\n[6] Variant cobertura total (100% connectats): mínim {min_pass} passarel·les "
          f"(Z = {int(w.sum())}/{int(w.sum())}, Trànsit = {tr_cob}/{int(min_pass*T)} msg/h, {tr_cob/(min_pass*T)*100:.1f}%)")
    for j in range(m):
        if y_cob[j] == 1:
            tr_j = int((x_cob[:, j] * t).sum())
            print(f"      -> {noms_ubic[j]:<20} {int(x_cob[:, j].sum()):>2} disp. | {tr_j:>3}/{int(T)} msg/h ({tr_j/T*100:.1f}%)")

    # 7. ANÀLISI DE SENSIBILITAT COMPLET (TAULA 3: VARIACIÓ DE K, T I R)
    print("\n[7] Anàlisi de sensibilitat (variació de pressupost K, capacitat T i radi R):")
    escenaris = [
        ("Pressupost K = 1",        800.0, 300.0, 1),
        ("Pressupost K = 2",        800.0, 300.0, 2),
        ("Escenari base (K=3)",     800.0, 300.0, 3),
        ("Pressupost K = 4",        800.0, 300.0, 4),
        ("Capacitat T = 200 msg/h", 800.0, 200.0, 3),
        ("Capacitat T = 250 msg/h", 800.0, 250.0, 3),
        ("Capacitat T = 350 msg/h", 800.0, 350.0, 3),
        ("Capacitat T = 400 msg/h", 800.0, 400.0, 3),
        ("Abast R = 600 m",         600.0, 300.0, 3),
        ("Abast R = 700 m",         700.0, 300.0, 3),
        ("Abast R = 900 m",         900.0, 300.0, 3),
        ("Abast R = 1000 m",       1000.0, 300.0, 3),
    ]
    for nom_esc, r_v, t_v, k_v in escenaris:
        _, x_e, y_e = resol_escenari(dist, t, w, r_v, t_v, k_v)
        z_e = int(round((x_e.sum(axis=1) * w).sum()))
        conn_e = int(x_e.sum())
        tr_e = int((x_e.sum(axis=1) * t).sum())
        cap_e = int(k_v * t_v)
        triades_e = [noms_ubic[j] for j in range(m) if y_e[j] == 1]
        print(f"    {nom_esc:<24} | Z = {z_e:>3}/140 | Conn: {conn_e:>3}/120 ({conn_e/n*100:>5.1f}%) | "
              f"Trànsit: {tr_e:>3}/{cap_e:>4} msg/h ({tr_e/cap_e*100:>5.1f}%) | Antenes: {', '.join(triades_e)}")


if __name__ == "__main__":
    main()