# Projecte 6 — Optimització de la connectivitat en una xarxa IoT agrícola

Projecte de l'assignatura *Ajust de Models d'Optimització* (UAB, 3r curs).
Tema: optimització de la gestió del trànsit de xarxa per a dispositius IoT.

## El problema

Una finca de 2 km × 2 km té 120 dispositius (100 sensors de sòl i 20 estacions meteorològiques) que envien mesures per ràdio (LoRaWAN) a unes antenes anomenades passarel·les. Hi ha 8 llocs on es pot instal·lar una passarel·la, però només hi ha pressupost per a 3, i cada una pot atendre 300 missatges per hora.

Decidim on es posen les passarel·les i quin dispositiu es connecta a quina, per **maximitzar la cobertura ponderada per la importància dels dispositius** (w = 1 per als sensors de sòl i w = 2 per a les estacions meteorològiques). El model és de programació lineal entera binària.

## Contingut

| Fitxer | Què és |
|---|---|
| [`model_matematic.md`](model_matematic.md) | Model complet: conjunts, paràmetres, variables, funció objectiu, restriccions, exemple resolt a mà i variant de cobertura total |
| [`resoldre_model.py`](resoldre_model.py) | Script en Python (`SciPy` / HiGHS) que valida l'exemple reduït, resol el model principal, calcula la cota lineal, diagnostica els desconnectats i analitza la sensibilitat (K, T i R) |
| [`dades/dispositius.csv`](dades/dispositius.csv) | Els 120 dispositius: tipus, coordenades (m), trànsit (missatges/hora) i importància |
| [`dades/ubicacions.csv`](dades/ubicacions.csv) | Les 8 ubicacions candidates per a passarel·les |
| [`dades/parametres.csv`](dades/parametres.csv) | Abast (800 m), capacitat (300 missatges/hora) i nombre màxim de passarel·les (3) |
| [`dades/genera_dades.py`](dades/genera_dades.py) | Script que genera els tres fitxers anteriors |

## Dades i execució

Les dades són **sintètiques** i reproduïbles (llavor fixa 6). Per regenerar-les i executar la resolució completa i l'anàlisi de sensibilitat cal Python 3 amb `NumPy` i `SciPy`:

```bash
python dades/genera_dades.py
python resoldre_model.py
```

Amb aquestes dades, el trànsit total és de 840 missatges/hora (enfront d'una capacitat de 900 amb 3 passarel·les) i tots els dispositius tenen almenys una ubicació a menys de 800 m.

## Implementació

El model s'ha programat a `resoldre_model.py` mitjançant `NumPy` i `SciPy` (`scipy.optimize.milp` amb el motor **HiGHS**). L'script llegeix els tres CSV de `dades/`, calcula la matriu binària de cobertura física a partir de les distàncies euclidianes (R <= 800 m) i tradueix la formulació a format matricial estàndard: un vector de **968 variables binàries** (960 d'assignació i 8 d'obertura), pesos negats (-w) per maximitzar la funció objectiu i **1.089 desigualtats lineals** (1.088 a la variant de cobertura total). Abans de resoldre la instància real, valida automàticament les matrius amb l'exemple reduït de 6 dispositius (Z = 5) i calcula la cota superior contínua amb `linprog`.

## Resultats principals

- **Model principal (K = 3):** Valor òptim **Z = 129 / 140 punts** (cota superior contínua: 130,11; salt d'integralitat: 0,85 %), amb **110 / 120 dispositius connectats** (91/100 sensors de sòl i 19/20 estacions meteorològiques; 774/900 msg/h).
- **Ubicacions seleccionades:** *Caseta de reg sud* (31 disp., 246/300 msg/h), *Hivernacle est* (38 disp., 264/300 msg/h) i *Caseta de reg nord* (41 disp., 264/300 msg/h). Els 10 dispositius desconnectats queden fora del radi geomètric de 800 m d'aquestes tres ubicacions.
- **Variant cobertura total (100 % connectats):** Calen com a mínim **4 passarel·les** (*Magatzem principal*, *Hivernacle sud-est*, *Caseta de reg nord* i *Entrada nord-est*).
- **Sensibilitat (K, T i R):** Per a K = 1 i K = 2 el límit és la capacitat de trànsit (100 % d'ocupació), mentre que a partir de K = 3 passa a ser geogràfic; ampliar T per sobre de 350 msg/h encalla al sostre geomètric de 112 dispositius (Z = 131), en canvi ampliar el radi a R = 1000 m arriba a 119/120 dispositius (Z = 139).

## Anàlisi teòrica

- **Viabilitat i complexitat:** El model principal sempre és factible (la solució nul·la Z = 0 compleix totes les restriccions <=), mentre que la variant de cobertura total pot ser inviable si algun sensor queda fora d'abast o se supera la capacitat local. Tot i haver-hi només 56 combinacions per triar 3 ubicacions de 8, l'assignació conjunta dels 120 dispositius amb restricció de capacitat genera un espai combinatori massa gran per a la força bruta i requereix *Branch-and-Bound*.
- **Cotes i optimalitat:** La relaxació lineal contínua dona una cota superior de **130,11** (enfront d'un màxim ideal de 140). Com que Z ha de ser entera, cap solució vàlida pot superar els 130 punts, demostrant que l'òptim trobat (**Z = 129**) és pràcticament inmillorable.
- **Limitacions i línies futures:** El model actual assumeix abast binari (tot o res a 800 m sense atenuació per hivernacles), trànsit constant, costos homogenis per ubicació i absència de redundància per a les estacions meteorològiques crítiques.

## Estat

- [x] Model matemàtic
- [x] Dades
- [x] Codi que resol el model (`resoldre_model.py`)
  - [x] Validació de l'exemple reduït (Z = 5)
  - [x] Obtenció de la solució òptima exacta i diagnòstic de cobertura
  - [x] Anàlisi de sensibilitat complet (K, T i R)
- [x] Redacció d'implementació i anàlisi de resultats
- [x] Anàlisi teòrica i revisió de literatura
- [ ] Informe final i presentacions