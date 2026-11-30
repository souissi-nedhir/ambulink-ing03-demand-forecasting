"""Standalone PDF report generator using ReportLab."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.config import (
    CANDIDATES_LABEL,
    END_DATE,
    FIG_BACKTEST,
    FIG_EDA_WEEKDAY,
    FIG_FORECAST_W14,
    FORECAST_END_DATE,
    FORECAST_START_DATE,
    PDF_REPORT_PATH,
    PROJECT_CODE,
    PROJECT_TITLE,
    START_DATE,
)


NAVY = colors.HexColor("#1b4f72")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#f1f5f9")
BORDER_GRAY = colors.HexColor("#cbd5e1")
HIGHLIGHT_ROW = colors.HexColor("#e0f2fe")


def _scaled_image(img_path: Path, max_width_cm: float, max_height_cm: float) -> Image:
    reader = ImageReader(str(img_path))
    iw, ih = reader.getSize()
    max_w = max_width_cm * cm
    max_h = max_height_cm * cm
    scale = min(max_w / float(iw), max_h / float(ih))
    return Image(str(img_path), width=iw * scale, height=ih * scale)


def _styled_table(
    data: list[list[str]],
    col_widths: list[float] | None = None,
    highlight_row_idx: int | None = None,
) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.6),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8.4),
        ("TEXTCOLOR", (0, 1), (-1, -1), SLATE),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
    ]
    for r in range(1, len(data)):
        if r % 2 == 0:
            cmds.append(("BACKGROUND", (0, r), (-1, r), LIGHT_BG))
    if highlight_row_idx is not None and 1 <= highlight_row_idx < len(data):
        cmds.append(
            ("BACKGROUND", (0, highlight_row_idx), (-1, highlight_row_idx), HIGHLIGHT_ROW)
        )
        cmds.append(
            ("FONTNAME", (0, highlight_row_idx), (-1, highlight_row_idx), "Helvetica-Bold")
        )
    tbl.setStyle(TableStyle(cmds))
    return tbl


def _draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(
        1.7 * cm,
        1.0 * cm,
        f"Test Pratique PFE AmbuLink ({PROJECT_CODE}) — {CANDIDATES_LABEL} (Données 100 % fictives)",
    )
    canvas.drawRightString(A4[0] - 1.7 * cm, 1.0 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(
    eda_summary_df: pd.DataFrame,
    backtest_summary_df: pd.DataFrame,
    backtest_by_zone_df: pd.DataFrame,
    forecast_w14_df: pd.DataFrame,
    total_raw_missions: int,
    output_path: Path = PDF_REPORT_PATH,
) -> Path:
    """Build standalone PDF report summarizing methodology, backtest, and W14 forecast."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=15.5,
        leading=19,
        textColor=NAVY,
        alignment=0,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=SLATE,
        spaceAfter=8,
    )
    h1_style = ParagraphStyle(
        "SectionH1",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11.8,
        leading=15,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.3,
        leading=13.2,
        textColor=SLATE,
        spaceAfter=5,
    )
    note_style = ParagraphStyle(
        "NoteBox",
        parent=body_style,
        backColor=LIGHT_BG,
        borderColor=BORDER_GRAY,
        borderWidth=0.6,
        borderPadding=6,
        fontSize=8.8,
        leading=12.2,
        spaceAfter=7,
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.6 * cm,
        title=f"Test PFE {PROJECT_CODE} - {CANDIDATES_LABEL}",
        author=CANDIDATES_LABEL,
    )

    story: list[object] = []

    # Header
    story.append(
        Paragraph(
            f"Test Pratique PFE — {PROJECT_CODE} : {PROJECT_TITLE}",
            title_style,
        )
    )
    story.append(
        Paragraph(
            f"<b>Candidature commune (binôme) :</b> {CANDIDATES_LABEL}<br/>"
            f"<b>Entreprise :</b> AmbuLink &nbsp;|&nbsp; "
            f"<b>Période simulée :</b> {START_DATE} au {END_DATE} (91 jours / 13 semaines complètes) &nbsp;|&nbsp; "
            f"<b>Horizon prévu :</b> Semaine W14 ({FORECAST_START_DATE} au {FORECAST_END_DATE})",
            sub_style,
        )
    )
    story.append(
        Paragraph(
            "<b>Note sur les données :</b> Conformément aux consignes, l'intégralité des données utilisées "
            "est <b>100 % fictive et synthétique</b> (graine aléatoire fixée à 42). Les zones sont nommées de "
            "manière générique (<i>Zone_A</i> à <i>Zone_E</i>) et ne représentent aucune donnée réelle d'AmbuLink.",
            note_style,
        )
    )

    # 1. Synthèse des résultats W14
    story.append(Paragraph("1. Synthèse des prévisions pour la semaine suivante (W14)", h1_style))
    total_exact = float(forecast_w14_df["predicted_missions_exact"].sum())
    total_round = int(forecast_w14_df["predicted_missions_rounded"].sum())
    best_row = backtest_summary_df.sort_values("rank").iloc[0]

    story.append(
        Paragraph(
            f"À l'issue d'un backtesting temporel glissant sans fuite d'information sur 9 semaines "
            f"(<b>W05 à W13</b>, soit 45 prévisions zone-semaine), la <b>Moyenne mobile sur 4 semaines "
            f"(MM-4S)</b> obtient la meilleure précision hors-échantillon "
            f"(<b>MAE = {best_row['weekly_mae']:.2f} missions/semaine</b>, "
            f"<b>WAPE = {best_row['weekly_wape_pct']:.2f} %</b>). "
            f"Pour la semaine suivante <b>W14 ({FORECAST_START_DATE} – {FORECAST_END_DATE})</b>, le volume "
            f"total attendu est de <b>{total_round} missions</b> ({total_exact:.2f} en valeur exacte), "
            f"réparties par zone comme suit :",
            body_style,
        )
    )

    f_table_data = [
        [
            "Zone fictive",
            "Moyenne hist.\n(W01–W13)",
            "Observé récent\n(W13)",
            "Prévision W14\n(exacte)",
            "Prévision W14\n(arrondie)",
            "Part de la demande\nprév. W14 (%)",
        ]
    ]
    for _, r in forecast_w14_df.iterrows():
        f_table_data.append(
            [
                str(r["zone"]),
                f"{r['hist_weekly_mean']:.2f}",
                f"{int(r['w13_actual_missions'])}",
                f"{r['predicted_missions_exact']:.2f}",
                f"{int(r['predicted_missions_rounded'])}",
                f"{r['demand_share_pct']:.2f} %",
            ]
        )
    f_table_data.append(
        [
            "Total (5 zones)",
            f"{eda_summary_df['weekly_mean'].sum():.2f}",
            f"{int(forecast_w14_df['w13_actual_missions'].sum())}",
            f"{total_exact:.2f}",
            f"{total_round}",
            "100.00 %",
        ]
    )
    story.append(
        _styled_table(
            f_table_data,
            col_widths=[3.1 * cm, 2.7 * cm, 2.7 * cm, 2.9 * cm, 2.9 * cm, 3.3 * cm],
            highlight_row_idx=len(f_table_data) - 1,
        )
    )
    story.append(Spacer(1, 0.25 * cm))
    story.append(_scaled_image(FIG_FORECAST_W14, max_width_cm=17.5, max_height_cm=7.5))

    story.append(PageBreak())

    # 2. Génération des données et analyse exploratoire
    story.append(Paragraph("2. Construction du jeu de données fictif et analyse exploratoire", h1_style))
    zero_days_total = int(eda_summary_df["zero_mission_days"].sum())
    total_missions_str = f"{total_raw_missions:,}".replace(",", " ")
    story.append(
        Paragraph(
            f"<b>Fenêtre temporelle :</b> La période du <b>{START_DATE}</b> (lundi) au <b>{END_DATE}</b> "
            f"(dimanche) couvre <b>91 jours consécutifs</b>, soit une approximation propre de trois mois "
            f"exactement alignée sur <b>13 semaines complètes du lundi au dimanche (W01 à W13)</b>. "
            f"Cet alignement évite tout biais de troncature aux bornes lors de l'agrégation hebdomadaire.<br/>"
            f"<b>Schéma brut et grille complète :</b> Le fichier <code>data/missions.csv</code> "
            f"contient <b>{total_missions_str} missions individuelles</b> au schéma exact "
            f"<code>date,heure,zone</code>. Avant modélisation, les événements sont projetés sur la "
            f"grille cartésienne complète des <b>455 combinaisons (91 dates × 5 zones)</b> en imputant "
            f"explicitement <code>0</code> aux jours sans mission (<b>{zero_days_total} jours à zéro mission</b> "
            f"observés dans <i>Zone_E</i>).",
            body_style,
        )
    )

    story.append(
        Paragraph(
            "<b>Hypothèses synthétiques :</b> Les comptages journaliers suivent un processus "
            "Gamma-Poisson combinant des niveaux de base distincts selon la zone, un profil hebdomadaire "
            "(effets jour de semaine) et une légère dérive linéaire positive sur <i>Zone_A</i> et "
            "<i>Zone_B</i>, face à des régimes stationnaires sur <i>Zone_C</i>, <i>Zone_D</i> et "
            "<i>Zone_E</i> (faible volume).",
            body_style,
        )
    )

    eda_rows = [
        [
            "Zone",
            "Total\n(91 j)",
            "Part\n(%)",
            "Moy./jour",
            "Jours à\n0 mission",
            "Moy./sem.\n(W01–W13)",
            "Écart-type\nhebdo.",
            "Min–Max\nhebdo.",
            "Pente lin.\n(miss./sem.)",
        ]
    ]
    for _, r in eda_summary_df.iterrows():
        eda_rows.append(
            [
                str(r["zone"]),
                f"{int(r['total_missions'])}",
                f"{r['share_pct']:.2f} %",
                f"{r['daily_mean']:.2f}",
                f"{int(r['zero_mission_days'])}",
                f"{r['weekly_mean']:.2f}",
                f"{r['weekly_std']:.2f}",
                f"{int(r['weekly_min'])} – {int(r['weekly_max'])}",
                f"{r['weekly_slope_per_week']:+.2f}",
            ]
        )
    story.append(
        _styled_table(
            eda_rows,
            col_widths=[2.2 * cm, 1.6 * cm, 1.7 * cm, 1.8 * cm, 1.9 * cm, 2.2 * cm, 2.0 * cm, 2.1 * cm, 2.1 * cm],
        )
    )
    story.append(Spacer(1, 0.22 * cm))
    story.append(_scaled_image(FIG_EDA_WEEKDAY, max_width_cm=17.5, max_height_cm=6.8))

    # 3. Méthodes comparées & Backtesting
    story.append(Paragraph("3. Comparaison des méthodes et protocole de backtesting (W05–W13)", h1_style))
    story.append(
        Paragraph(
            "Dans le cadre d'un historique court (~3 mois / 13 semaines), nous comparons trois "
            "méthodes interprétables prédisant les 7 jours suivants par zone avant sommation hebdomadaire :<br/>"
            "• <b>Naïf saisonnier (S-1) :</b> reconduit pour chaque jour la valeur observée le même jour "
            "de la semaine précédente (référence immédiate sans lissage).<br/>"
            "• <b>Moyenne mobile 4 semaines (MM-4S) :</b> prédit chaque jour comme la moyenne des 4 "
            "derniers mêmes jours de la semaine (équivalent en total hebdomadaire à la moyenne des 4 "
            "dernières semaines complètes).<br/>"
            "• <b>Holt-Winters additif hebdomadaire (période = 7 jours) :</b> lissage exponentiel à "
            "niveau, tendance linéaire et saisonnalité de 7 jours, initialisé et optimisé uniquement "
            "sur la fenêtre d'entraînement disponible.",
            body_style,
        )
    )

    story.append(
        Paragraph(
            "<b>Protocole d'évaluation sans fuite temporelle :</b> Validation par origine glissante "
            "à fenêtre croissante sur <b>W05 à W13 (9 plis × 5 zones = 45 évaluations)</b>. Le premier "
            "pli entraîne les modèles sur <code>W01–W04</code> (4 semaines complètes = 28 jours) pour "
            "prédire <code>W05</code>, puis la fenêtre s'étend semaine par semaine jusqu'à "
            "<code>W01–W12 → W13</code>. Aucune observation future n'est utilisée. Les métriques "
            "principales retenues sont la <b>MAE hebdomadaire</b> et le <b>WAPE hebdomadaire</b> "
            "(préféré au MAPE qui pénalise artificiellement les petits volumes de <i>Zone_E</i>), "
            "complétées par la <b>RMSE</b>.",
            body_style,
        )
    )

    story.append(PageBreak())

    bt_rows = [
        [
            "Rang",
            "Méthode de prévision",
            "Évaluations\n(zone-sem.)",
            "MAE hebdo.\n(missions)",
            "WAPE hebdo.\n(%)",
            "RMSE hebdo.\n(suppl.)",
        ]
    ]
    for _, r in backtest_summary_df.sort_values("rank").iterrows():
        bt_rows.append(
            [
                f"#{int(r['rank'])}",
                str(r["model_label_fr"]),
                f"{int(r['n_zone_weeks'])}",
                f"{r['weekly_mae']:.3f}",
                f"{r['weekly_wape_pct']:.2f} %",
                f"{r['weekly_rmse']:.3f}",
            ]
        )
    story.append(
        _styled_table(
            bt_rows,
            col_widths=[1.4 * cm, 6.2 * cm, 2.4 * cm, 2.5 * cm, 2.5 * cm, 2.6 * cm],
            highlight_row_idx=1,
        )
    )
    story.append(Spacer(1, 0.22 * cm))
    story.append(_scaled_image(FIG_BACKTEST, max_width_cm=17.5, max_height_cm=6.8))

    # 4. Justification du choix de méthode & lecture opérationnelle
    story.append(Paragraph("4. Justification du choix de la méthode retenue (MM-4S)", h1_style))
    story.append(
        Paragraph(
            "<b>1. Supériorité empirique globale (compromis biais-variance) :</b> Sur 45 évaluations "
            "hors-échantillon (W05–W13), la <b>Moyenne mobile 4 semaines (MM-4S)</b> réduit l'erreur "
            "absolue moyenne de <b>12,1 %</b> par rapport au Naïf saisonnier (MAE : 7,24 vs 8,24 ; "
            "WAPE : 9,29 % vs 10,58 %) et de <b>21,1 %</b> par rapport à Holt-Winters (MAE : 7,24 vs 9,18 ; "
            "WAPE : 9,29 % vs 11,77 %). En moyennant 4 réalisations hebdomadaires, elle divise par quatre "
            "la variance aléatoire d'une semaine isolée.<br/>"
            "<b>2. Analyse fine par zone :</b> Le détail par zone montre que <b>Holt-Winters</b> obtient "
            "la meilleure précision sur <i>Zone_A</i> (MAE = 8,94 vs 9,61 pour MM-4S), où le volume élevé "
            "(~139 missions/semaine) et la hausse régulière (+1,82/sem.) permettent d'estimer fiablement "
            "la pente. En revanche, sur les séries plus courtes ou bruitées (<i>Zone_C</i>, <i>Zone_D</i>, "
            "<i>Zone_E</i>, surtout lors des premiers plis W05–W07 ne disposant que de 4 à 6 semaines "
            "d'historique), l'estimation simultanée du niveau, de la tendance et des 7 coefficients "
            "saisonniers accroît la variance de prévision.<br/>"
            "<b>3. Pertinence pour un historique de 3 mois :</b> Avec seulement 13 semaines de recul, "
            "MM-4S offre le meilleur équilibre entre robustesse statistique, transparence immédiate et "
            "reproductibilité. Avec un historique plus long (6 à 12+ mois dans le cadre complet du stage "
            "ING-03), une réévaluation vers Holt-Winters amorti ou une régression de comptage (Poisson) "
            "deviendrait pertinente sur les zones à forte tendance.",
            body_style,
        )
    )

    # Per-zone compact comparison table + all 3 models W14 comparison
    z_comp = [["Zone", "MAE Naïf (S-1)", "MAE MM-4S (Retenu)", "MAE Holt-Winters", "Prév. W14 retenue", "Part W14 (%)"]]
    f_idx = forecast_w14_df.set_index("zone")
    for z in eda_summary_df["zone"]:
        sub = backtest_by_zone_df[backtest_by_zone_df["zone"] == z].set_index("model")
        z_comp.append(
            [
                str(z),
                f"{sub.loc['Seasonal_Naive', 'weekly_mae']:.2f}",
                f"{sub.loc['Moving_Average_4W', 'weekly_mae']:.2f}",
                f"{sub.loc['Holt_Winters_Weekly', 'weekly_mae']:.2f}",
                f"{int(f_idx.loc[z, 'predicted_missions_rounded'])} ({f_idx.loc[z, 'predicted_missions_exact']:.2f})",
                f"{f_idx.loc[z, 'demand_share_pct']:.2f} %",
            ]
        )
    story.append(
        KeepTogether(
            [
                Paragraph("<b>Synthèse par zone (MAE sur W05–W13 et prévision finale W14) :</b>", body_style),
                _styled_table(
                    z_comp,
                    col_widths=[2.3 * cm, 2.8 * cm, 3.2 * cm, 3.0 * cm, 3.3 * cm, 3.0 * cm],
                ),
            ]
        )
    )
    story.append(Spacer(1, 0.2 * cm))
    story.append(
        Paragraph(
            "<b>Lecture opérationnelle prudente :</b> Les parts relatives de demande prévue pour W14 "
            "(<i>Zone_A</i> : 37,5 %, <i>Zone_B</i> : 25,0 %, <i>Zone_C</i> : 21,1 %, <i>Zone_D</i> : 14,2 %, "
            "<i>Zone_E</i> : 2,3 %) fournissent un repère proportionnel de charge attendue entre zones. "
            "En l'absence de données réelles sur la taille de flotte, les temps de trajet inter-zones ou "
            "la durée d'immobilisation par intervention, aucune recommandation chiffrée d'affectation "
            "d'ambulances n'est extrapolée au-delà de cette répartition de la demande.",
            note_style,
        )
    )

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return output_path
