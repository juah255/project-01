/* =============================================================================
   Archivo:  05_seed_central.sql
   Propósito: Cargar 5 libros de ejemplo en Biblioteca_Central.
   Datos:    Algunos libros se repiten en otras bibliotecas (por ejemplo
             Don Quijote ISBN 978-84-001 aparece en las TRES bases). Eso es
             intencional: el cruzamiento por ISBN solo tiene sentido cuando
             hay coincidencias entre ubicaciones.
   Idempotente: borra primero los registros previos para que se pueda
             re-ejecutar sin duplicar filas.
   ============================================================================= */

USE Biblioteca_Central;
GO

-- Limpieza previa para que el seed sea repetible.
-- Primero borramos historial (tiene FK a libros), luego libros.
-- Nota: NO usamos DBCC CHECKIDENT/RESEED porque tiene un comportamiento
-- diferente cuando la tabla nunca ha tenido inserts (primer run) versus
-- cuando ya tuvo inserts (re-runs). Para reiniciar IDs limpios, ejecuta
-- antes sql\99_drop_all.sql y luego 01..07 en orden.
DELETE FROM dbo.historial_estados;
DELETE FROM dbo.libros;
GO

-- ---------------------------------------------------------------------------
-- Insertamos los 5 libros de Biblioteca Central.
-- ---------------------------------------------------------------------------
INSERT INTO dbo.libros (isbn, titulo, autor, estado) VALUES
    ('978-84-001', 'Don Quijote de la Mancha',   'Miguel de Cervantes',    'LIBRE'),
    ('978-84-002', 'La Colmena',                 'Camilo José Cela',       'RESERVADO'),
    ('978-84-003', 'Rayuela',                    'Julio Cortázar',         'LIBRE'),
    ('978-84-004', 'Cien Años de Soledad',       'Gabriel García Márquez', 'LIBRE'),
    ('978-84-007', 'Pedro Páramo',               'Juan Rulfo',             'LIBRE');
GO

-- Verificación: deben mostrarse 5 filas.
SELECT id, isbn, titulo, estado FROM dbo.libros ORDER BY id;
GO
