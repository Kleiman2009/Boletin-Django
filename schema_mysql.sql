-- Script SQL de referencia para crear la base de datos en MySQL / phpMyAdmin / Workbench.
-- NOTA: Las tablas reales las crea Django automáticamente con `python manage.py migrate`.
-- Este archivo sirve para crear el esquema vacío con UTF-8 completo (tildes y ñ).

CREATE DATABASE IF NOT EXISTS sistema_boletin
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE sistema_boletin;

-- Después de ejecutar este CREATE DATABASE, corre en tu terminal:
--   python manage.py makemigrations
--   python manage.py migrate
--
-- Django generará estas tablas principales en MySQL (entre otras de auth/admin):
--   * academico_grado          (id, nombre, descripcion, activo)
--   * academico_materia        (id, nombre, codigo, intensidad_horaria, grado_id)
--   * academico_estudiante     (id, nombres, apellidos, identificacion, grupo, activo, grado_id)
--   * academico_calificacion   (id, estudiante_id, materia_id, periodo, concepto, valor, ...)
--   * academico_historialnota  (id, calificacion_id, valor_anterior, valor_nuevo, docente_id, ...)
--   * academico_observacionboletin (id, estudiante_id, periodo, texto, docente_id, ...)
--
-- Ejemplo de consulta SQL útil que puedes probar en MySQL Workbench:
-- SELECT e.identificacion, CONCAT(e.nombres, ' ', e.apellidos) AS estudiante,
--        g.nombre AS grado, m.nombre AS materia,
--        ROUND(AVG(c.valor), 2) AS promedio
-- FROM academico_calificacion c
-- INNER JOIN academico_estudiante e ON e.id = c.estudiante_id
-- INNER JOIN academico_grado g ON g.id = e.grado_id
-- INNER JOIN academico_materia m ON m.id = c.materia_id
-- GROUP BY e.id, m.id
-- ORDER BY g.nombre, estudiante, m.nombre;
