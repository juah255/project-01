/* =============================================================================
   Archivo:  99_drop_all.sql
   Propósito: BORRAR las tres bases de datos para empezar desde cero.
             Útil cuando quieres re-probar la instalación entera.
   ATENCIÓN: este script ELIMINA todos los libros y todo el historial. No
             tiene vuelta atrás (salvo restaurar un backup).
   ============================================================================= */

USE master;
GO

-- Si alguna base está OFFLINE no se puede DROP directamente, hay que ponerla
-- ONLINE primero. Y si hay conexiones abiertas, hay que cortarlas con
-- SET SINGLE_USER ... ROLLBACK IMMEDIATE antes del DROP.

-- ---------- Biblioteca_Central ----------
IF DB_ID('Biblioteca_Central') IS NOT NULL
BEGIN
    ALTER DATABASE Biblioteca_Central SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE Biblioteca_Central;
    PRINT 'Biblioteca_Central eliminada.';
END
GO

-- ---------- Biblioteca_Norte ----------
IF DB_ID('Biblioteca_Norte') IS NOT NULL
BEGIN
    -- Si quedó OFFLINE de una simulación previa, primero la activamos.
    IF (SELECT state_desc FROM sys.databases WHERE name = 'Biblioteca_Norte') = 'OFFLINE'
        ALTER DATABASE Biblioteca_Norte SET ONLINE;
    ALTER DATABASE Biblioteca_Norte SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE Biblioteca_Norte;
    PRINT 'Biblioteca_Norte eliminada.';
END
GO

-- ---------- Biblioteca_Sur ----------
IF DB_ID('Biblioteca_Sur') IS NOT NULL
BEGIN
    ALTER DATABASE Biblioteca_Sur SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE Biblioteca_Sur;
    PRINT 'Biblioteca_Sur eliminada.';
END
GO

PRINT 'Todas las bases borradas. Puedes ejecutar 01_create_databases.sql para empezar de nuevo.';
GO
