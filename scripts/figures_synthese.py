"""Génère les figures de la synthèse des résultats (docs/figures) à partir de l'export CSV (powerbi/data).

Une figure par page du tableau de bord, plus un fichier chiffres_cles.json repris dans docs/synthese_resultats.md.

Usage : python scripts/figures_synthese.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "powerbi" / "data"
OUT = ROOT / "docs" / "figures"

# Palette catégorielle validée (contrôle daltonisme) et couleurs de statut réservées
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
GRIS, GRIS_CLAIR = "#8c8c8c", "#d9d9d9"
TXT, TXT2 = "#191919", "#666666"
CRITIQUE, SERIEUX, VIGILANCE = "#dc3c3d", "#f18a59", "#fbb315"
OBJECTIF, SEUIL_AGENCE = 0.985, 0.97

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 9, "text.color": TXT, "axes.labelcolor": TXT2,
    "xtick.color": TXT2, "ytick.color": TXT2, "axes.edgecolor": GRIS_CLAIR, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "axes.titlesize": 11, "axes.titleweight": "semibold", "axes.titlelocation": "left",
    "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False,
})
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def load():
    rd = lambda f, **k: pd.read_csv(DATA / f"{f}.csv", encoding="utf-8-sig", **k)  # noqa: E731
    t = dict(
        rule=rd("DQ_RULE"), agence=rd("REF_AGENCE"), seg=rd("DIM_SEGMENT"),
        snap=rd("DQ_SNAPSHOT", parse_dates=["snapshot_date"]),
        client=rd("DQ_SNAPSHOT_CLIENT", parse_dates=["snapshot_date"]),
        alert=rd("DQ_ALERT", parse_dates=["snapshot_date"]),
        anom=rd("DQ_ANOMALY", parse_dates=["date_premiere_detection", "date_correction"]),
        corr=rd("DQ_CORRECTION"),
    )
    t["snap"] = t["snap"].merge(t["rule"][["rule_id", "nom", "dimension", "domaine", "gravite", "poids", "seuil"]],
                                on="rule_id").merge(t["agence"][["agence_code", "agence_nom"]], on="agence_code")
    return t


def score(df: pd.DataFrame) -> float:
    """Score DQ pondéré : Σ poids × conformes / Σ poids × contrôles."""
    return (df.poids * (df.nb_controles - df.nb_anomalies)).sum() / (df.poids * df.nb_controles).sum()


def scores_by(df, keys):
    return df.groupby(keys).apply(score, include_groups=False).rename("score").reset_index()


def libelle(d):
    """Mois pour un snapshot de fin de mois, jour + mois pour un snapshot intermédiaire (snapshot du jour)."""
    jour = "" if d.is_month_end else f"{d.day} "
    return f"{jour}{MOIS[d.month - 1]}\n{d:%y}"


def positions(dates):
    """Axe temporel à pas régulier : un emplacement par snapshot, quel que soit l'écart entre deux dates."""
    return {d: i for i, d in enumerate(dates)}


def pct_axis(ax, axis="y", dec=1):
    fmt = matplotlib.ticker.PercentFormatter(1, decimals=dec)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def cap_100(ax):
    """Graduations de l'axe des x limitées à 100 % (la marge à droite sert aux étiquettes)."""
    lo, hi = ax.get_xlim()
    ax.set_xticks([t for t in ax.get_xticks() if lo <= t <= 1 + 1e-9])
    ax.set_xlim(lo, hi)


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", facecolor="white")
    plt.close(fig)


def fig_score_global(snap, dates, k):
    s = scores_by(snap, "snapshot_date")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.axhline(OBJECTIF, color=GRIS, lw=1.2, ls=(0, (4, 3)))
    ax.text(0, OBJECTIF + 0.0003, "objectif 98,5 %", color=TXT2, fontsize=8, va="bottom")
    x = list(range(len(s)))
    ax.plot(x, s.score, color=S1, lw=2, marker="o", ms=5, mec="white", mew=1.5)
    for i in (0, len(s) - 1):
        ax.annotate(f"{s.score.iloc[i]:.2%}", (x[i], s.score.iloc[i]), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=9, fontweight="semibold")
    ax.set_xticks(x, [libelle(d) for d in dates])
    ax.set_ylim(s.score.min() - 0.001, s.score.max() + 0.001)
    pct_axis(ax)
    ax.set_title("Score DQ pondéré du référentiel, par snapshot")
    save(fig, "01_executive_score")
    k["score_initial"], k["score_final"] = s.score.iloc[0], s.score.iloc[-1]
    k["date_objectif_atteint"] = str(s.loc[s.score >= OBJECTIF, "snapshot_date"].min().date()) \
        if (s.score >= OBJECTIF).any() else None


def fig_dimensions(last, k):
    s = scores_by(last, "dimension").sort_values("score")
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ax.barh(s.dimension, s.score - 0.9, left=0.9, color=S1, height=0.55)
    ax.axvline(OBJECTIF, color=GRIS, lw=1.2, ls=(0, (4, 3)))
    for y, v in enumerate(s.score):
        ax.text(v + 0.0008, y, f"{v:.2%}", va="center", fontsize=8.5)
    ax.set_xlim(0.9, 1.005)
    pct_axis(ax, "x", 0)
    ax.grid(axis="y", visible=False)
    ax.set_title("Score DQ par dimension qualité (dernier snapshot) — pointillé : objectif 98,5 %")
    save(fig, "02_executive_dimensions")
    k["dimensions"] = dict(zip(s.dimension, s.score.round(4)))


def fig_regles(last, domaine, name, k):
    g = last[last.domaine == domaine].groupby(["rule_id", "nom", "seuil"], as_index=False)[
        ["nb_controles", "nb_anomalies"]].sum()
    g["taux"] = 1 - g.nb_anomalies / g.nb_controles
    g = g.sort_values("taux", ascending=False)
    sous = g.taux < g.seuil
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(g) + 1.1))
    y = range(len(g))
    lo = min(0.8, g.taux.min() - 0.02)
    ax.barh(list(y), g.taux - lo, left=lo, color=[CRITIQUE if s else S1 for s in sous], height=0.6)
    ax.scatter(g.seuil, list(y), marker="|", s=140, color=TXT, lw=1.6, zorder=3)
    for yi, (t, n, s) in enumerate(zip(g.taux, g.nb_anomalies, sous)):
        ax.text(max(t, g.seuil.iloc[yi]) + 0.003, yi, f"{t:.1%}  ({n:,} anomalies){'  × sous seuil' if s else ''}"
                .replace(",", " "), va="center", fontsize=7.5, color=CRITIQUE if s else TXT)
    ax.set_yticks(list(y), g.nom, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(lo, 1.09)
    pct_axis(ax, "x", 0)
    cap_100(ax)
    ax.grid(axis="y", visible=False)
    ax.set_title(f"{domaine} — taux de conformité par règle (dernier snapshot) — trait : seuil de la règle")
    save(fig, name)
    k[f"regles_{domaine}"] = {
        "nb": len(g), "sous_seuil": g.loc[sous, "rule_id"].tolist(),
        "top_anomalies": g.nlargest(3, "nb_anomalies")[["rule_id", "nb_anomalies", "taux"]]
        .round(4).to_dict("records"),
    }


def fig_contacts_corrections(corr, k):
    c = corr.groupby(["type_correction", "auto_applicable"]).size().rename("n").reset_index().sort_values("n")
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ax.barh(c.type_correction, c.n, color=[S1 if a else S2 for a in c.auto_applicable], height=0.6)
    for y, (n, a) in enumerate(zip(c.n, c.auto_applicable)):
        ax.text(n + 80, y, f"{n:,}".replace(",", " ") + ("  automatisable" if a else "  à valider"),
                va="center", fontsize=8)
    ax.set_xlim(0, c.n.max() * 1.3)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", " ")))
    ax.grid(axis="y", visible=False)
    ax.set_title("Propositions de nettoyage par type (dernier run)")
    save(fig, "05_contacts_corrections")
    k["corrections"] = {"total": int(c.n.sum()), "automatisables": int(c.loc[c.auto_applicable, "n"].sum()),
                        "par_type": dict(zip(c.type_correction, c.n.astype(int)))}


def fig_segments(last, client_last, seg, k):
    s = scores_by(last, "segment").merge(seg, on="segment")
    c = client_last.groupby("segment", as_index=False)[["nb_clients", "nb_clients_ko"]].sum()
    s = s.merge(c, on="segment").sort_values("ordre")
    s["pct_conformes"] = 1 - s.nb_clients_ko / s.nb_clients
    fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
    for ax, col, titre, lo in ((axes[0], "score", "Score DQ pondéré", 0.97),
                               (axes[1], "pct_conformes", "% de clients sans anomalie", 0.5)):
        ax.barh(s.segment, s[col] - lo, left=lo, color=S1, height=0.55)
        for y, v in enumerate(s[col]):
            ax.text(v + (1 - lo) * 0.01, y, f"{v:.1%}", va="center", fontsize=8)
        ax.set_xlim(lo, 1 + (1 - lo) * 0.12)
        pct_axis(ax, "x", 1 if lo > 0.9 else 0)
        cap_100(ax)
        ax.grid(axis="y", visible=False)
        ax.set_title(titre, fontsize=9.5)
    axes[0].invert_yaxis()
    fig.suptitle("Qualité par segment client (dernier snapshot)", x=0.01, ha="left", fontweight="semibold")
    fig.tight_layout()
    save(fig, "06_segmentation")
    k["segments"] = s.set_index("segment")[["libelle_type", "score", "pct_conformes", "nb_clients"]] \
        .round(4).to_dict("index")


def fig_evolution(anom, dates, k):
    rows = []
    for p, d in zip(dates[:-1], dates[1:]):
        rows.append(dict(
            date=d,
            nouvelles=((anom.date_premiere_detection > p) & (anom.date_premiere_detection <= d)).sum(),
            corrigees=((anom.date_correction > p) & (anom.date_correction <= d)).sum(),
            ouvertes=((anom.date_premiere_detection <= d)
                      & (anom.date_correction.isna() | (anom.date_correction > d))).sum()))
    e = pd.DataFrame(rows)
    stock0 = int((anom.date_premiere_detection <= dates[0]).sum())
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 5), sharex=True, height_ratios=[3, 2])
    x = range(len(e))
    a1.bar([i - 0.2 for i in x], e.nouvelles, width=0.38, color=S2, label="nouvelles anomalies")
    a1.bar([i + 0.2 for i in x], e.corrigees, width=0.38, color=S1, label="anomalies corrigées")
    a1.legend(loc="upper right", ncols=2)
    a1.set_title("Flux d'anomalies entre deux snapshots")
    a2.plot(list(x), e.ouvertes, color=S1, lw=2, marker="o", ms=4, mec="white")
    a2.set_ylim(0, e.ouvertes.max() * 1.15)
    a2.set_title("Stock d'anomalies ouvertes", fontsize=9.5)
    a2.set_xticks(list(x), [libelle(d) for d in e.date])
    for ax in (a1, a2):
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", " ")))
    fig.tight_layout()
    save(fig, "07_evolution_flux")
    clos = anom.dropna(subset=["date_correction"])
    k["evolution"] = {
        "stock_initial": stock0, "stock_final": int(e.ouvertes.iloc[-1]),
        "nouvelles_total": int(e.nouvelles.sum()), "corrigees_total": int(e.corrigees.sum()),
        "delai_moyen_correction_j": round(float((clos.date_correction - clos.date_premiere_detection)
                                                .dt.days.mean()), 1),
        "taux_correction": round(len(clos) / len(anom), 4),
    }


def fig_agences(snap, last, dates, k):
    s = scores_by(snap, ["snapshot_date", "agence_nom"])
    reseau = scores_by(snap, "snapshot_date")
    pos = positions(dates)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    # la campagne (avril–juin) couvre l'intervalle entre les snapshots de fin mars et de fin juin
    debut, fin = pos[pd.Timestamp("2026-03-31")], pos[pd.Timestamp("2026-06-30")]
    ax.axvspan(debut, fin, color="#f2f2f2", lw=0)
    ax.text((debut + fin) / 2, 0.9665, "campagne de remédiation\nKairouan (avr.–juin 2026)", ha="center",
            va="center", fontsize=7.5, color=TXT2)
    ax.axhline(SEUIL_AGENCE, color=GRIS, lw=1, ls=(0, (4, 3)))
    ax.plot(reseau.snapshot_date.map(pos), reseau.score, color=GRIS, lw=2)
    series = {"Kairouan": S1, "Gafsa": S2}
    for nom, col in series.items():
        a = s[s.agence_nom == nom]
        ax.plot(a.snapshot_date.map(pos), a.score, color=col, lw=2, marker="o", ms=4, mec="white")
    for nom, col in (("Réseau", GRIS), *series.items()):
        v = (reseau if nom == "Réseau" else s[s.agence_nom == nom]).score.iloc[-1]
        ax.annotate(f"{nom} {v:.2%}", (len(dates) - 1, v), xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=8, fontweight="semibold", color=TXT)
    ax.text(0, SEUIL_AGENCE, "seuil agence 97 %", fontsize=7.5, color=TXT2, va="bottom")
    ax.set_xticks(range(len(dates)), [libelle(d) for d in dates])
    ax.set_xlim(-0.4, len(dates) + 1.2)
    pct_axis(ax)
    ax.set_title("Score DQ des agences de Kairouan et de Gafsa, comparé au réseau")
    save(fig, "08_agences_kairouan_gafsa")

    r = scores_by(last, "agence_nom").sort_values("score", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    cols = [CRITIQUE if v < SEUIL_AGENCE else (S2 if n == "Gafsa" else S1 if n == "Kairouan" else GRIS)
            for n, v in zip(r.agence_nom, r.score)]
    lo = min(0.95, r.score.min() - 0.005)
    ax.barh(r.agence_nom, r.score - lo, left=lo, color=cols, height=0.62)
    ax.axvline(SEUIL_AGENCE, color=TXT2, lw=1, ls=(0, (4, 3)))
    for y, v in enumerate(r.score):
        ax.text((max(v, SEUIL_AGENCE) if v < SEUIL_AGENCE else v) + 0.0005, y, f"{v:.2%}" + ("  × sous le seuil" if v < SEUIL_AGENCE else ""), va="center",
                fontsize=7.5, color=CRITIQUE if v < SEUIL_AGENCE else TXT)
    ax.invert_yaxis()
    ax.set_xlim(lo, 1.008)
    pct_axis(ax, "x", 1)
    cap_100(ax)
    ax.grid(axis="y", visible=False)
    ax.set_title("Classement des agences par score DQ (dernier snapshot) — pointillé : seuil 97 %")
    save(fig, "09_agences_classement")

    def at(nom, d):
        return float(s[(s.agence_nom == nom) & (s.snapshot_date == d)].score.iloc[0])
    mars, juin = pd.Timestamp("2026-03-31"), pd.Timestamp("2026-06-30")
    k["agences"] = {
        "kairouan": {"initial": at("Kairouan", dates[0]), "mars_2026": at("Kairouan", mars),
                     "juin_2026": at("Kairouan", juin), "final": at("Kairouan", dates[-1])},
        "gafsa": {"initial": at("Gafsa", dates[0]), "final": at("Gafsa", dates[-1]),
                  "min": float(s[s.agence_nom == "Gafsa"].score.min())},
        "reseau_final": float(reseau.score.iloc[-1]),
        "classement": r.round(4).to_dict("records"),
    }


def fig_alertes(alert, dates, k):
    a = alert.groupby(["snapshot_date", "niveau"]).size().unstack(fill_value=0).reindex(dates, fill_value=0)
    niveaux = [(n, c) for n, c in (("CRITIQUE", CRITIQUE), ("MAJEURE", SERIEUX), ("MINEURE", VIGILANCE))
               if n in a.columns]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    bas = pd.Series(0, index=a.index)
    x = range(len(a))
    for n, c in niveaux:
        ax.bar(list(x), a[n], bottom=bas, color=c, width=0.6, label=n.capitalize(), edgecolor="white", lw=1)
        bas += a[n]
    for i, v in enumerate(bas):
        ax.text(i, v + 0.3, str(v), ha="center", fontsize=8)
    ax.set_xticks(list(x), [libelle(d) for d in a.index])
    ax.legend(loc="upper right", ncols=3)
    ax.set_ylim(0, bas.max() * 1.25)
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    ax.set_title("Alertes générées par snapshot, par niveau")
    save(fig, "10_alertes")
    last = alert[alert.snapshot_date == dates[-1]]
    k["alertes"] = {"dernier": last.niveau.value_counts().to_dict(),
                    "par_type_dernier": last.type_alerte.value_counts().to_dict(),
                    "messages_dernier": last.sort_values("niveau").message.tolist(),
                    "par_snapshot": bas.astype(int).tolist()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t = load()
    snap = t["snap"]
    dates = sorted(snap.snapshot_date.unique())
    last = snap[snap.snapshot_date == dates[-1]]
    client_last = t["client"][t["client"].snapshot_date == dates[-1]]
    k = {"premier_snapshot": str(dates[0].date()), "dernier_snapshot": str(dates[-1].date()),
         "nb_snapshots": len(dates), "nb_clients": int(client_last.nb_clients.sum()),
         "nb_clients_ko": int(client_last.nb_clients_ko.sum()),
         "nb_clients_ko_critique": int(client_last.nb_clients_ko_critique.sum()),
         "nb_anomalies": int(last.nb_anomalies.sum()),
         "nb_anomalies_initial": int(snap[snap.snapshot_date == dates[0]].nb_anomalies.sum())}
    fig_score_global(snap, dates, k)
    fig_dimensions(last, k)
    fig_regles(last, "Identité", "03_identite_regles", k)
    fig_regles(last, "Réglementaire", "04_reglementaire_regles", k)
    fig_regles(last, "Contacts", "05_contacts_regles", k)
    fig_contacts_corrections(t["corr"], k)
    fig_segments(last, client_last, t["seg"], k)
    fig_evolution(t["anom"], dates, k)
    fig_agences(snap, last, dates, k)
    fig_alertes(t["alert"], dates, k)
    (OUT / "chiffres_cles.json").write_text(json.dumps(k, ensure_ascii=False, indent=2, default=float),
                                            encoding="utf-8")
    print(f"{len(list(OUT.glob('*.png')))} figures dans {OUT}")


if __name__ == "__main__":
    main()
