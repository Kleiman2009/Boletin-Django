from django.urls import path
from . import views

app_name = "academico"

urlpatterns = [
    # Acceso docente
    path("login/", views.docente_login, name="login"),
    path("logout/", views.docente_logout, name="logout"),

    # Dashboard y análisis académico
    path("", views.dashboard, name="dashboard"),

    # Estudiantes
    path("estudiantes/", views.estudiantes_list, name="estudiantes_list"),
    path("estudiantes/nuevo/", views.estudiante_create, name="estudiante_create"),
    path("estudiantes/<int:pk>/editar/", views.estudiante_edit, name="estudiante_edit"),
    path("estudiantes/<int:pk>/historial/", views.estudiante_historial, name="estudiante_historial"),

    # Grados (máx. 2 en v1)
    path("grados/", views.grados_list, name="grados_list"),

    # Materias
    path("materias/", views.materias_list, name="materias_list"),
    path("materias/nueva/", views.materia_create, name="materia_create"),
    path("materias/<int:pk>/editar/", views.materia_edit, name="materia_edit"),

    # Calificaciones
    path("calificaciones/", views.calificaciones_view, name="calificaciones"),
    path("calificaciones/<int:pk>/editar/", views.nota_editar, name="nota_editar"),

    # Boletines digitales y PDF
    path("boletines/", views.boletines_list, name="boletines_list"),
    path("boletines/<int:pk>/", views.boletin_detalle, name="boletin_detalle"),
    path("boletines/<int:pk>/pdf/", views.boletin_pdf, name="boletin_pdf"),
]
