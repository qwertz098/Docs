# Copias de seguridad

Una copia de seguridad es una **carpeta legible** que se abre sin Docs:

```
2026-12-11_023000_full/
├─ index.html          search, tags, years – open it in a browser
├─ index.csv           one row per document
├─ docs.json           all metadata (for restoring and importing elsewhere)
├─ files/<space>/<year>/<date>_<title>.pdf   the originals, bit for bit
├─ database/           copy of the database (SQLite only)
├─ checksums.sha256    checksums: sha256sum -c checksums.sha256
└─ SPEC.md, README.txt
```

Todo está en [Administración › Copias de seguridad](/admin/backup) (administradores).

## Copias de seguridad programadas

- **Ritmo:** a diario, semanalmente o mensualmente a una hora. Las ejecuciones perdidas mientras Docs estaba apagado se hacen en el siguiente arranque.
- **Completa o diferencial:** con la completa, cada copia contiene todos los archivos. La diferencial hace una copia completa cada semana o cada mes y, entre medias, solo lo añadido (`..._diff`, que apunta a la copia completa que tiene al lado).
- **Rotación:** se conservan las N copias completas más recientes con sus diferenciales; las más antiguas se eliminan. Las copias hechas a mano nunca se eliminan.

## Destino

- **Carpeta de copias:** su propio volumen en Compose (`DOCS_BACKUP_PATH`), mejor en otro disco o en una carpeta compartida del NAS.
- **WebDAV:** Nextcloud, ownCloud, la mayoría de los NAS: la dirección de la carpeta, usuario y contraseña.
- **rclone:** OneDrive, SharePoint (Microsoft 365), S3, SFTP y muchos más. Configúralo con `docker compose exec docs rclone config` e introduce después `remote:folder`. Para la nube de otros proveedores usa un remote **crypt**: los archivos se cifran antes de salir de casa.
- «Comprobar destino» prueba que se puede acceder al destino y escribir en él.

## Integridad de los datos

Antes de cada copia de seguridad, Docs vuelve a leer cada original y lo compara con la suma de comprobación guardada desde que se almacenó; también se comprueban la cadena del registro de auditoría y las copias más recientes. Opcionalmente, esto también se ejecuta con su propio ritmo.

- Si la comprobación encuentra algo, la copia se hace igualmente (se guarda todo lo que está intacto y los archivos dañados se listan en `docs.json`), pero **las copias anteriores no se eliminan** hasta que todo vuelva a estar bien.
- Los hallazgos y las copias fallidas llegan a los administradores por sus [canales de recordatorio](/settings/reminders).

## Cifrado de archivos

Docs puede guardar sus archivos cifrados en el disco: originales, vistas previas, copias y cuarentena. Todo funciona como antes. En instalaciones nuevas está activado; en una existente lo activa aquí un administrador. Los archivos presentes se convierten en segundo plano y siguen siendo legibles; al desactivarlo se descifran de nuevo.

- **La clave** es `files.key` en la carpeta de datos, o `DOCS_FILES_KEY` en `.env`. **Guarda una copia en otro lugar: sin ella los archivos se pierden.** Las copias de seguridad no la necesitan.
- **Sin cifrar:** los textos, los títulos y el índice de búsqueda en la base de datos, las copias de seguridad, la carpeta de exportación y los archivos que esperan en carpetas vigiladas.
- **Protege** la carpeta de archivos en un NAS u otro disco, y sus copias, mientras la clave no esté al lado. Contra el robo del equipo solo protege un disco cifrado.
- **Sin Docs**, el script `tools/docs-decrypt.py` lee los archivos con la clave.

## Carpeta de exportación

![La carpeta de exportación en Administración › Copia de seguridad](/help/export-folder.png)

Además de las copias de seguridad, Docs puede mantener al día por sí mismo una **carpeta de exportación** (Administración › Copias de seguridad › Carpeta de exportación): los originales bit a bit (de cada documento su versión más reciente: un formulario rellenado, tal como se rellenó), nombrados según un patrón como `{space}/{year}/{date}_{title}`, un `index.html` para buscarlos sin conexión en cualquier navegador, `index.csv` y `docs.json`. Si quieres, copias en `archive/`: los documentos con páginas giradas tal como se muestran, o un **PDF con búsqueda** de cada documento, girado como se muestra y con una capa de texto invisible en las páginas escaneadas (las imágenes de las páginas quedan como están). Se ejecuta cada pocos minutos cuando algo ha cambiado y solo escribe lo que ha cambiado; los documentos movidos a la papelera o unidos a otro salen de ella, y los archivos que pongas tú allí se quedan (salvo `index.html`, `index.csv` y `docs.json`, que escribe Docs). Contiene los documentos de todos los espacios: compártela solo con personas que puedan verlo todo. No es una copia de seguridad: sin papelera, sin versiones anteriores, sin restauración. La carpeta la fija quien gestiona Docs (`DOCS_EXPORT_DIR`, en Compose `./export`).

## Restaurar

- **En la app:** «Restaurar» junto a un conjunto recupera todos los documentos que faltan aquí, con los mismos ids, etiquetas, texto y estado de papelera. No se sobrescribe ni se elimina nada. Lo que una instalación recién iniciada ya tiene (etiquetas, tipos de documento y tipos de objeto integrados, el primer administrador) se asocia por su nombre en lugar de duplicarse; las filas que no se pueden restaurar se enumeran después de la restauración.
- **Volver por completo a un estado** (sustituirlo todo): detén Docs, vacía el volumen de datos y ejecuta `docker compose run --rm docs python -m app.backup restore /backups/<set>`. Con SQLite se usa la copia de la base de datos; con PostgreSQL todo se reconstruye a partir de `docs.json`. Para un conjunto diferencial, indica el conjunto diferencial; su conjunto completo debe estar al lado.
- **En otro sitio:** `docs.json` y `SPEC.md` describen todo lo que otro programa (o una IA) necesita para hacerse cargo de los documentos.

## Qué más contiene un conjunto

Además de los documentos, un conjunto contiene lo que Docs aprendió ([Ajustes › Aprendido](/settings/learned): palabras de sugerencia por espacio, destinatarios de la bandeja común, categorías de coste de los objetos) y las listas de correo entrante; tras una restauración, las sugerencias y la bandeja común funcionan como antes. Los inicios de sesión, las claves de agente y de dispositivo, los enlaces de entrega, los calendarios suscritos y las direcciones de correo secretas nunca se restauran como válidos: todos vuelven a iniciar sesión y crean enlaces nuevos. El conjunto está completo también sin la copia de la base de datos (PostgreSQL): cada tabla está en `data/` y las personas inician sesión con su contraseña. Las contraseñas guardadas de buzones, orígenes e IA siguen cifradas con la clave de la instalación, que no está en el conjunto: guárdela aparte; sin ella hay que volver a introducirlas. Los documentos abiertos con contraseña vuelven con su copia desbloqueada (sin contraseña); las contraseñas de PDF recordadas están en el conjunto solo cifradas y, tras restaurar en otra máquina, solo funcionan con la misma clave de instalación. Las páginas web y los archivos de Office vuelven con el PDF que la conversión hizo de ellos; tras una restauración no hace falta la conversión.

## Contratos y cuentas retirados

Los contratos y las cuentas han salido de Docs (corresponden al ERP). En el primer arranque tras esa actualización, Docs escribió todos los contratos, valores, cuentas, apuntes, vínculos de pago y ficheros de transferencia en `removed-contracts-accounts-<fecha>.json` en su carpeta de datos y los quitó de la base de datos; los ficheros de extractos siguieron siendo documentos. Cada copia de seguridad creada desde entonces lleva ese fichero en `removed/`, para que MiniERP u otro programa pueda hacerse cargo de los datos. Una restauración vuelve a poner el fichero en la carpeta de datos, para que las copias siguientes lo sigan llevando; una copia anterior a la actualización no importa sus contratos y cuentas, sino que escribe sus filas en un fichero así y lo indica.

## Actualizaciones

Antes de que una actualización cambie la base de datos, Docs crea por sí mismo una copia de seguridad (`…_before-update-<de>-to-<a>`); una instalación nueva y vacía no la necesita. Si esa copia falla – disco lleno, una carpeta en la que Docs no puede escribir –, Docs no arranca y explica el motivo en su registro; un administrador libera espacio o repara la carpeta (o, solo con una copia propia, arranca una vez con `DOCS_SKIP_PRE_MIGRATION_BACKUP=1`). Esta página muestra la última actualización y su copia. Los nombres antiguos de ajustes en `.env` siguen valiendo con un aviso en el registro. Tras una actualización, cada persona ve una vez las **Novedades**.
