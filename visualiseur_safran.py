from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dash import Dash, callback_context, dcc, html
from dash.dependencies import Input, Output, State

# ============================================================
# CONFIGURATION
# ============================================================

FICHIER_PAR_DEFAUT = Path(
    r"C:\Users\a1michel\OneDrive - Université du Québec à Chicoutimi\Documents\Scripts Office\trier donnees safran.xlsm"
)
ONGLET = "data (zero)"

if FICHIER_PAR_DEFAUT.is_file():
    FICHIER = str(FICHIER_PAR_DEFAUT)
else:
    fenetre = tk.Tk()
    fenetre.withdraw()

    try:
        FICHIER = filedialog.askopenfilename(
            title="Sélectionner le fichier de données SAFRAN",
            filetypes=[
                ("Fichiers Excel", "*.xlsx *.xlsm")
            ]
        )
    finally:
        fenetre.destroy()

    if not FICHIER:
        raise FileNotFoundError(
            f"Fichier de données introuvable : {FICHIER_PAR_DEFAUT}"
        )

# ============================================================
# CHARGEMENT DES DONNEES
# ============================================================

print("Chargement des données...")

df = pd.read_excel(
    FICHIER,
    sheet_name=ONGLET,
    engine="openpyxl"
)

df.columns = df.columns.astype(str).str.strip()

colonnes_obligatoires = [
    "Test name",
    "Onglet",
    "TIME_REL"
]

for col in colonnes_obligatoires:
    if col not in df.columns:
        raise Exception(f"Colonne manquante : {col}")

df["Test name"] = df["Test name"].astype(str).str.strip()
df["Onglet"] = df["Onglet"].astype(str).str.strip()

df["GROUPE"] = (
    df["Test name"]
    + " | "
    + df["Onglet"]
)

if "Description" not in df.columns:
    df["Description"] = ""

df["Description"] = (
    df["Description"]
    .fillna("")
    .astype(str)
)

temperatures_pale = ["-4°C", "-10°C", "-15°C"]
vitesses_moteur = ["4500", "5000", "5500"]
types_test = ["Baseline", "Test"]

df["PALE"] = df["Description"].str.extract(
    r"(?i)\bBlade\s+([A-Z0-9]+)\b",
    expand=False
).str.upper()
df["TYPE_TEST"] = df["Description"].str.extract(
    r"(?i)\b(Baseline|Test)\b",
    expand=False
).str.title()
df["TEMP_PALE"] = df["Description"].str.extract(
    r"(-?\d+(?:\.\d+)?)\s*°\s*C\b",
    expand=False
).map(
    lambda temperature: (
        f"{temperature}°C"
        if pd.notna(temperature)
        else None
    )
)
df["VITESSES_MOTEUR"] = df["Description"].apply(
    lambda description: tuple(
        re.findall(
            r"(?<!\d)(4500|5000|5500)(?!\d)"
            r"(?=(?:\s*,\s*(?:4500|5000|5500))*\s*RPM\b)",
            description,
            flags=re.IGNORECASE
        )
    )
)

pales = sorted(df["PALE"].dropna().unique())

df["LIBELLE"] = (
    df["Test name"]
    + " | "
    + df["Description"]
)

colonnes_numeriques = [
    "TIME_REL",
    "RPM",
    "PWM",
    "A",
    "V",
    "eP",
    "TH",
    "TO",
    "mP",
    "MTEMP",
    "1/REV"
]

for col in colonnes_numeriques:
    if col in df.columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

# ============================================================
# LISTES
# ============================================================

tests = sorted(
    df["Test name"]
    .dropna()
    .unique()
)

onglets = sorted(
    df["Onglet"]
    .dropna()
    .unique()
)

groupes = sorted(
    df["GROUPE"]
    .dropna()
    .unique()
)

colonnes_exclues = [
    "Test name",
    "Onglet",
    "GROUPE",
    "LIBELLE",
    "Description",
    "PALE",
    "TYPE_TEST",
    "TEMP_PALE",
    "VITESSES_MOTEUR",
    "TIME_REL"
]

variables = [
    c
    for c in df.columns
    if c not in colonnes_exclues
]

def couleur_pour_trace(index):
    teinte = (index * 137.50776405003785) % 360
    return f"hsl({teinte}, 70%, 45%)"


def encadre_statistiques(titre, details):
    return html.Div(
        [
            html.Strong(titre),
            *[html.Div(detail) for detail in details]
        ],
        style={
            "border": "1px solid lightgray",
            "borderRadius": "4px",
            "padding": "8px",
            "marginBottom": "8px",
            "backgroundColor": "rgba(255, 255, 255, 0.9)"
        }
    )


def preparer_serie(donnees, variable, lissage):
    valeurs = pd.to_numeric(donnees[variable], errors="coerce")
    valides = valeurs.notna() & donnees["TIME_REL"].notna()
    donnees_trace = donnees.loc[valides]
    valeurs = valeurs.loc[valides]

    mode_trace = (
        "lines+markers"
        if len(donnees_trace) <= 1 or len(donnees_trace) < len(donnees)
        else "lines"
    )

    if lissage > 1:
        valeurs = valeurs.rolling(
            lissage,
            center=True,
            min_periods=1
        ).mean()

    return donnees_trace, valeurs, mode_trace


# ============================================================
# APP
# ============================================================

app = Dash(__name__)

app.layout = html.Div([

    html.H1("Visualiseur SAFRAN"),

    html.Div(
        f"{len(df):,} lignes chargées",
        style={
            "fontWeight": "bold",
            "marginBottom": "10px"
        }
    ),

    html.Div([

        # ====================================================
        # PANNEAU DE GAUCHE
        # ====================================================

        html.Div([

            html.H3("Recherche"),
            dcc.Input(
                id="recherche",
                type="text",
                placeholder="SAF-043",
                style={"width": "100%"}
            ),

            html.Hr(),

            html.H3("Mode"),

            dcc.RadioItems(
                id="mode",
                options=[
                    {
                        "label": " Split",
                        "value": "separe"
                    },
                    {
                        "label": " Stacked",
                        "value": "superpose"
                    }
                ],
                value="separe"
            ),

            html.H3("Tests"),

            dcc.Dropdown(
                id="tests",
                options=[
                     {
                         "label": f"{row['Test name']} | {row['Description']}",
                         "value": row["Test name"]
                     }
                      for _, row in (
                         df[
                            ["Test name", "Description"]
                         ]
                         .drop_duplicates()
                            .sort_values("Test name")
                         .iterrows()
                     )
                    ],
                multi=True,
                searchable=True,
                value=tests[:1]
            ),
            
            html.H4("Filtres"),

            html.Div([
                html.Div([
                    html.Label(html.B("Type de test")),
                    dcc.Checklist(
                        id="types_test",
                        options=[
                            {"label": type_test, "value": type_test}
                            for type_test in types_test
                        ],
                        value=[]
                    ),
                    html.Label(html.B("Blade type")),
                    dcc.Checklist(
                        id="pales",
                        options=[
                            {"label": pale, "value": pale}
                            for pale in pales
                        ],
                        value=[]
                    )
                ]),
                html.Div([
                    html.Label(html.B("Temp")),
                    dcc.Checklist(
                        id="temperatures_pale",
                        options=[
                            {"label": temperature, "value": temperature}
                            for temperature in temperatures_pale
                        ],
                        value=[]
                    ),
                    html.Label(html.B("Motor speed")),
                    dcc.Checklist(
                        id="vitesses_moteur",
                        options=[
                            {"label": f"{vitesse} RPM", "value": vitesse}
                            for vitesse in vitesses_moteur
                        ],
                        value=[]
                    )
                ])
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "1fr 1fr",
                "columnGap": "12px"
            }),

            html.Hr(),

            html.H3("Variables"),

            html.Div([
                html.Div([
                    html.Label(html.B("Axe gauche")),
                    dcc.Checklist(
                        id="variables_gauche",
                        options=[
                            {"label": v, "value": v}
                            for v in variables
                        ],
                        value=[]
                    )
                ]),
                html.Div([
                    html.Label(html.B("Axe droit")),
                    dcc.Checklist(
                        id="variables_droite",
                        options=[
                            {"label": v, "value": v}
                            for v in variables
                        ],
                        value=[]
                    )
                ])
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "1fr 1fr",
                "columnGap": "12px"
            }),

            html.Hr(),

            html.H3("Fichiers"),

            dcc.Checklist(
                id="onglets",
                options=[
                    {
                        "label": o,
                        "value": o
                    }
                    for o in onglets
                ],
                value=["TEST", "Soufflerie"]
            ),

            html.Hr(),

            html.H3("Lissage"),

            dcc.Dropdown(
                id="lissage",
                options=[
                    {"label": "Aucun", "value": 1},
                    {"label": "5 points", "value": 5},
                    {"label": "20 points", "value": 20},
                    {"label": "50 points", "value": 50},
                    {"label": "100 points", "value": 100}
                ],
                value=1,
                clearable=False
            ),

            html.Hr(),

            html.Div(
                id="resume",
                style={
                    "fontWeight": "bold",
                    "color": "darkblue"
                }
            )

        ],
        style={
            "width": "350px",
            "padding": "10px",
            "overflowY": "auto",
            "borderRight": "1px solid lightgray",
            "height": "95vh",
            "flexShrink": "0"
        }),

        # ====================================================
        # GRAPHIQUES
        # ====================================================

        html.Div([
            html.Div(
                id="zone_graphiques",
                style={
                    "display": "grid",
                    "gridTemplateColumns": "1fr",
                    "gap": "20px",
                    "alignItems": "start"
                }
            )
        ],
        style={
            "height": "92vh",
            "overflowY": "auto",
            "flex": "1",
            "padding": "10px",
            "minWidth": "0"
        })

    ],
    style={
        "display": "flex",
        "flexDirection": "row",
        "height": "95vh"
    })

])

# ============================================================
# CALLBACK
# ============================================================

@app.callback(
    [
        Output("tests", "options"),
        Output("tests", "value")
    ],
    [
        Input("temperatures_pale", "value"),
        Input("vitesses_moteur", "value"),
        Input("types_test", "value"),
        Input("pales", "value")
    ],
    State("tests", "value")
)
def filtrer_tests(
    temperatures_selectionnees,
    vitesses_selectionnees,
    types_selectionnes,
    pales_selectionnees,
    tests_selectionnes
):
    tests_disponibles = df[
        ["Test name", "Description", "TEMP_PALE", "VITESSES_MOTEUR",
         "TYPE_TEST", "PALE"]
    ].drop_duplicates()

    if (
        temperatures_selectionnees
        and set(temperatures_selectionnees) != set(temperatures_pale)
    ):
        tests_disponibles = tests_disponibles[
            tests_disponibles["TEMP_PALE"].isin(temperatures_selectionnees)
        ]

    if (
        vitesses_selectionnees
        and set(vitesses_selectionnees) != set(vitesses_moteur)
    ):
        vitesses_voulues = set(vitesses_selectionnees)
        tests_disponibles = tests_disponibles[
            tests_disponibles["VITESSES_MOTEUR"].apply(
                lambda vitesses: bool(set(vitesses) & vitesses_voulues)
            )
        ]

    if (
        types_selectionnes
        and set(types_selectionnes) != set(types_test)
    ):
        tests_disponibles = tests_disponibles[
            tests_disponibles["TYPE_TEST"].isin(types_selectionnes)
        ]

    if (
        pales_selectionnees
        and set(pales_selectionnees) != set(pales)
    ):
        tests_disponibles = tests_disponibles[
            tests_disponibles["PALE"].isin(pales_selectionnees)
        ]

    options = [
        {
            "label": f"{row['Test name']} | {row['Description']}",
            "value": row["Test name"]
        }
        for _, row in (
            tests_disponibles
            .sort_values("Test name")
            .iterrows()
        )
    ]

    tests_valides = set(tests_disponibles["Test name"])
    valeur_selectionnee = [
        test
        for test in (tests_selectionnes or [])
        if test in tests_valides
    ]

    return options, valeur_selectionnee


@app.callback(
    [
        Output("variables_gauche", "value"),
        Output("variables_droite", "value")
    ],
    [
        Input("variables_gauche", "value"),
        Input("variables_droite", "value")
    ]
)
def garder_un_seul_axe(variables_gauche, variables_droite):
    variables_gauche = variables_gauche or []
    variables_droite = variables_droite or []

    declencheur = (
        callback_context.triggered[0]["prop_id"].split(".")[0]
        if callback_context.triggered
        else None
    )

    if declencheur == "variables_gauche":
        variables_droite = [
            variable
            for variable in variables_droite
            if variable not in variables_gauche
        ]
    elif declencheur == "variables_droite":
        variables_gauche = [
            variable
            for variable in variables_gauche
            if variable not in variables_droite
        ]

    return variables_gauche, variables_droite


@app.callback(
    [
        Output("zone_graphiques", "children"),
        Output("resume", "children")
    ],
    [
        Input("recherche", "value"),
        Input("onglets", "value"),
        Input("tests", "value"),
        Input("variables_gauche", "value"),
        Input("variables_droite", "value"),
        Input("mode", "value"),
        Input("lissage", "value")
    ]
)
def update_graph(
    recherche,
    onglets_selectionnes,
    tests_selectionnes,
    variables_gauche_selectionnees,
    variables_droite_selectionnees,
    mode,
    lissage
):

    variables_gauche_selectionnees = variables_gauche_selectionnees or []
    variables_droite_selectionnees = variables_droite_selectionnees or []
    variables_selectionnees = [
        variable
        for variable in variables
        if (
            variable in variables_gauche_selectionnees
            or variable in variables_droite_selectionnees
        )
    ]
    variables_axe_droit = set(variables_droite_selectionnees)

    if not tests_selectionnes:
        return html.Div(), "Aucun test sélectionné"

    if not variables_selectionnees:
        return html.Div(), "Aucune variable sélectionnée"

    dff = df.copy()

    dff = dff[
        dff["Onglet"].isin(onglets_selectionnes)
    ]

    dff = dff[
        dff["Test name"].isin(tests_selectionnes)
    ]

    if recherche:

        recherche = recherche.upper()

        dff = dff[
            dff["GROUPE"]
            .str.upper()
            .str.contains(recherche, na=False)
        ]

    groupes_visibles = sorted(
        dff["GROUPE"].unique()
    )

    if len(groupes_visibles) == 0:

        fig = go.Figure()

        fig.update_layout(
            title="Aucun résultat"
        )

        return (
            dcc.Graph(figure=fig, style={"height": "450px"}),
            "Aucun groupe trouvé"
        )

    couleurs_traces = {
        paire: couleur_pour_trace(index)
        for index, paire in enumerate(
            [
                (groupe, variable)
                for groupe in groupes_visibles
                for variable in variables_selectionnees
            ]
        )
    }
    couleurs_groupes = {
        groupe: couleur_pour_trace(index)
        for index, groupe in enumerate(groupes_visibles)
    }

    statistiques = {}
    for groupe in groupes_visibles:
        statistiques[groupe] = {}
        donnees_groupe = dff[dff["GROUPE"] == groupe]
        for variable in variables_selectionnees:
            valeurs = pd.to_numeric(
                donnees_groupe[variable],
                errors="coerce"
            )
            valeurs = valeurs[
                valeurs.notna() & donnees_groupe["TIME_REL"].notna()
            ]

            if valeurs.empty:
                moyenne = minimum = maximum = "N/D"
            else:
                moyenne = f"{valeurs.mean():.1f}"
                minimum = f"{valeurs.min():.1f}"
                maximum = f"{valeurs.max():.1f}"

            statistiques[groupe][variable] = (
                moyenne,
                minimum,
                maximum
            )

    if mode == "separe":
        graphiques = []
        hauteur_graphique = 380

        for variable in variables_selectionnees:
            fig = make_subplots(
                specs=[[{"secondary_y": True}]]
            )
            legende = []
            encadres_statistiques = []

            for groupe in groupes_visibles:
                dg = dff[
                    dff["GROUPE"] == groupe
                ].sort_values("TIME_REL")
                donnees_trace, y, mode_trace = preparer_serie(
                    dg,
                    variable,
                    lissage
                )

                couleur = couleurs_groupes[groupe]
                fig.add_trace(
                    go.Scattergl(
                        x=donnees_trace["TIME_REL"],
                        y=y,
                        mode=mode_trace,
                        marker={"size": 3},
                        name=dg["LIBELLE"].iloc[0],
                        line=dict(color=couleur),
                        customdata=donnees_trace[["Description"]],
                        hovertemplate=
                            "<b>%{customdata[0]}</b><br>"
                            + "Temps : %{x}<br>"
                            + "Valeur : %{y}<extra></extra>"
                    ),
                    secondary_y=variable in variables_axe_droit
                )
                legende.append(
                    html.Div([
                        html.Span(
                            style={
                                "display": "inline-block",
                                "width": "20px",
                                "height": "3px",
                                "backgroundColor": couleur,
                                "flexShrink": "0"
                            }
                        ),
                        html.Span(
                            dg["LIBELLE"].iloc[0],
                            style={"overflowWrap": "anywhere"}
                        )
                    ],
                    style={
                        "display": "flex",
                        "alignItems": "center",
                        "gap": "8px",
                        "marginBottom": "4px"
                    })
                )
                moyenne, minimum, maximum = statistiques[groupe][variable]
                encadres_statistiques.append(
                    encadre_statistiques(
                        dg["Test name"].iloc[0],
                        [
                            f"Moyenne : {moyenne}",
                            f"Min : {minimum}",
                            f"Max : {maximum}"
                        ]
                    )
                )

            fig.update_yaxes(
                title_text=variable,
                secondary_y=variable in variables_axe_droit
            )
            fig.update_layout(
                height=hauteur_graphique,
                template="plotly_white",
                hovermode="x unified",
                title={"text": variable, "x": 0.5},
                showlegend=False,
                margin={
                    "t": 55,
                    "b": 45,
                    "l": 60,
                    "r": 60
                }
            )
            graphiques.append(
                html.Div([
                    html.Div([
                        dcc.Graph(
                            figure=fig,
                            style={
                                "height": f"{hauteur_graphique}px",
                                "width": "100%"
                            }
                        ),
                        html.Div(
                            legende,
                            style={"padding": "4px 12px 8px"}
                        )
                    ],
                    style={
                        "flex": "1",
                        "minWidth": "0"
                    }),
                    html.Div(
                        encadres_statistiques,
                        style={
                            "width": "210px",
                            "maxHeight": f"{hauteur_graphique}px",
                            "overflowY": "auto",
                            "flexShrink": "0",
                            "padding": "8px 0"
                        }
                    ),
                ],
                    style={
                        "display": "flex",
                        "gap": "12px",
                        "alignItems": "flex-start",
                        "minWidth": "0",
                        "border": "1px solid lightgray",
                        "borderRadius": "4px",
                        "padding": "8px"
                    }
                )
            )

        colonnes = "1fr" if len(variables_selectionnees) <= 2 else "1fr 1fr"
        contenu_graphique = html.Div(
            graphiques,
            style={
                "display": "grid",
                "gridTemplateColumns": colonnes,
                "gap": "20px",
                "alignItems": "start"
            }
        )

    else:
        fig = make_subplots(
            specs=[[{"secondary_y": True}]]
        )
        encadres_statistiques = []

        for groupe in groupes_visibles:
            dg = dff[
                dff["GROUPE"] == groupe
            ].sort_values("TIME_REL")
            details_statistiques = []

            for variable in variables_selectionnees:
                donnees_trace, y, mode_trace = preparer_serie(
                    dg,
                    variable,
                    lissage
                )

                nom_legende = dg["LIBELLE"].iloc[0]
                fig.add_trace(
                    go.Scattergl(
                        x=donnees_trace["TIME_REL"],
                        y=y,
                        mode=mode_trace,
                        marker={"size": 3},
                        name=f"{nom_legende} | {variable}",
                        line=dict(color=couleurs_traces[(groupe, variable)]),
                        customdata=donnees_trace[["Description"]],
                        hovertemplate=
                            "<b>%{customdata[0]}</b><br>"
                            + f"{variable} : "
                            + "%{y}<br>"
                            + "Temps : %{x}<extra></extra>",
                    ),
                    secondary_y=variable in variables_axe_droit
                )
                moyenne, minimum, maximum = statistiques[groupe][variable]
                details_statistiques.append(
                    f"{variable} — Moyenne : {moyenne}, "
                    f"Min : {minimum}, Max : {maximum}"
                )

            encadres_statistiques.append(
                encadre_statistiques(
                    dg["Test name"].iloc[0],
                    details_statistiques
                )
            )

        fig.update_yaxes(
            title_text=", ".join(variables_gauche_selectionnees),
            secondary_y=False
        )
        if variables_droite_selectionnees:
            fig.update_yaxes(
                title_text=", ".join(variables_droite_selectionnees),
                secondary_y=True
            )
        fig.update_layout(
            height=900,
            template="plotly_white",
            hovermode="x unified",
            title=f"{len(groupes_visibles)} groupes",
            legend={"orientation": "h"}
        )
        contenu_graphique = html.Div([
            dcc.Graph(
                figure=fig,
                style={
                    "height": "900px",
                    "flex": "1",
                    "minWidth": "0"
                }
            ),
            html.Div(
                encadres_statistiques,
                style={
                    "width": "210px",
                    "maxHeight": "900px",
                    "overflowY": "auto",
                    "flexShrink": "0",
                    "padding": "8px 0"
                }
            )
        ],
        style={
            "display": "flex",
            "gap": "12px",
            "alignItems": "flex-start"
        })

    resume = (
        f"{len(groupes_visibles)} groupes | "
        f"{len(variables_selectionnees)} variables | "
        f"{len(dff):,} lignes"
    )

    return contenu_graphique, resume

# ============================================================
# DEMARRAGE
# ============================================================

if __name__ == "__main__":

    print("")
    print("Visualiseur SAFRAN")
    print("http://127.0.0.1:8050")
    print("")

    app.run(
        debug=False,
        host="127.0.0.1",
        port=8050
    )
