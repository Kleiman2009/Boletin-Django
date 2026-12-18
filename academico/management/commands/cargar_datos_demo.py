"""Carga datos de ejemplo (2 grados, materias, estudiantes y notas) para probar todo rápido."""
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from academico.models import Grado, Materia, Estudiante, Calificacion


class Command(BaseCommand):
    help = "Carga datos de demostración (2 grados, materias, estudiantes y notas)."

    def handle(self, *args, **options):
        docente, _ = User.objects.get_or_create(
            username="docente",
            defaults={"first_name": "Docente", "last_name": "Principal", "is_staff": True, "is_superuser": True},
        )
        if not docente.has_usable_password():
            docente.set_password("docente123")
            docente.save()
        else:
            docente.set_password("docente123")
            docente.save()

        g1, _ = Grado.objects.get_or_create(nombre="Décimo (10°)", defaults={"descripcion": "Grado 10"})
        g2, _ = Grado.objects.get_or_create(nombre="Undécimo (11°)", defaults={"descripcion": "Grado 11"})

        materias_10 = ["Matemáticas", "Lengua Castellana", "Inglés", "Programación"]
        materias_11 = ["Cálculo", "Lengua Castellana", "Inglés", "Bases de Datos"]

        objs_m10 = [Materia.objects.get_or_create(nombre=n, grado=g1, defaults={"codigo": f"10-{i+1}", "intensidad_horaria": 4})[0] for i, n in enumerate(materias_10)]
        objs_m11 = [Materia.objects.get_or_create(nombre=n, grado=g2, defaults={"codigo": f"11-{i+1}", "intensidad_horaria": 4})[0] for i, n in enumerate(materias_11)]

        estudiantes_data = [
            ("1001001", "Laura", "Gómez", g1, "A"),
            ("1001002", "Carlos", "Martínez", g1, "A"),
            ("1001003", "Sofía", "Ríos", g1, "B"),
            ("1001004", "Mateo", "Valencia", g1, "B"),
            ("1101001", "Valentina", "Salazar", g2, "A"),
            ("1101002", "Juan", "Pérez", g2, "A"),
            ("1101003", "Camila", "Herrera", g2, "B"),
            ("1101004", "Andrés", "Lozano", g2, "B"),
        ]

        notas_demo = {
            "1001001": [Decimal("4.6"), Decimal("4.4"), Decimal("4.8"), Decimal("4.9")],
            "1001002": [Decimal("2.5"), Decimal("3.1"), Decimal("2.8"), Decimal("3.0")],
            "1001003": [Decimal("3.8"), Decimal("4.1"), Decimal("3.9"), Decimal("4.2")],
            "1001004": [Decimal("2.2"), Decimal("2.9"), Decimal("2.7"), Decimal("2.4")],
            "1101001": [Decimal("4.9"), Decimal("4.7"), Decimal("4.8"), Decimal("5.0")],
            "1101002": [Decimal("3.2"), Decimal("3.5"), Decimal("3.0"), Decimal("3.4")],
            "1101003": [Decimal("2.6"), Decimal("3.0"), Decimal("2.4"), Decimal("2.8")],
            "1101004": [Decimal("4.0"), Decimal("4.2"), Decimal("3.9"), Decimal("4.3")],
        }

        for ident, nom, ape, grado, grupo in estudiantes_data:
            est, _ = Estudiante.objects.get_or_create(
                identificacion=ident,
                defaults={"nombres": nom, "apellidos": ape, "grado": grado, "grupo": grupo},
            )
            materias = objs_m10 if grado == g1 else objs_m11
            for mat, val in zip(materias, notas_demo[ident]):
                Calificacion.objects.get_or_create(
                    estudiante=est,
                    materia=mat,
                    periodo="1",
                    concepto="Taller 1",
                    defaults={"valor": val, "docente": docente},
                )
                Calificacion.objects.get_or_create(
                    estudiante=est,
                    materia=mat,
                    periodo="1",
                    concepto="Evaluación 1",
                    defaults={"valor": min(Decimal("5.0"), val + Decimal("0.1")), "docente": docente},
                )

        self.stdout.write(self.style.SUCCESS("¡Datos de demostración cargados!"))
        self.stdout.write("Usuario docente: docente | Contraseña: docente123")
