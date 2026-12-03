# Projecte 6 — Optimització de la connectivitat en una xarxa IoT agrícola

Projecte de l'assignatura *Ajust de Models d'Optimització* (UAB, 3r curs).
Tema: optimització de la gestió del trànsit de xarxa per a dispositius IoT.

## El problema

Una finca de 2 km × 2 km té 120 dispositius (100 sensors de sòl i 20 estacions meteorològiques) que envien mesures per ràdio (LoRaWAN) a unes antenes anomenades passarel·les. Hi ha 8 llocs on es pot instal·lar una passarel·la, però només hi ha pressupost per a 3, i cada una pot atendre 300 missatges per hora.

Decidim on es posen les passarel·les i quin dispositiu es connecta a quina, per **maximitzar el nombre de dispositius connectats**. El model és de programació lineal entera binària.

## Contingut

| Fitxer | Què és |
|---|---|
| [`model_matematic.md`](model_matematic.md) | Model complet: conjunts, paràmetres, variables, funció objectiu, restriccions, exemple resolt a mà i variant de cobertura total |
| [`dades/dispositius.csv`](dades/dispositius.csv) | Els 120 dispositius: tipus, coordenades (m), trànsit (missatges/hora) i importància |
| [`dades/ubicacions.csv`](dades/ubicacions.csv) | Les 8 ubicacions candidates per a passarel·les |
| [`dades/parametres.csv`](dades/parametres.csv) | Abast (800 m), capacitat (300 missatges/hora) i nombre màxim de passarel·les (3) |
| [`dades/genera_dades.py`](dades/genera_dades.py) | Script que genera els tres fitxers anteriors |
| [`resol_model.py`](resol_model.py) | Script en Python (`SciPy` / HiGHS) que valida l'exemple reduït, resol el model principal, calcula la cota lineal i analitza la sensibilitat ($K=1\dots4$) |

## Dades

Les dades són **sintètiques**. Les posicions dels dispositius són aleatòries uniformes dins la finca, amb llavor fixa (6) perquè el resultat sigui reproduïble. Per tornar-les a generar cal Python 3 i NumPy:

```
python dades/genera_dades.py
```

Amb aquestes dades, el trànsit total és de 840 missatges/hora i la capacitat de 3 passarel·les és de 900. Tots els dispositius tenen almenys una ubicació a menys de 800 m.

## Resultats principals

- **Model principal (K = 3):** Valor òptim **Z = 129 / 140 punts** (cota superior contínua: 130,11), amb **110 / 120 dispositius connectats** (91/100 sensors de sòl i 19/20 estacions meteorològiques).
- **Ubicacions seleccionades:** *Caseta de reg sud* (31 disp., 246/300 msg/h), *Hivernacle est* (38 disp., 264/300 msg/h) i *Caseta de reg nord* (41 disp., 264/300 msg/h).
- **Variant cobertura total (100 % connectats):** Calen com a mínim **4 passarel·les** (*Magatzem principal*, *Hivernacle sud-est*, *Caseta de reg nord* i *Entrada nord-est*).

## Estat

- [x] Model matemàtic
- [x] Dades
- [x] Codi que resol el model
- [x] Validació de l'exemple reduït (Z = 5)
- [x] Obtenció de la solució òptima exacta
- [ ] Visualització i anàlisi de resultats
- [ ] Anàlisi teòric
- [ ] Informe final
