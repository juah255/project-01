/* =============================================================================
   Archivo:  06_seed_norte.sql
   Propósito: Cargar 5 libros de ejemplo en Biblioteca_Norte.
   Datos importantes:
     - 978-84-001 Don Quijote aparece también en Central y Sur (cruzamiento).
       Aquí queda RESERVADO para mostrar el caso de "ejemplar no disponible".
     - 978-84-004 Cien Años se repite con Central.
     - 978-84-007 Pedro Páramo se repite con Central y Sur.
   ============================================================================= */

USE Biblioteca_Norte;
GO

-- Limpieza previa (no usamos RESEED — ver explicación en 05_seed_central.sql).
DELETE FROM dbo.historial_estados;
DELETE FROM dbo.libros;
GO

INSERT INTO dbo.libros (isbn, titulo, autor, estado) VALUES
    ('978-84-001', 'Don Quijote de la Mancha',   'Miguel de Cervantes',    'RESERVADO'),
    ('978-84-004', 'Cien Años de Soledad',       'Gabriel García Márquez', 'LIBRE'),
    ('978-84-005', 'El Túnel',                   'Ernesto Sábato',         'LIBRE'),
    ('978-84-007', 'Pedro Páramo',               'Juan Rulfo',             'LIBRE'),
    ('978-84-008', 'La Casa de los Espíritus',   'Isabel Allende',         'RESERVADO');
GO

SELECT id, isbn, titulo, estado FROM dbo.libros ORDER BY id;
GO
