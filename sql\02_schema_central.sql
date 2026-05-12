/* =============================================================================
   Archivo:  02_schema_central.sql
   Propósito: Crear las tablas 'libros' e 'historial_estados' dentro de
             Biblioteca_Central.
   Idempotente: usa IF OBJECT_ID IS NULL antes de cada CREATE.
   ============================================================================= */

USE Biblioteca_Central;
GO

-- ---------------------------------------------------------------------------
-- Tabla principal: catálogo de libros de esta biblioteca.
-- ---------------------------------------------------------------------------
IF OBJECT_ID('dbo.libros', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.libros (
        id              INT           IDENTITY(1,1) PRIMARY KEY,  -- ID local autonumérico
        isbn            NVARCHAR(20)  NOT NULL,                   -- Código ISBN del libro
        titulo          NVARCHAR(200) NOT NULL,                   -- Título del libro
        autor           NVARCHAR(150) NULL,                       -- Autor (puede ser desconocido)
        estado          NVARCHAR(10)  NOT NULL                    -- Estado actual
                        CONSTRAINT CK_libros_estado_central
                        CHECK (estado IN ('LIBRE','RESERVADO')),
        fecha_registro  DATETIME2     NOT NULL
                        DEFAULT SYSDATETIME()                     -- Cuándo se ingresó el libro
    );
    PRINT 'Tabla dbo.libros creada en Biblioteca_Central.';
END
ELSE
    PRINT 'Tabla dbo.libros ya existe — se omite.';
GO

-- Índice no único sobre ISBN: acelera la búsqueda por ISBN, que es la
-- consulta más frecuente del sistema de cruzamiento.
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_libros_isbn' AND object_id = OBJECT_ID('dbo.libros'))
    CREATE INDEX IX_libros_isbn ON dbo.libros(isbn);
GO

-- ---------------------------------------------------------------------------
-- Tabla de auditoría: registra cada cambio de estado de un libro.
-- ---------------------------------------------------------------------------
IF OBJECT_ID('dbo.historial_estados', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.historial_estados (
        id              INT           IDENTITY(1,1) PRIMARY KEY,
        libro_id        INT           NOT NULL,                   -- FK al libro afectado
        estado_anterior NVARCHAR(10)  NOT NULL,                   -- Estado antes del cambio
        estado_nuevo    NVARCHAR(10)  NOT NULL,                   -- Estado después del cambio
        fecha_cambio    DATETIME2     NOT NULL
                        DEFAULT SYSDATETIME(),                    -- Momento exacto del cambio
        CONSTRAINT FK_hist_libro_central
            FOREIGN KEY (libro_id) REFERENCES dbo.libros(id)
    );
    PRINT 'Tabla dbo.historial_estados creada en Biblioteca_Central.';
END
ELSE
    PRINT 'Tabla dbo.historial_estados ya existe — se omite.';
GO

-- Verificación final
SELECT TABLE_NAME, TABLE_TYPE
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;
GO
