/* =============================================================================
   Archivo:  07_seed_sur.sql
   Propósito: Cargar 5 libros de ejemplo en Biblioteca_Sur.
   Datos importantes:
     - 978-84-001 Don Quijote aparece en las 3 bibliotecas. Aquí queda LIBRE,
       igual que en Central, pero RESERVADO en Norte. Eso permite mostrar:
       "el libro está en 3 ubicaciones, en 2 está disponible y en 1 reservado".
     - 978-84-002 La Colmena coincide con Central.
     - 978-84-006 Ficciones es exclusivo de Sur.
   ============================================================================= */

USE Biblioteca_Sur;
GO

-- Limpieza previa (no usamos RESEED — ver explicación en 05_seed_central.sql).
DELETE FROM dbo.historial_estados;
DELETE FROM dbo.libros;
GO

INSERT INTO dbo.libros (isbn, titulo, autor, estado) VALUES
    ('978-84-001', 'Don Quijote de la Mancha',   'Miguel de Cervantes',    'LIBRE'),
    ('978-84-002', 'La Colmena',                 'Camilo José Cela',       'LIBRE'),
    ('978-84-006', 'Ficciones',                  'Jorge Luis Borges',      'RESERVADO'),
    ('978-84-007', 'Pedro Páramo',               'Juan Rulfo',             'LIBRE'),
    ('978-84-008', 'La Casa de los Espíritus',   'Isabel Allende',         'LIBRE');
GO

SELECT id, isbn, titulo, estado FROM dbo.libros ORDER BY id;
GO
