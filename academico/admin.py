from django.contrib import admin
from .models import Grado, Materia, Estudiante, Calificacion, HistorialNota, ObservacionBoletin


@admin.register(Grado)
class GradoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "descripcion", "activo")
    search_fields = ("nombre",)


@admin.register(Materia)
class MateriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "codigo", "grado", "intensidad_horaria")
    list_filter = ("grado",)
    search_fields = ("nombre", "codigo")


@admin.register(Estudiante)
class EstudianteAdmin(admin.ModelAdmin):
    list_display = ("identificacion", "nombres", "apellidos", "grado", "grupo", "activo")
    list_filter = ("grado", "grupo", "activo")
    search_fields = ("identificacion", "nombres", "apellidos")


@admin.register(Calificacion)
class CalificacionAdmin(admin.ModelAdmin):
    list_display = ("estudiante", "materia", "periodo", "concepto", "valor", "docente", "actualizado_en")
    list_filter = ("periodo", "materia__grado", "materia")
    search_fields = ("estudiante__nombres", "estudiante__apellidos", "estudiante__identificacion", "concepto")


@admin.register(HistorialNota)
class HistorialNotaAdmin(admin.ModelAdmin):
    list_display = ("calificacion", "valor_anterior", "valor_nuevo", "docente", "fecha")
    list_filter = ("fecha",)
    readonly_fields = ("calificacion", "valor_anterior", "valor_nuevo", "motivo", "docente", "fecha")


@admin.register(ObservacionBoletin)
class ObservacionBoletinAdmin(admin.ModelAdmin):
    list_display = ("estudiante", "periodo", "docente", "actualizado_en")
    list_filter = ("periodo",)
