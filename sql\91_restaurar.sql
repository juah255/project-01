/* =============================================================================
   Archivo:  91_restaurar.sql
   Propósito: Volver a poner en línea la base que apagamos con 90_simular_caida.sql.
   ============================================================================= */

USE master;
GO

ALTER DATABASE Biblioteca_Norte SET ONLINE;
GO

PRINT 'Biblioteca_Norte ahora está ONLINE de nuevo.';
PRINT 'Si vuelves a ejecutar  python scripts\consultar_isbn.py 978-84-001  ya aparecerán los 3 resultados.';
GO

SELECT name AS base_de_datos, state_desc AS estado
FROM sys.databases
WHERE name LIKE 'Biblioteca_%'
ORDER BY name;
GO
