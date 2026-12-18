"""
Modelos (tablas en SQL) del Sistema de Gestión Académica.

Piensa en cada `class` aquí como una tabla en MySQL:
- Cada atributo (CharField, DecimalField, etc.) es una columna.
- ForeignKey es una llave foránea (FK) que relaciona dos tablas.
"""
from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Avg


PERIODOS_CHOICES = [
    ("1", "Periodo 1"),
    ("2", "Periodo 2"),
    ("3", "Periodo 3"),
    ("4", "Periodo 4"),
]


class Grado(models.Model):
    """Representa un grado académico. La v1 permite únicamente 2 grados."""
    nombre = models.CharField("Nombre del grado", max_length=60, unique=True)
    descripcion = models.CharField("Descripción", max_length=200, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Grado"
        verbose_name_plural = "Grados"
        ordering = ["nombre"]

    def clean(self):
        # Regla de la primera versión: máximo 2 grados académicos registrados.
        if not self.pk and Grado.objects.count() >= 2:
            raise ValidationError(
                "La primera versión del sistema permite únicamente 2 grados académicos."
            )

    def __str__(self):
        return self.nombre


class Materia(models.Model):
    """Asignatura asignada a uno de los dos grados."""
    nombre = models.CharField("Nombre de la materia", max_length=100)
    codigo = models.CharField("Código", max_length=20, blank=True)
    intensidad_horaria = models.PositiveSmallIntegerField("Horas semanales", default=2)
    grado = models.ForeignKey(
        Grado,
        on_delete=models.CASCADE,
        related_name="materias",
        verbose_name="Grado",
    )

    class Meta:
        verbose_name = "Materia"
        verbose_name_plural = "Materias"
        ordering = ["grado__nombre", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["nombre", "grado"],
                name="unica_materia_por_grado",
            )
        ]

    def __str__(self):
        return f"{self.nombre} ({self.grado.nombre})"


class Estudiante(models.Model):
    """Estudiante matriculado en un grado y grupo."""
    nombres = models.CharField("Nombres", max_length=100)
    apellidos = models.CharField("Apellidos", max_length=100)
    identificacion = models.CharField("N.º de identificación", max_length=30, unique=True)
    grado = models.ForeignKey(
        Grado,
        on_delete=models.PROTECT,
        related_name="estudiantes",
        verbose_name="Grado",
    )
    grupo = models.CharField("Grupo", max_length=10, default="A")
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Estudiante"
        verbose_name_plural = "Estudiantes"
        ordering = ["grado__nombre", "grupo", "apellidos", "nombres"]

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}".strip()

    def promedio_materia(self, materia, periodo=None):
        qs = self.calificaciones.filter(materia=materia)
        if periodo:
            qs = qs.filter(periodo=periodo)
        resultado = qs.aggregate(prom=Avg("valor"))["prom"]
        return round(Decimal(resultado), 2) if resultado is not None else None

    def promedio_general(self, periodo=None):
        materias = self.grado.materias.all()
        promedios = []
        for m in materias:
            p = self.promedio_materia(m, periodo=periodo)
            if p is not None:
                promedios.append(p)
        if not promedios:
            return None
        return round(sum(promedios) / Decimal(len(promedios)), 2)

    def estado_academico(self, periodo=None):
        prom = self.promedio_general(periodo=periodo)
        if prom is None:
            return "Sin notas"
        return "Aprobado" if prom >= Decimal(str(settings.NOTA_APROBACION)) else "Reprobado"

    def __str__(self):
        return f"{self.nombre_completo} ({self.grado.nombre} - {self.grupo})"


class Calificacion(models.Model):
    """Nota individual de un estudiante en una materia y periodo."""
    estudiante = models.ForeignKey(
        Estudiante,
        on_delete=models.CASCADE,
        related_name="calificaciones",
        verbose_name="Estudiante",
    )
    materia = models.ForeignKey(
        Materia,
        on_delete=models.CASCADE,
        related_name="calificaciones",
        verbose_name="Materia",
    )
    periodo = models.CharField("Periodo", max_length=1, choices=PERIODOS_CHOICES, default="1")
    concepto = models.CharField("Descripción / Concepto", max_length=120)
    valor = models.DecimalField(
        "Calificación",
        max_digits=3,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal(str(settings.NOTA_MINIMA))),
            MaxValueValidator(Decimal(str(settings.NOTA_MAXIMA))),
        ],
    )
    docente = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notas_registradas",
        verbose_name="Docente",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Calificación"
        verbose_name_plural = "Calificaciones"
        ordering = ["periodo", "materia__nombre", "creado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["estudiante", "materia", "periodo", "concepto"],
                name="evitar_nota_duplicada",
            )
        ]

    def clean(self):
        if self.estudiante_id and self.materia_id:
            if self.estudiante.grado_id != self.materia.grado_id:
                raise ValidationError(
                    "La materia seleccionada no pertenece al grado del estudiante."
                )

    def __str__(self):
        return f"{self.estudiante.nombre_completo} - {self.materia.nombre} P{self.periodo}: {self.valor}"


class HistorialNota(models.Model):
    """Auditoría automática de cada cambio realizado sobre una calificación (Req. #84)."""
    calificacion = models.ForeignKey(
        Calificacion,
        on_delete=models.CASCADE,
        related_name="historial",
    )
    valor_anterior = models.DecimalField("Valor anterior", max_digits=3, decimal_places=2)
    valor_nuevo = models.DecimalField("Valor nuevo", max_digits=3, decimal_places=2)
    motivo = models.CharField("Motivo del cambio", max_length=200, blank=True)
    docente = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historial de modificación"
        verbose_name_plural = "Historial de modificaciones"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.calificacion} ({self.valor_anterior} -> {self.valor_nuevo})"


class ObservacionBoletin(models.Model):
    """Observación académica del docente para el boletín de un estudiante en un periodo."""
    estudiante = models.ForeignKey(
        Estudiante,
        on_delete=models.CASCADE,
        related_name="observaciones",
    )
    periodo = models.CharField("Periodo", max_length=1, choices=PERIODOS_CHOICES, default="1")
    texto = models.TextField("Observaciones académicas", blank=True)
    docente = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Observación de boletín"
        verbose_name_plural = "Observaciones de boletines"
        constraints = [
            models.UniqueConstraint(
                fields=["estudiante", "periodo"],
                name="unica_observacion_por_periodo",
            )
        ]

    def __str__(self):
        return f"Obs. {self.estudiante.nombre_completo} - P{self.periodo}"
