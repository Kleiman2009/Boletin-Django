# Sistema de Gestión Académica y Boletín Digital (Django + MySQL)

Aplicación web construida en **Python / Django** con conexión a **MySQL** (usando `PyMySQL`) y opción de cambiar a **SQLite** con una sola variable en `.env`, tal como se detalla en los requerimientos del proyecto (**Grupo 1**).

## 1. Requisitos previos
- Python 3.10 o superior
- MySQL (por ejemplo **XAMPP**, **Laragon** o **MySQL Workbench**) encendido en el puerto `3306`

## 2. Instalación paso a paso

```bash
# 1. Crear entorno virtual
python -m venv venv

# 2. Activar entorno virtual
# En Windows (PowerShell o CMD):
venv\Scripts\activate
# En Mac / Linux:
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Copiar archivo de variables de entorno
# En Windows:
copy .env.example .env
# En Mac / Linux:
cp .env.example .env
```

## 3. Configurar la base de datos (MySQL o SQLite)

### Opción A: MySQL (por defecto)
1. Abre **phpMyAdmin** o **MySQL Workbench** y ejecuta el archivo `schema_mysql.sql` (solo crea la base de datos vacía `sistema_boletin`).
2. Revisa tu archivo `.env` y coloca tu usuario y contraseña de MySQL (`DB_USER`, `DB_PASSWORD`).
3. Ejecuta las migraciones de Django (Django creará todas las tablas automáticamente en MySQL):

```bash
python manage.py makemigrations
python manage.py migrate
```

### Opción B: SQLite (si el profesor te pide usar SQLite como dice el PDF)
Simplemente cambia `USE_MYSQL=False` en tu archivo `.env` y corre `python manage.py makemigrations` y `python manage.py migrate`.

## 4. Cargar datos de demostración y ejecutar

```bash
# Carga 2 grados (10° y 11°), materias, 8 estudiantes, notas de ejemplo y el usuario docente
python manage.py cargar_datos_demo

# Inicia el servidor local
python manage.py runserver
```

Abre en tu navegador: `http://127.0.0.1:8000`
- **Usuario:** `docente`
- **Contraseña:** `docente123`
- **Panel Admin de Django:** `http://127.0.0.1:8000/admin/`

## 5. Copia de seguridad (Req. #85)
```bash
python manage.py respaldo_bd
```
Esto genera un archivo JSON con todos tus datos dentro de la carpeta `backups/`.

## 6. Cómo entender la estructura de Django en 1 minuto
- `academico/models.py` → Tus **tablas SQL** (`CREATE TABLE`). Cada clase es una tabla y `ForeignKey` es una llave foránea.
- `academico/views.py` → La **lógica del servidor** (consultas ORM, validaciones, promedios y cálculos).
- `academico/urls.py` → Las **rutas** (ej. `/estudiantes/`, `/calificaciones/`).
- `academico/templates/academico/` → Las **pantallas HTML** con Tailwind CSS y Chart.js.
- `academico/pdf_utils.py` → Genera el **boletín en PDF** con ReportLab.

## 7. Flujo sugerido de Git y GitHub (Reqs. #113 - #118)
```bash
git init
git add .
git commit -m "Versión inicial del sistema de gestión académica y boletín digital"
git branch -M main
git remote add origin <URL_DE_TU_REPO_EN_GITHUB>
git push -u origin main

# Para trabajar en ramas por módulo:
git checkout -b feature/estudiantes
git checkout -b feature/calificaciones
git checkout -b feature/boletines
```
