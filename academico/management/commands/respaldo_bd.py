"""Genera una copia de seguridad (JSON) de todos los datos académicos (Req. #85)."""
from datetime import datetime
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Crea un respaldo JSON de las tablas de la app academico en la carpeta backups/."

    def handle(self, *args, **options):
        settings.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archivo = settings.BACKUP_DIR / f"respaldo_academico_{timestamp}.json"
        with open(archivo, "w", encoding="utf-8") as f:
            call_command("dumpdata", "academico", indent=2, stdout=f)
        self.stdout.write(self.style.SUCCESS(f"Respaldo creado en: {archivo}"))
