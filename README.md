# Modernistmo

Antología archivística de material de arquitectura panameña.

Cada pieza del archivo tiene una ficha: un archivo de texto en la carpeta
[`items`](items), con su número como nombre (`0001.md`, `0002.md`…).
El sitio (`index.html`) y las descargas (`catalogo.csv`, `catalogo.json`)
se arman solos a partir de esas fichas.

## Agregar una ficha

El formulario de **Nueva ficha** no está en el sitio público. Hay dos formas:

1. **Desde la página de Claude del archivo:** llena el formulario, pulsa
   **Crear en GitHub** y luego el botón verde **Commit changes**.
2. **Desde el chat con Claude:** pásale los datos de la pieza (y sus fotos, si las
   hay) y Claude sube la ficha a `items/` y las imágenes a `imagenes/`.

En uno o dos minutos el sitio se actualiza solo.

## Corregir una ficha

Abre la ficha en el sitio y pulsa **Corregir esta ficha en GitHub**.
Cambia el texto entre comillas y pulsa **Commit changes**.

## Imágenes

En el campo `imagenes` de una ficha, separadas por comas:

- `commons:Nombre del archivo.jpg` para una imagen de Wikimedia Commons
- `ia:identificador` para un documento de Internet Archive
- una dirección que empiece con `https://`
- `imagenes/0001.jpg` para una imagen subida a la carpeta [`imagenes`](imagenes) de este repositorio

## Licencia

Las obras de Héctor Ayarza en este archivo se publican bajo licencia
[CC BY-NC 4.0](LICENSE). Las piezas de otros autores llevan sus propios derechos,
indicados en cada ficha.

## Cómo está hecho

- `items/` las fichas (lo único que se edita a mano)
- `scripts/build.py` arma el sitio; no necesita nada aparte de Python 3
- `scripts/estilo.css` y `scripts/sitio.js` el aspecto y los filtros del sitio
- `.github/workflows/construir.yml` vuelve a armar el sitio cada vez que cambia una ficha

Sigue la guía *Small Archives*: texto simple, sin base de datos, fácil de copiar completo.
