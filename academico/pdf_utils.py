"""Generación de boletines digitales en formato PDF usando ReportLab (Req. #58 y #73)."""
from decimal import Decimal
from io import BytesIO
from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def generar_boletin_pdf(estudiante, filas_materias, promedio_general, periodo_label, observacion_texto):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"Boletin_{estudiante.identificacion}",
    )

    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        "TituloBoletin",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "Subtitulo",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    normal = styles["Normal"]

    elementos = []
    elementos.append(Paragraph("BOLETÍN ACADÉMICO DIGITAL", titulo_style))
    elementos.append(Paragraph(f"Reporte de rendimiento — {periodo_label}", sub_style))

    # Tabla de datos del estudiante
    datos_est = [
        ["Estudiante:", estudiante.nombre_completo, "Identificación:", estudiante.identificacion],
        ["Grado:", estudiante.grado.nombre, "Grupo:", estudiante.grupo],
        [
            "Promedio general:",
            str(promedio_general) if promedio_general is not None else "Sin notas",
            "Estado:",
            (
                "Sin notas"
                if promedio_general is None
                else ("APROBADO" if promedio_general >= Decimal(str(settings.NOTA_APROBACION)) else "REPROBADO")
            ),
        ],
    ]
    tabla_est = Table(datos_est, colWidths=[3.3 * cm, 6.0 * cm, 3.0 * cm, 5.2 * cm])
    tabla_est.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2ff")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#eef2ff")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1e293b")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elementos.append(tabla_est)
    elementos.append(Spacer(1, 14))

    # Tabla de materias y notas
    data_tabla = [["Materia", "Notas registradas", "Promedio", "Estado"]]
    for fila in filas_materias:
        notas_txt = ", ".join(
            f"{n.concepto} (P{n.periodo}): {n.valor}" for n in fila["notas"]
        ) or "Sin calificaciones"
        prom_txt = str(fila["promedio"]) if fila["promedio"] is not None else "—"
        data_tabla.append(
            [
                Paragraph(fila["materia"].nombre, normal),
                Paragraph(notas_txt, normal),
                prom_txt,
                fila["estado"],
            ]
        )

    tabla_notas = Table(data_tabla, colWidths=[4.2 * cm, 8.8 * cm, 2.2 * cm, 2.3 * cm], repeatRows=1)
    estilo_notas = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9.5),
        ("ALIGN", (2, 1), (3, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]
    tabla_notas.setStyle(TableStyle(estilo_notas))
    elementos.append(tabla_notas)
    elementos.append(Spacer(1, 14))

    # Observaciones académicas
    elementos.append(Paragraph("<b>Observaciones académicas:</b>", normal))
    elementos.append(Spacer(1, 4))
    obs_box = Table(
        [[Paragraph(observacion_texto or "Sin observaciones registradas para este periodo.", normal)]],
        colWidths=[17.5 * cm],
    )
    obs_box.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elementos.append(obs_box)
    elementos.append(Spacer(1, 24))

    pie_texto = (
        f"Escala institucional: {settings.NOTA_MINIMA} a {settings.NOTA_MAXIMA} | "
        f"Nota mínima de aprobación: {settings.NOTA_APROBACION}"
    )
    elementos.append(Paragraph(pie_texto, sub_style))

    doc.build(elementos)
    buffer.seek(0)
    return buffer
