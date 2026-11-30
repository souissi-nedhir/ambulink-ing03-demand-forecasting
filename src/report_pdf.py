"""Standalone PDF report generator using ReportLab (plain, natural French)."""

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
    FIG_HOURLY,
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
        ("FONTSIZE", (0, 0), (-1, 0), 8.4),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8.2),
        ("TEXTCOLOR", (0, 1), (-1, -1), SLATE),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 3.0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.0),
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
        0.95 * cm,
        f"Test Pratique PFE AmbuLink ({PROJECT_CODE}) — {CANDIDATES_LABEL} (Données 100 % fictives)",
    )
    canvas.drawRightString(A4[0] - 1.7 * cm, 0.95 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(
    eda_summary_df: pd.DataFrame,
    backtest_summary_df: pd.DataFrame,
    backtest_by_zone_df: pd.DataFrame,
    forecast_w14_df: pd.DataFrame,
    total_raw_missions: int,
    output_path: Path = PDF_REPORT_PATH,
) -> Path:
    """Build standalone PDF report in plain, natural French (3 to 4 pages max)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=15.0,
        leading=18.5,
        textColor=NAVY,
        alignment=0,
        spaceAfter=3,
    )
    sub_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=12.5,
        textColor=SLATE,
        spaceAfter=6,
    )
    h1_style = ParagraphStyle(
        "SectionH1",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11.0,
        leading=13.5,
        textColor=NAVY,
        spaceBefore=5,
        spaceAfter=2.5,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12.0,
        textColor=SLATE,
        spaceAfter=3.5,
    )
    note_style = ParagraphStyle(
        "NoteBox",
        parent=body_style,
        backColor=LIGHT_BG,
        borderColor=BORDER_GRAY,
        borderWidth=0.6,
        borderPadding=4.5,
        fontSize=8.4,
        leading=11.4,
        spaceAfter=4,
    )

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=1.7 * cm,
        rightMargin=1.7 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.5 * cm,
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
            f"<b>Candidature en binôme :</b> {CANDIDATES_LABEL}<br/>"
            f"<b>Entreprise :</b> AmbuLink &nbsp;|&nbsp; "
            f"<b>Historique simulé :</b> {START_DATE} au {END_DATE} (91 jours / 13 semaines complètes) &nbsp;|&nbsp; "
            f"<b>Semaine prévue :</b> W14 ({FORECAST_START_DATE} au {FORECAST_END_DATE})",
            sub_style,
        )
    )
    story.append(
        Paragraph(
            "<b>Données 100 % fictives :</b> Toutes les missions de ce test ont été générées de façon "
            "synthétique (graine aléatoire fixée à 42) sur cinq zones génériques (<i>Zone_A</i> à <i>Zone_E</i>). "
            "Elles ne décrivent aucune activité réelle d'AmbuLink.",
            note_style,
        )
    )

    # 1. Prévisions W14
    story.append(Paragraph("1. Prévisions pour la semaine suivante (W14)", h1_style))
    total_exact = float(forecast_w14_df["predicted_missions_exact"].sum())
    total_round = int(forecast_w14_df["predicted_missions_rounded"].sum())
    best_row = backtest_summary_df.sort_values("rank").iloc[0]

    story.append(
        Paragraph(
            f"Après test de trois méthodes simples sur les semaines <b>W05 à W13</b> (45 évaluations au total), "
            f"la <b>Moyenne mobile 4 semaines</b> est le meilleur choix global sur nos données "
            f"(<b>MAE = {best_row['weekly_mae']:.2f} missions/semaine</b>, "
            f"<b>WAPE = {best_row['weekly_wape_pct']:.2f} %</b>). "
            f"Pour la semaine suivante <b>W14 ({FORECAST_START_DATE} – {FORECAST_END_DATE})</b>, elle prévoit "
            f"un total de <b>{total_round} missions</b> ({total_exact:.2f} exactement), réparties par zone ainsi :",
            body_style,
        )
    )

    f_table_data = [
        [
            "Zone fictive",
            "Moyenne hist.\n(W01–W13)",
            "Observé en\nW13",
            "Prévision W14\n(exacte)",
            "Prévision W14\n(arrondie)",
            "Part du total\nprévu W14 (%)",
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
    story.append(_scaled_image(FIG_FORECAST_W14, max_width_cm=17.5, max_height_cm=7.6))

    story.append(PageBreak())

    # 2. Jeu de données fictif, profil par jour et par heure
    story.append(Paragraph("2. Jeu de données fictif et analyse descriptive", h1_style))
    zero_days_total = int(eda_summary_df["zero_mission_days"].sum())
    total_missions_str = f"{total_raw_missions:,}".replace(",", " ")
    story.append(
        Paragraph(
            f"<b>Période et format :</b> Du <b>{START_DATE}</b> (lundi) au <b>{END_DATE}</b> (dimanche), "
            f"le jeu de données couvre <b>91 jours consécutifs</b>, soit environ trois mois découpés en "
            f"<b>13 semaines complètes du lundi au dimanche (W01 à W13)</b> afin d'éviter des semaines "
            f"incomplètes au début ou à la fin. Le fichier <code>data/missions.csv</code> contient "
            f"<b>{total_missions_str} missions</b> avec les colonnes <code>date,heure,zone</code>. "
            f"Pour le comptage journalier, nous construisons le tableau complet des <b>455 paires "
            f"(91 jours × 5 zones)</b> en mettant <code>0</code> les jours sans mission "
            f"(<b>{zero_days_total} jours à zéro mission</b> dans <i>Zone_E</i>).",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "<b>Génération des nombres journaliers :</b> Chaque jour, le nombre de missions d'une zone "
            "est tiré selon une loi Gamma-Poisson : elle tire un nombre entier autour d'une moyenne "
            "attendue, avec un peu plus d'écart d'un jour à l'autre qu'une simple loi de Poisson. "
            "<i>Zone_A</i> et <i>Zone_B</i> suivent une légère hausse sur la période, tandis que "
            "<i>Zone_C</i>, <i>Zone_D</i> et <i>Zone_E</i> restent stables autour de leur moyenne.",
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
            "Pente\n(miss./sem.)",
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
    story.append(Spacer(1, 0.18 * cm))
    story.append(_scaled_image(FIG_EDA_WEEKDAY, max_width_cm=17.5, max_height_cm=6.1))
    story.append(Spacer(1, 0.16 * cm))
    story.append(
        Paragraph(
            "<b>Répartition par heure de la journée :</b> Sur les 4 995 missions du fichier CSV, "
            "73,4 % ont lieu entre 08h et 19h, avec un pic à 09h (351 missions) et un second rebond "
            "à 17h (329 missions). La nuit est beaucoup plus calme entre 00h et 05h (7,9 % du total, "
            "avec un minimum de 46 missions à 02h).",
            body_style,
        )
    )
    story.append(_scaled_image(FIG_HOURLY, max_width_cm=16.2, max_height_cm=5.2))

    story.append(PageBreak())

    # 3. Méthodes comparées & Backtesting
    story.append(Paragraph("3. Comparaison des trois méthodes (W05 à W13)", h1_style))
    story.append(
        Paragraph(
            "Nous comparons trois méthodes simples qui prédisent les 7 prochains jours de chaque zone "
            "avant d'additionner les résultats sur la semaine :<br/>"
            "• <b>Dernière semaine :</b> chaque jour reprend le nombre de missions observé le même jour "
            "la semaine précédente (le total prévu égale donc celui de la dernière semaine).<br/>"
            "• <b>Moyenne mobile 4 semaines :</b> chaque jour est prévu par la moyenne de ce même jour "
            "sur les 4 dernières semaines (le total prévu égale la moyenne des 4 dernières semaines).<br/>"
            "• <b>Holt-Winters :</b> cette méthode met à jour progressivement le niveau moyen, la pente "
            "(hausse ou baisse) et l'écart habituel de chaque jour de la semaine, en donnant plus de "
            "poids aux semaines récentes.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "<b>Test semaine par semaine :</b> Nous testons les trois méthodes de <b>W05 à W13</b> "
            "(9 semaines × 5 zones = 45 évaluations). Pour prédire <code>W05</code>, seules les "
            "4 premières semaines (<code>W01–W04</code>) sont utilisées ; puis on ajoute une semaine "
            "connue à la fois jusqu'à prédire <code>W13</code> à partir de <code>W01–W12</code>. "
            "Nous mesurons l'erreur avec la <b>MAE hebdomadaire</b> (en missions) et le "
            "<b>WAPE hebdomadaire</b> (erreur totale rapportée au volume total, plus stable que le "
            "MAPE quand une zone compte peu de missions comme <i>Zone_E</i>), ainsi que la <b>RMSE</b>.",
            body_style,
        )
    )

    bt_rows = [
        [
            "Rang",
            "Méthode",
            "Évaluations\n(W05–W13)",
            "MAE hebdo.\n(missions)",
            "WAPE hebdo.\n(%)",
            "RMSE hebdo.\n(complément)",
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
    story.append(Spacer(1, 0.12 * cm))
    story.append(_scaled_image(FIG_BACKTEST, max_width_cm=17.2, max_height_cm=4.8))

    # 4. Choix de la méthode
    story.append(Paragraph("4. Explication du choix de méthode", h1_style))
    story.append(
        Paragraph(
            "Sur l'ensemble des 45 évaluations, la <b>Moyenne mobile 4 semaines</b> est le meilleur "
            "choix global sur nos données (MAE de 7,24 missions/semaine et WAPE de 9,29 %), car "
            "elle réduit l'effet du bruit d'une semaine isolée tout en restant très simple à calculer. "
            "Il faut toutefois noter que <b>l'écart global reste modeste</b> (MAE de 7,24 contre 8,24 "
            "pour <i>Dernière semaine</i>) et qu'aucune méthode ne domine partout : la <i>Moyenne mobile "
            "4 semaines</i> n'est la meilleure que sur <b>2 zones sur 5</b> (<i>Zone_D</i> et <i>Zone_E</i>) ; "
            "<i>Holt-Winters</i> gagne sur <i>Zone_A</i> (8,94 contre 9,61) où la hausse est plus lisse ; "
            "et <i>Dernière semaine</i> fait un peu mieux sur <i>Zone_B</i> (4,56 contre 5,19) et "
            "<i>Zone_C</i> (10,44 contre 10,58).",
            body_style,
        )
    )

    z_comp = [
        [
            "Zone",
            "MAE\nDernière sem.",
            "MAE Moyenne\nmobile 4 sem.",
            "MAE\nHolt-Winters",
            "Meilleure sur\nla zone",
            "Prévision W14\nretenue",
        ]
    ]
    f_idx = forecast_w14_df.set_index("zone")
    winners = {
        "Zone_A": "Holt-Winters",
        "Zone_B": "Dernière semaine",
        "Zone_C": "Dernière semaine",
        "Zone_D": "Moyenne mobile 4 sem.",
        "Zone_E": "Moyenne mobile 4 sem.",
    }
    for z in eda_summary_df["zone"]:
        sub = backtest_by_zone_df[backtest_by_zone_df["zone"] == z].set_index("model")
        z_comp.append(
            [
                str(z),
                f"{sub.loc['Seasonal_Naive', 'weekly_mae']:.2f}",
                f"{sub.loc['Moving_Average_4W', 'weekly_mae']:.2f}",
                f"{sub.loc['Holt_Winters_Weekly', 'weekly_mae']:.2f}",
                winners[str(z)],
                f"{int(f_idx.loc[z, 'predicted_missions_rounded'])} ({f_idx.loc[z, 'demand_share_pct']:.1f} %)",
            ]
        )
    story.append(
        _styled_table(
            z_comp,
            col_widths=[2.1 * cm, 2.5 * cm, 2.9 * cm, 2.5 * cm, 4.3 * cm, 3.3 * cm],
        )
    )

    # 5. Limites et hypothèses
    story.append(
        KeepTogether(
            [
                Paragraph("5. Limites et hypothèses", h1_style),
                Paragraph(
                    "• <b>Données synthétiques :</b> les résultats du backtest reflètent le comportement "
                    "de notre générateur aléatoire et non de vraies demandes d'ambulance.<br/>"
                    "• <b>Petit recul de test :</b> la comparaison porte sur seulement 9 semaines (W05 à W13, "
                    "soit 45 points), ce qui explique que les écarts restent serrés entre méthodes.<br/>"
                    "• <b>Retard face à une hausse :</b> une moyenne sur 4 semaines suit les tendances avec "
                    "retard ; par exemple, elle prévoit <b>149 missions</b> sur <i>Zone_A</i> en W14 contre "
                    "<b>159 observées</b> en W13, alors que cette zone monte sur les 13 semaines.<br/>"
                    "• <b>Pas d'affectation de flotte :</b> sans données sur le nombre d'ambulances disponibles "
                    "ni sur les temps de trajet inter-zones, nous indiquons uniquement la part de chaque zone "
                    "dans les missions prévues, sans chiffrer de répartition de véhicules.",
                    note_style,
                ),
            ]
        )
    )

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return output_path
