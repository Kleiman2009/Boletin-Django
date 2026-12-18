"""
Vistas de Django (la lógica que conecta las URLs, los Modelos y las Plantillas HTML).
Todas las vistas académicas están protegidas con @login_required para que solo el DOCENTE acceda.
"""
import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.db.models import Avg, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    CalificacionEditForm,
    EstudianteForm,
    GradoForm,
    MateriaForm,
    ObservacionForm,
)
from .models import (
    PERIODOS_CHOICES,
    Calificacion,
    Estudiante,
    Grado,
    HistorialNota,
    Materia,
    ObservacionBoletin,
)
from .pdf_utils import generar_boletin_pdf


def docente_login(request):
    if request.user.is_authenticated:
        return redirect("academico:dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("academico:dashboard")
        messages.error(request, "Usuario o contraseña incorrectos.")

    return render(request, "academico/login.html")


def docente_logout(request):
    if request.method == "POST":
        logout(request)
        messages.info(request, "Sesión cerrada correctamente.")
    return redirect("academico:login")


def _nota_min_aprobacion():
    return Decimal(str(settings.NOTA_APROBACION))


@login_required
def dashboard(request):
    """Panel principal con estadísticas académicas, alertas y gráficos Chart.js."""
    periodo = request.GET.get("periodo", "").strip()
    if periodo not in {"1", "2", "3", "4"}:
        periodo = ""

    nota_aprob = _nota_min_aprobacion()
    grados = list(Grado.objects.filter(activo=True).order_by("nombre"))
    estudiantes = list(Estudiante.objects.filter(activo=True).select_related("grado"))

    total_estudiantes = len(estudiantes)
    estudiantes_con_promedio = []
    riesgo = []
    aprobados = 0
    reprobados = 0

    for est in estudiantes:
        prom = est.promedio_general(periodo=periodo or None)
        if prom is not None:
            materias_bajas = []
            for mat in est.grado.materias.all():
                pm = est.promedio_materia(mat, periodo=periodo or None)
                if pm is not None and pm < nota_aprob:
                    materias_bajas.append({"materia": mat.nombre, "promedio": pm})

            info = {
                "estudiante": est,
                "promedio": prom,
                "materias_bajas": materias_bajas,
            }
            estudiantes_con_promedio.append(info)
            if prom < nota_aprob:
                reprobados += 1
                riesgo.append(info)
            else:
                aprobados += 1

    # Ranking institucional (mejores promedios)
    ranking = sorted(estudiantes_con_promedio, key=lambda x: x["promedio"], reverse=True)
    mejor_institucional = ranking[0] if ranking else None

    # Estadísticas por grado (máximo 2 grados en v1)
    resumen_grados = []
    for g in grados:
        qs_cal = Calificacion.objects.filter(estudiante__grado=g, estudiante__activo=True)
        if periodo:
            qs_cal = qs_cal.filter(periodo=periodo)
        prom_g = qs_cal.aggregate(p=Avg("valor"))["p"]
        prom_g_round = round(float(prom_g), 2) if prom_g is not None else 0.0

        est_grado = [x for x in ranking if x["estudiante"].grado_id == g.id]
        resumen_grados.append(
            {
                "grado": g,
                "cantidad": Estudiante.objects.filter(grado=g, activo=True).count(),
                "promedio": prom_g_round,
                "mejor": est_grado[0] if est_grado else None,
            }
        )

    # Materias con menor rendimiento
    materias_rendimiento = []
    for m in Materia.objects.select_related("grado").all():
        qs = m.calificaciones.all()
        if periodo:
            qs = qs.filter(periodo=periodo)
        avg_m = qs.aggregate(p=Avg("valor"))["p"]
        if avg_m is not None:
            materias_rendimiento.append(
                {
                    "materia": f"{m.nombre} ({m.grado.nombre})",
                    "promedio": round(float(avg_m), 2),
                }
            )
    materias_bajo_rendimiento = sorted(materias_rendimiento, key=lambda x: x["promedio"])

    context = {
        "periodo": periodo,
        "periodos_choices": PERIODOS_CHOICES,
        "total_estudiantes": total_estudiantes,
        "aprobados": aprobados,
        "reprobados": reprobados,
        "nota_aprobacion": settings.NOTA_APROBACION,
        "resumen_grados": resumen_grados,
        "mejor_institucional": mejor_institucional,
        "ranking": ranking[:10],
        "riesgo": sorted(riesgo, key=lambda x: x["promedio"]),
        "materias_bajo_rendimiento": materias_bajo_rendimiento[:8],
        # Datos serializados para Chart.js
        "chart_grados_labels": json.dumps([r["grado"].nombre for r in resumen_grados]),
        "chart_grados_values": json.dumps([r["promedio"] for r in resumen_grados]),
        "chart_materias_labels": json.dumps([m["materia"] for m in materias_bajo_rendimiento[:6]]),
        "chart_materias_values": json.dumps([m["promedio"] for m in materias_bajo_rendimiento[:6]]),
        "chart_aprob_data": json.dumps([aprobados, reprobados]),
    }
    return render(request, "academico/dashboard.html", context)


# ---------- Estudiantes ----------

@login_required
def estudiantes_list(request):
    q = request.GET.get("q", "").strip()
    grado_id = request.GET.get("grado", "").strip()
    grupo = request.GET.get("grupo", "").strip()

    estudiantes = Estudiante.objects.select_related("grado").all()
    if q:
        estudiantes = estudiantes.filter(
            Q(nombres__icontains=q) | Q(apellidos__icontains=q) | Q(identificacion__icontains=q)
        )
    if grado_id:
        estudiantes = estudiantes.filter(grado_id=grado_id)
    if grupo:
        estudiantes = estudiantes.filter(grupo__iexact=grupo)

    grupos_disponibles = (
        Estudiante.objects.values_list("grupo", flat=True).distinct().order_by("grupo")
    )
    return render(
        request,
        "academico/estudiantes_list.html",
        {
            "estudiantes": estudiantes,
            "grados": Grado.objects.all(),
            "grupos": grupos_disponibles,
            "q": q,
            "grado_id": grado_id,
            "grupo": grupo,
        },
    )


@login_required
def estudiante_create(request):
    form = EstudianteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Estudiante registrado correctamente.")
        return redirect("academico:estudiantes_list")
    return render(
        request,
        "academico/estudiante_form.html",
        {"form": form, "titulo": "Registrar estudiante"},
    )


@login_required
def estudiante_edit(request, pk):
    est = get_object_or_404(Estudiante, pk=pk)
    form = EstudianteForm(request.POST or None, instance=est)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Información del estudiante actualizada.")
        return redirect("academico:estudiantes_list")
    return render(
        request,
        "academico/estudiante_form.html",
        {"form": form, "titulo": f"Editar estudiante: {est.nombre_completo}"},
    )


@login_required
def estudiante_historial(request, pk):
    est = get_object_or_404(Estudiante.objects.select_related("grado"), pk=pk)
    calificaciones = est.calificaciones.select_related("materia", "docente").order_by(
        "periodo", "materia__nombre", "-actualizado_en"
    )
    modificaciones = HistorialNota.objects.filter(calificacion__estudiante=est).select_related(
        "calificacion__materia", "docente"
    )
    return render(
        request,
        "academico/estudiante_historial.html",
        {
            "estudiante": est,
            "calificaciones": calificaciones,
            "modificaciones": modificaciones,
        },
    )


# ---------- Grados ----------

@login_required
def grados_list(request):
    grados = Grado.objects.all()
    form = GradoForm(request.POST or None)
    if request.method == "POST":
        if grados.count() >= 2:
            messages.error(
                request,
                "La primera versión permite únicamente 2 grados académicos.",
            )
        elif form.is_valid():
            form.save()
            messages.success(request, "Grado registrado correctamente.")
            return redirect("academico:grados_list")

    detalle_grados = []
    for g in grados:
        ests = g.estudiantes.all().order_by("grupo", "apellidos")
        detalle_grados.append({"grado": g, "estudiantes": ests})

    return render(
        request,
        "academico/grados_list.html",
        {
            "detalle_grados": detalle_grados,
            "form": form,
            "puede_crear": grados.count() < 2,
        },
    )


# ---------- Materias ----------

@login_required
def materias_list(request):
    grado_id = request.GET.get("grado", "").strip()
    materias = Materia.objects.select_related("grado").all()
    if grado_id:
        materias = materias.filter(grado_id=grado_id)
    return render(
        request,
        "academico/materias_list.html",
        {
            "materias": materias,
            "grados": Grado.objects.all(),
            "grado_id": grado_id,
        },
    )


@login_required
def materia_create(request):
    form = MateriaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
            messages.success(request, "Materia creada y asignada al grado.")
            return redirect("academico:materias_list")
        except IntegrityError:
            messages.error(request, "Ya existe una materia con ese nombre en el grado seleccionado.")
    return render(
        request,
        "academico/materia_form.html",
        {"form": form, "titulo": "Registrar materia"},
    )


@login_required
def materia_edit(request, pk):
    mat = get_object_or_404(Materia, pk=pk)
    form = MateriaForm(request.POST or None, instance=mat)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Materia actualizada correctamente.")
        return redirect("academico:materias_list")
    return render(
        request,
        "academico/materia_form.html",
        {"form": form, "titulo": f"Editar materia: {mat.nombre}"},
    )


# ---------- Calificaciones ----------

@login_required
def calificaciones_view(request):
    grados = Grado.objects.filter(activo=True)
    grado_id = request.GET.get("grado", "").strip()
    grupo = request.GET.get("grupo", "").strip()
    materia_id = request.GET.get("materia", "").strip()
    periodo = request.GET.get("periodo", "1").strip()

    if periodo not in {"1", "2", "3", "4"}:
        periodo = "1"

    materias_grado = Materia.objects.filter(grado_id=grado_id) if grado_id else Materia.objects.none()
    grupos_grado = (
        Estudiante.objects.filter(grado_id=grado_id)
        .values_list("grupo", flat=True)
        .distinct()
        .order_by("grupo")
        if grado_id
        else []
    )

    if request.method == "POST":
        estudiante_id = request.POST.get("estudiante_id")
        m_id = request.POST.get("materia_id")
        p = request.POST.get("periodo", "1")
        concepto = request.POST.get("concepto", "").strip()
        valor_raw = request.POST.get("valor", "").replace(",", ".").strip()

        est = get_object_or_404(Estudiante, pk=estudiante_id)
        mat = get_object_or_404(Materia, pk=m_id)

        try:
            valor = Decimal(valor_raw)
        except (InvalidOperation, TypeError):
            messages.error(request, "Ingresa un valor numérico válido para la calificación.")
            return redirect(request.get_full_path())

        if valor < Decimal(str(settings.NOTA_MINIMA)) or valor > Decimal(str(settings.NOTA_MAXIMA)):
            messages.error(
                request,
                f"La nota debe estar dentro de la escala institucional ({settings.NOTA_MINIMA} - {settings.NOTA_MAXIMA}).",
            )
            return redirect(request.get_full_path())

        if not concepto:
            messages.error(request, "Debes indicar una descripción o concepto para la nota.")
            return redirect(request.get_full_path())

        if est.grado_id != mat.grado_id:
            messages.error(request, "La materia no corresponde al grado del estudiante.")
            return redirect(request.get_full_path())

        try:
            Calificacion.objects.create(
                estudiante=est,
                materia=mat,
                periodo=p,
                concepto=concepto,
                valor=valor,
                docente=request.user,
            )
            messages.success(request, f"Nota registrada para {est.nombre_completo} ({valor}).")
        except IntegrityError:
            messages.warning(
                request,
                "Ya existe una nota con ese mismo concepto para este estudiante, materia y periodo.",
            )
        return redirect(request.get_full_path())

    filas = []
    materia_sel = None
    if grado_id and materia_id:
        materia_sel = get_object_or_404(Materia, pk=materia_id)
        estudiantes = Estudiante.objects.filter(grado_id=grado_id, activo=True)
        if grupo:
            estudiantes = estudiantes.filter(grupo__iexact=grupo)

        nota_aprob = _nota_min_aprobacion()
        for est in estudiantes:
            notas = list(
                Calificacion.objects.filter(
                    estudiante=est, materia=materia_sel, periodo=periodo
                ).order_by("creado_en")
            )
            prom = est.promedio_materia(materia_sel, periodo=periodo)
            if prom is None:
                estado = "Sin notas"
            elif prom >= nota_aprob:
                estado = "Aprobado"
            else:
                estado = "Reprobado"
            filas.append(
                {
                    "estudiante": est,
                    "notas": notas,
                    "promedio": prom,
                    "estado": estado,
                }
            )

    return render(
        request,
        "academico/calificaciones.html",
        {
            "grados": grados,
            "materias_grado": materias_grado,
            "grupos_grado": grupos_grado,
            "periodos_choices": PERIODOS_CHOICES,
            "grado_id": grado_id,
            "grupo": grupo,
            "materia_id": materia_id,
            "materia_sel": materia_sel,
            "periodo": periodo,
            "filas": filas,
            "nota_minima": settings.NOTA_MINIMA,
            "nota_maxima": settings.NOTA_MAXIMA,
        },
    )


@login_required
def nota_editar(request, pk):
    nota = get_object_or_404(Calificacion.objects.select_related("estudiante", "materia"), pk=pk)
    valor_anterior = nota.valor
    form = CalificacionEditForm(request.POST or None, instance=nota)

    if request.method == "POST" and form.is_valid():
        actualizada = form.save(commit=False)
        actualizada.docente = request.user
        try:
            actualizada.save()
        except IntegrityError:
            messages.error(request, "Ya existe otra nota con ese mismo concepto en ese periodo.")
            return render(request, "academico/nota_editar.html", {"form": form, "nota": nota})

        if valor_anterior != actualizada.valor:
            HistorialNota.objects.create(
                calificacion=actualizada,
                valor_anterior=valor_anterior,
                valor_nuevo=actualizada.valor,
                motivo=form.cleaned_data.get("motivo", ""),
                docente=request.user,
            )
        messages.success(request, "Calificación actualizada y registrada en el historial.")
        return redirect(
            f"/calificaciones/?grado={nota.estudiante.grado_id}&grupo={nota.estudiante.grupo}"
            f"&materia={nota.materia_id}&periodo={nota.periodo}"
        )

    return render(request, "academico/nota_editar.html", {"form": form, "nota": nota})


# ---------- Boletines Digitales ----------

def _construir_datos_boletin(estudiante, periodo):
    nota_aprob = _nota_min_aprobacion()
    materias = estudiante.grado.materias.all()
    filas = []
    for mat in materias:
        qs = Calificacion.objects.filter(estudiante=estudiante, materia=mat)
        if periodo:
            qs = qs.filter(periodo=periodo)
        notas = list(qs.order_by("periodo", "creado_en"))
        prom = estudiante.promedio_materia(mat, periodo=periodo or None)
        if prom is None:
            estado = "Sin notas"
        elif prom >= nota_aprob:
            estado = "Aprobado"
        else:
            estado = "Reprobado"
        filas.append({"materia": mat, "notas": notas, "promedio": prom, "estado": estado})

    promedio_general = estudiante.promedio_general(periodo=periodo or None)
    return filas, promedio_general


@login_required
def boletines_list(request):
    q = request.GET.get("q", "").strip()
    grado_id = request.GET.get("grado", "").strip()
    estudiantes = Estudiante.objects.select_related("grado").filter(activo=True)
    if q:
        estudiantes = estudiantes.filter(
            Q(nombres__icontains=q) | Q(apellidos__icontains=q) | Q(identificacion__icontains=q)
        )
    if grado_id:
        estudiantes = estudiantes.filter(grado_id=grado_id)
    return render(
        request,
        "academico/boletines_list.html",
        {
            "estudiantes": estudiantes,
            "grados": Grado.objects.all(),
            "q": q,
            "grado_id": grado_id,
        },
    )


@login_required
def boletin_detalle(request, pk):
    est = get_object_or_404(Estudiante.objects.select_related("grado"), pk=pk)
    periodo = request.GET.get("periodo", "").strip()
    if periodo not in {"1", "2", "3", "4"}:
        periodo = ""

    obs_periodo = periodo or "1"
    observacion, _ = ObservacionBoletin.objects.get_or_create(
        estudiante=est,
        periodo=obs_periodo,
        defaults={"docente": request.user},
    )

    form_obs = ObservacionForm(request.POST or None, instance=observacion)
    if request.method == "POST" and form_obs.is_valid():
        obj = form_obs.save(commit=False)
        obj.docente = request.user
        obj.save()
        messages.success(request, "Observaciones del boletín guardadas.")
        return redirect(f"{request.path}?periodo={periodo}" if periodo else request.path)

    filas, promedio_general = _construir_datos_boletin(est, periodo)
    periodo_label = f"Periodo {periodo}" if periodo else "Acumulado anual"

    return render(
        request,
        "academico/boletin_detalle.html",
        {
            "estudiante": est,
            "filas": filas,
            "promedio_general": promedio_general,
            "periodo": periodo,
            "periodo_label": periodo_label,
            "periodos_choices": PERIODOS_CHOICES,
            "form_obs": form_obs,
            "nota_aprobacion": settings.NOTA_APROBACION,
        },
    )


@login_required
def boletin_pdf(request, pk):
    est = get_object_or_404(Estudiante.objects.select_related("grado"), pk=pk)
    periodo = request.GET.get("periodo", "").strip()
    if periodo not in {"1", "2", "3", "4"}:
        periodo = ""

    filas, promedio_general = _construir_datos_boletin(est, periodo)
    periodo_label = f"Periodo {periodo}" if periodo else "Acumulado anual"
    obs = ObservacionBoletin.objects.filter(estudiante=est, periodo=periodo or "1").first()
    obs_texto = obs.texto if obs else ""

    buffer = generar_boletin_pdf(est, filas, promedio_general, periodo_label, obs_texto)
    filename = f"boletin_{est.identificacion}_{periodo or 'anual'}.pdf"
    return FileResponse(buffer, as_attachment=True, filename=filename)
