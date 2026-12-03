"""Genera les dades sintètiques del Projecte 6 (xarxa IoT agrícola amb LoRaWAN).

Crea tres fitxers CSV al costat d'aquest script:
  - dispositius.csv : 120 dispositius (100 sensors de sòl + 20 estacions meteorològiques)
  - ubicacions.csv  : 8 ubicacions candidates per instal·lar passarel·les
  - parametres.csv  : paràmetres globals del model (R, T, K)

Les dades són sintètiques. La llavor és fixa perquè tothom obtingui els mateixos fitxers.
Ús:  python genera_dades.py
"""
from pathlib import Path

import numpy as np

LLAVOR = 6            # número del projecte
COSTAT = 2000         # la finca fa 2000 m x 2000 m
N_SENSORS = 100       # sensors de sòl (humitat i temperatura)
N_ESTACIONS = 20      # estacions meteorològiques
R = 800               # abast d'una passarel·la (m)
T = 300               # capacitat d'una passarel·la (missatges/hora)
K = 3                 # nombre màxim de passarel·les

# Ubicacions candidates: punts de la finca amb corrent i connexió a Internet.
UBICACIONS = [
    ("Magatzem principal",     300,  300),
    ("Caseta de reg sud",     1000,  250),
    ("Hivernacle sud-est",    1700,  400),
    ("Bassa oest",             400, 1000),
    ("Centre de la finca",    1100, 1100),
    ("Hivernacle est",        1700, 1100),
    ("Caseta de reg nord",     500, 1700),
    ("Entrada nord-est",      1500, 1700),
]


def main():
    rng = np.random.default_rng(LLAVOR)
    carpeta = Path(__file__).parent

    # Posicions aleatòries uniformes dins la finca, arrodonides al metre.
    n = N_SENSORS + N_ESTACIONS
    xy = rng.uniform(0, COSTAT, size=(n, 2)).round(0).astype(int)

    with open(carpeta / "dispositius.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("id,tipus,x_m,y_m,transit_msg_h,importancia\n")
        for i in range(n):
            if i < N_SENSORS:
                tipus, transit, importancia = "sensor_sol", 6, 1
            else:
                tipus, transit, importancia = "estacio_meteo", 12, 2
            f.write(f"{i + 1},{tipus},{xy[i, 0]},{xy[i, 1]},{transit},{importancia}\n")

    with open(carpeta / "ubicacions.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("id,nom,x_m,y_m\n")
        for j, (nom, x, y) in enumerate(UBICACIONS, start=1):
            f.write(f"{j},{nom},{x},{y}\n")

    with open(carpeta / "parametres.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("parametre,valor,unitat,descripcio\n")
        f.write(f"R,{R},m,Abast efectiu d'una passarel·la\n")
        f.write(f"T,{T},missatges/hora,Capacitat d'una passarel·la\n")
        f.write(f"K,{K},passarel·les,Nombre màxim de passarel·les\n")

    # Resum per comprovar que les dades tenen sentit.
    ub = np.array([(x, y) for _, x, y in UBICACIONS])
    dist = np.linalg.norm(xy[:, None, :] - ub[None, :, :], axis=2)
    a = dist <= R
    transit = np.array([6] * N_SENSORS + [12] * N_ESTACIONS)
    print(f"Dispositius: {n}  |  Trànsit total: {transit.sum()} missatges/hora")
    print(f"Capacitat amb K={K} passarel·les: {K * T} missatges/hora")
    print("Dispositius a l'abast de cada ubicació (i el seu trànsit):")
    for j, (nom, _, _) in enumerate(UBICACIONS):
        print(f"  {j + 1}. {nom:<20} {a[:, j].sum():>3} dispositius, {transit[a[:, j]].sum():>4} msg/h")
    print(f"Dispositius sense cap ubicació a l'abast: {(~a.any(axis=1)).sum()}")


if __name__ == "__main__":
    main()
