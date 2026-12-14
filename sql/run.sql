-- SQLcl or SQL*Plus. Run from the sql directory in a fresh schema.
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
SET DEFINE OFF
SET FEEDBACK OFF
SET LINESIZE 240
SET PAGESIZE 100
@@01_tables.sql
@@02_load.sql
@@03_views.sql
@@04_queries.sql
SET FEEDBACK ON
SET DEFINE ON
