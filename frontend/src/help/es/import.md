# Importar desde Paperless-ngx y Papra

En [Administración › Importar](/admin/import) (administradores) traes documentos desde Paperless-ngx, Papra o una copia de seguridad de Docs, con etiquetas, remitentes, tipos, texto, ASN, notas y campos propios. Los archivos se conservan bit a bit y se adopta el texto existente (sin un segundo reconocimiento de texto). Lo que ya está aquí se omite, así que una segunda ejecución solo añade lo nuevo. Los documentos importados cuentan como archivados; los flujos de trabajo no se ejecutan para ellos.

Primero **Comprobar** (cuenta lo que hay) y luego **Iniciar importación**. La importación se ejecuta en segundo plano y se puede detener.

## Paperless-ngx: exportación (recomendado)

1. Exporta en Paperless: `docker compose exec webserver document_exporter ../export` (sin `--passphrase`; `--zip` también funciona).
2. En el `.env` de Docs: `PAPERLESS_IMPORT_DIR=/path/to/paperless/export`; Docs ve la carpeta en solo lectura como `/import/paperless`.
3. Importar › Paperless-ngx: exportación, elige la carpeta, Comprobar, Iniciar.

Se adoptan: título, contenido, fecha, remitente, tipo, etiquetas con su regla de asignación y su color, ASN, notas y campos personalizados. Los documentos con la etiqueta de bandeja de entrada de Paperless van a la bandeja. La papelera, solo si está marcada.

## Paperless-ngx: API

La dirección y un token de API (Paperless: perfil › API auth token). El token solo se usa para esta ejecución y no se guarda. Útil cuando Paperless se ejecuta en otra máquina.

## Papra: carpeta de datos

Papra no tiene exportación propia; Docs lee directamente su carpeta de datos:

1. En el `.env` de Docs: `PAPRA_IMPORT_DIR=/path/to/papra/app-data` (la carpeta con `db/` y `documents/`).
2. Importar › Papra: carpeta de datos, Comprobar, Iniciar.

Los archivos que Papra guarda cifrados solo llegan a través de la API.

## Papra: API

La dirección y una clave de API con los permisos `organizations:read`, `documents:read` y `tags:read` (Papra: ajustes › claves de API). Se adoptan todas las organizaciones de la cuenta.

## Copia de seguridad de Docs

Un conjunto de copia de seguridad en `/import` o en la carpeta de copias, para pasar de una instalación a otra o para unir dos.
