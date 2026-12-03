# Visualiseur SAFRAN

`visualiseur_safran.py` est une application Web locale qui permet de comparer des mesures SAFRAN sous forme de graphiques interactifs. Elle charge les données d'un classeur Excel, puis offre des filtres pour les essais, les types de pale, les températures et les vitesses moteur.

## Prérequis

- Windows
- Python 3
- Un classeur de données Excel au format `.xlsx` ou `.xlsm`

Le lanceur installe automatiquement les bibliothèques Python nécessaires au premier démarrage. Il utilise aussi `tkinter` pour la boîte de sélection de fichier; cette bibliothèque est incluse avec la plupart des installations Windows de Python.

## Lancement pour Windows

Après avoir téléchargé ou cloné le projet depuis GitHub :

1. Vérifier que Python 3 est installé.
2. Double-cliquer sur `Lancer_Visualiseur_SAFRAN.bat`.
3. Si demandé, sélectionner le classeur de données Excel.
4. Ouvrir `http://127.0.0.1:8050` dans un navigateur.

Au premier lancement, le fichier batch crée un environnement virtuel `.venv` et installe les dépendances listées dans `requirements.txt`. Une connexion Internet est alors nécessaire. Les dépendances déjà installées ne sont pas retéléchargées à chaque lancement.

Pour arrêter le visualiseur, revenir à la fenêtre du fichier batch et appuyer sur `Ctrl+C`.

### Lancement manuel

Il est aussi possible de lancer le script depuis PowerShell :

```powershell
py visualiseur_safran.py
```

Cette méthode nécessite d'avoir déjà installé `dash`, `pandas`, `plotly` et `openpyxl`.

## Sélection du classeur

Au démarrage, le script cherche d'abord le classeur configuré dans `FICHIER_PAR_DEFAUT`, dans le haut du fichier `visualiseur_safran.py`.

Si ce chemin n'existe pas sur l'ordinateur, une boîte de dialogue permet de choisir un fichier `.xlsx` ou `.xlsm`. Si la boîte de dialogue est annulée, le programme s'arrête avec une erreur de fichier introuvable.

Le classeur doit contenir une feuille nommée exactement :

```text
data (zero)
```

## Format des données

La feuille `data (zero)` doit contenir au minimum les colonnes suivantes :

| Colonne | Utilisation |
|---|---|
| `Test name` | Identifiant du test |
| `Onglet` | Catégorie ou source de données du test |
| `TIME_REL` | Temps relatif, utilisé comme axe horizontal |

Une colonne `Description` est facultative. Si elle est absente, le visualiseur la crée vide. Le contenu de cette colonne sert à déduire plusieurs filtres; respecter les formats ci-dessous permet de les utiliser :

| Information | Texte attendu dans `Description` | Exemple |
|---|---|---|
| Type de pale | `Blade` suivi d'un identifiant alphanumérique | `Blade A` |
| Type de test | `Baseline` ou `Test` | `Baseline` |
| Température | Température suivie de `°C` | `-10°C` |
| Vitesse moteur | `4500`, `5000` ou `5500` suivi de `RPM` | `4500 RPM` |

Exemple de données :

| Test name | Onglet | TIME_REL | RPM | A | Description |
|---|---|---:|---:|---:|---|
| SAF-043 | TEST | 0 | 4500 | 1.2 | Blade A Baseline -10°C 4500 RPM |
| SAF-043 | TEST | 1 | 4500 | 1.4 | Blade A Baseline -10°C 4500 RPM |

Les espaces autour des noms de colonnes et des valeurs de `Test name` et `Onglet` sont supprimés au chargement.

Les colonnes de mesures reconnues et converties en nombres sont `TIME_REL`, `RPM`, `PWM`, `A`, `V`, `eP`, `TH`, `TO`, `mP`, `MTEMP` et `1/REV`. Les valeurs non numériques de ces colonnes sont traitées comme manquantes.

## Utilisation

Le panneau de gauche permet de :

- rechercher un identifiant ou une partie du nom d'un groupe (par exemple `SAF-043`) ;
- choisir un ou plusieurs tests ;
- filtrer par type de test, type de pale, température et vitesse moteur ;
- choisir les feuilles/catégories à inclure (par défaut `TEST` et `Soufflerie`) ;
- sélectionner les variables à afficher sur l'axe gauche ou droit ;
- choisir le mode **Split** (un graphique par variable) ou **Stacked** (variables superposées) ;
- appliquer un lissage : aucun, 5, 20, 50 ou 100 points.

Les statistiques moyenne, minimum et maximum sont affichées avec les graphiques. Les valeurs sont calculées sur les lignes conservées par les filtres et ayant un temps et une valeur numérique valides.

## Dépannage

- **Colonne manquante** : vérifier l'orthographe exacte des colonnes `Test name`, `Onglet` et `TIME_REL`.
- **Feuille introuvable** : vérifier que le classeur contient l'onglet `data (zero)`.
- **Aucun résultat** : vérifier les choix de filtres et la correspondance des valeurs `Onglet`.
- **Port déjà utilisé** : fermer l'autre application qui utilise le port `8050`, puis relancer le visualiseur.
