/* =============================================================================
   Archivo:  03_schema_norte.sql
   Propósito: Crear las tablas 'libros' e 'historial_estados' dentro de
             Biblioteca_Norte. El esquema es IDÉNTICO al de las otras dos
             bibliotecas — esto es importante para que el script de
             cruzamiento pueda ejecutar la misma consulta en las tres.
   ============================================================================= */

USE Biblioteca_Norte;
GO

IF OBJECT_ID('dbo.libros', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.libros (
        id              INT           IDENTITY(1,1) PRIMARY KEY,
        isbn            NVARCHAR(20)  NOT NULL,
        titulo          NVARCHAR(200) NOT NULL,
        autor           NVARCHAR(150) NULL,
        estado          NVARCHAR(10)  NOT NULL
                        CONSTRAINT CK_libros_estado_norte
                        CHECK (estado IN ('LIBRE','RESERVADO')),
        fecha_registro  DATETIME2     NOT NULL DEFAULT SYSDATETIME()
    );
    PRINT 'Tabla dbo.libros creada en Biblioteca_Norte.';
END
ELSE
    PRINT 'Tabla dbo.libros ya existe — se omite.';
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_libros_isbn' AND object_id = OBJECT_ID('dbo.libros'))
    CREATE INDEX IX_libros_isbn ON dbo.libros(isbn);
GO

IF OBJECT_ID('dbo.historial_estados', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.historial_estados (
        id              INT           IDENTITY(1,1) PRIMARY KEY,
        libro_id        INT           NOT NULL,
        estado_anterior NVARCHAR(10)  NOT NULL,
        estado_nuevo    NVARCHAR(10)  NOT NULL,
        fecha_cambio    DATETIME2     NOT NULL DEFAULT SYSDATETIME(),
        CONSTRAINT FK_hist_libro_norte
            FOREIGN KEY (libro_id) REFERENCES dbo.libros(id)
    );
    PRINT 'Tabla dbo.historial_estados creada en Biblioteca_Norte.';
END
ELSE
    PRINT 'Tabla dbo.historial_estados ya existe — se omite.';
GO

SELECT TABLE_NAME, TABLE_TYPE
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;
GO
