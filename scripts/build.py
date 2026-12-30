#!/usr/bin/env python3
"""Arma el sitio de Modernistmo a partir de las fichas en items/.

Lee cada items/NNNN.md y escribe, en la raíz del repositorio:
  index.html     el catálogo completo (una sola página)
  catalogo.csv   el catálogo en una tabla
  catalogo.json  el catálogo en JSON

Uso: python3 scripts/build.py
No necesita nada instalado aparte de Python 3.
"""
from datetime import date
import csv
import html
import json
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REPO = "ayarzah/Modernistmo"

# Orden de los campos en cada ficha.
TEXTOS = ["titulo", "tipo", "fecha", "fecha_obra", "origen", "derechos", "autor", "papel", "obra", "lugar",
          "fuente", "enlace", "documento", "descripcion", "ubicacion", "formato", "dimensiones"]
CAMPOS = TEXTOS + ["temas", "imagenes", "pies"]
EXTRA = []
NOMBRES = {"titulo": "Título", "tipo": "Tipo", "fecha": "Fecha de la pieza", "fecha_obra": "Fecha de la obra", "origen": "Origen", "derechos": "Derechos",
           "autor": "Autor", "papel": "Papel del autor", "obra": "Obra", "lugar": "Lugar", "fuente": "Fuente",
           "enlace": "Enlace de la fuente", "documento": "Documento PDF", "descripcion": "Descripción", "ubicacion": "Ubicación física",
           "formato": "Formato", "dimensiones": "Dimensiones", "temas": "Temas", "imagenes": "Imágenes", "pies": "Pies de foto"}
# Opciones fijas del campo Origen. Solo la primera (un original en papel) lleva ubicación, formato y dimensiones.
ORIGENES = ["Digitalización de un original mío", "Creado por mí", "Editado por mí a partir de otra pieza",
            "Copia digital de fuente conocida", "Copia digital de fuente desconocida"]
# Cómo se lee el origen en el sitio público (la lista de arriba está escrita desde Héctor).
ORIGEN_VISIBLE = {"Digitalización de un original mío": "Digitalización de un original del archivo",
                  "Creado por mí": "Creado por Héctor Ayarza",
                  "Editado por mí a partir de otra pieza": "Editado por Héctor Ayarza a partir de otra pieza",
                  "Copia digital de fuente conocida": "Copia digital de fuente conocida",
                  "Copia digital de fuente desconocida": "Copia digital de fuente desconocida"}
PAPELES = ["Arquitecto", "Fotógrafo", "Dibujante", "Autor del texto", "Editor"]
SIEMPRE = ["fecha", "origen", "derechos"]
FISICOS = ["ubicacion", "formato", "dimensiones"]
# Opciones fijas del campo Derechos. Solo las de PUBLICABLES dejan ver la imagen en el sitio.
DERECHOS = ["Obra propia", "Dominio público", "Con permiso", "Licencia de la fuente", "Derechos sin aclarar, solo ficha"]
PUBLICABLES = DERECHOS[:4]

TIPOS = [("Plano", "Planos"), ("Foto", "Fotos"), ("Documento", "Documentos"),
         ("Libro", "Libros"), ("Fanzine", "Fanzines"), ("Expediente", "Expedientes")]

DIBUJOS = {
    "Foto": '<path class="h" d="M34 24h132v104H34z"/><path class="p" d="M44 34h112v76H44z"/><path d="M44 96l32-28 22 18 20-14 38 28"/>',
    "Plano": '<path class="h" d="M22 28h156v98H22z"/><path d="M28 34h144v86H28zM128 100h44M128 100v20M128 110h44"/><path d="M48 52h62v48H48zM80 52v28M48 80h20M92 80h18M80 100v-8"/>',
    "Libro": '<path class="h" d="M60 16h80v118H60z"/><path class="p" d="M60 16h12v118H60z"/><path d="M84 42h44M84 52h30"/>',
    "Documento": '<path class="h" d="M58 14h84v122H58z"/><path d="M70 34h42M70 50h60M70 60h60M70 70h60M70 80h48M70 98h60M70 108h34"/>',
    "Fanzine": '<path class="h" d="M100 34L54 22v96l46 12z"/><path class="h" d="M100 34l46-12v96l-46 12z"/><path d="M62 40l30 8M62 52l30 8M108 52l30-8v30l-30 8z"/>',
    "Expediente": '<path class="p" d="M28 30h52l8 12h84v84H28z"/><path class="h" d="M38 36h124v60H38z"/><path class="h" d="M28 54h144v72H28z"/>',
}

e = lambda s: html.escape(str(s), quote=True)


def valor(crudo):
    """Lee el valor de un campo: texto entre comillas, lista entre corchetes o texto suelto."""
    crudo = crudo.strip()
    if not crudo:
        return ""
    if crudo[0] in '"[':
        try:
            return json.loads(crudo)
        except ValueError:
            pass
    if crudo[0] == "[" and crudo[-1] == "]":
        return [x.strip().strip("\"'") for x in crudo[1:-1].split(",") if x.strip()]
    return crudo.strip("\"'")


def leer(ruta):
    texto = ruta.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?(.*)", texto, re.S)
    if not m:
        raise SystemExit(f"{ruta.name}: falta el bloque entre líneas ---")
    ficha = {k: "" for k in CAMPOS + EXTRA}
    for linea in m.group(1).split("\n"):
        if ":" in linea and not linea.startswith((" ", "#")):
            k, v = linea.split(":", 1)
            ficha[k.strip()] = valor(v)
    for k in ("temas", "imagenes", "pies"):
        v = ficha.get(k) or []
        ficha[k] = [v] if isinstance(v, str) else [str(x) for x in v]
    # Fichas antiguas: «Procedencia» pasa a «Fuente».
    if ficha.get("procedencia") and not ficha.get("fuente"):
        ficha["fuente"] = ficha["procedencia"]
    for k in TEXTOS:
        ficha[k] = str(ficha.get(k) or "").strip()
    ficha["id"] = ruta.stem
    ficha["notas"] = m.group(2).strip()
    return ficha


def anio(f, k="fecha"):
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", f.get(k) or "")
    return int(m.group(1)) if m else None


def decadas_de(f):
    """Una ficha aparece en la década de la pieza y en la de la obra."""
    return sorted({a // 10 * 10 for a in (anio(f), anio(f, "fecha_obra")) if a})


def imagen_url(ref):
    ref = ref.strip()
    if ref.startswith("commons:"):
        return "https://commons.wikimedia.org/wiki/Special:FilePath/" + ref[8:].strip().replace(" ", "_") + "?width=1200"
    if ref.startswith("ia:"):
        ident = ref[3:].strip().split("/")[0]
        return "https://archive.org/services/img/" + ident
    if ref.startswith("https://"):
        return ref
    if re.match(r"^[\w./-]+$", ref) and ".." not in ref:
        return ref  # archivo dentro del repositorio, p. ej. imagenes/0001.jpg
    return ""


def sin_tildes(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def publicable(f):
    """La imagen se muestra solo si el campo Derechos empieza con una opción publicable."""
    d = sin_tildes(f["derechos"])
    return any(d.startswith(sin_tildes(x)) for x in PUBLICABLES)


def host(url):
    m = re.match(r"https://([^/?#]+)", url)
    return m.group(1).removeprefix("www.") if m else ""


def figura(f, grande=False):
    urls = [u for u in map(imagen_url, f["imagenes"]) if u]
    if urls and not publicable(f):
        dib = DIBUJOS.get(f["tipo"], DIBUJOS["Documento"])
        texto = "Imagen sin publicar: derechos sin aclarar" if f["derechos"] else "Imagen sin publicar: faltan los derechos"
        return f'<div class="fig"><svg viewBox="0 0 200 150" aria-hidden="true">{dib}</svg><span>{texto}</span></div>'
    if urls:
        if grande:
            imgs = "".join(f'<img src="{e(u)}" alt="{e(f["titulo"])}, imagen {i + 1}" loading="lazy">' for i, u in enumerate(urls))
        else:
            imgs = f'<img src="{e(urls[0])}" alt="" loading="lazy">'
        return f'<div class="fig foto">{imgs}</div>'
    dib = DIBUJOS.get(f["tipo"], DIBUJOS["Documento"])
    return f'<div class="fig"><svg viewBox="0 0 200 150" aria-hidden="true">{dib}</svg><span>Sin imagen</span></div>'


def lector(f):
    """Lector del PDF de la ficha: pasar páginas, pantalla completa y descargar."""
    doc = f["documento"]
    if not (re.match(r"^[\w./-]+\.pdf$", doc) and ".." not in doc):
        return ""
    return (f'<section class="lector" data-pdf="{e(doc)}" aria-label="Leer el documento">'
            f'<div class="lector-hoja"><canvas aria-label="Página del documento"></canvas><p class="lector-cargando">Cargando el documento…</p></div>'
            f'<div class="lector-barra"><button type="button" class="lector-ant" aria-label="Página anterior">‹</button>'
            f'<span class="lector-pag" aria-live="polite"></span><button type="button" class="lector-sig" aria-label="Página siguiente">›</button>'
            f'<button type="button" class="lector-pantalla">Pantalla completa</button></div></section>')


def galeria(f):
    """Imágenes de la ficha en dos columnas; cada una abre el visor a pantalla completa."""
    con_lector = bool(f["documento"] and publicable(f) and lector(f))
    urls = [u for u in map(imagen_url, f["imagenes"]) if u]
    pies = f["pies"] + [""] * len(urls)
    if con_lector:
        # Con documento: el lector va arriba y las fotos (menos la portada) debajo de los datos.
        fotos = [(u, pies[i]) for i, u in enumerate(urls) if "portada" not in u.rsplit("/", 1)[-1]]
        caja = f'<div class="galeria sola">{lector(f)}</div>'
        if not fotos:
            return caja
        urls, pies = [u for u, _ in fotos], [p for _, p in fotos] + [""]
        return caja + f'<h2 class="fotos-titulo">{"Fotos" if f["tipo"] in ("Fanzine", "Libro", "Foto") else "Imágenes"}</h2>' + galeria_botones(f, urls, pies, " fotos-lector")
    if not urls or not publicable(f):
        return f'<div class="galeria sola">{figura(f, True)}</div>'
    return galeria_botones(f, urls, pies, "")


def galeria_botones(f, urls, pies, clase):
    """Botones de la galería; cada imagen abre el visor a pantalla completa."""
    botones = "".join(
        f'<figure><button type="button" class="ver" data-pie="{e(pies[i])}" aria-label="Ver imagen {i + 1} de {len(urls)} a pantalla completa">'
        f'<img src="{e(u)}" alt="{e(pies[i] or f["titulo"] + ", imagen " + str(i + 1))}" loading="lazy"></button>'
        + (f'<figcaption>{e(pies[i])}</figcaption>' if pies[i] else "") + '</figure>'
        for i, u in enumerate(urls))
    return f'<div class="galeria{clase}">{botones}</div>'


def linea_corta(f):
    pieza = {"Foto": "foto", "Plano": "plano", "Libro": "libro", "Documento": "documento", "Fanzine": "fanzine", "Expediente": "expediente"}.get(f["tipo"], "pieza")
    if f["fecha_obra"] and f["fecha"] and anio(f) != anio(f, "fecha_obra"):
        return f'obra {f["fecha_obra"]} · {pieza} {f["fecha"]}'
    if f["fecha_obra"] and not f["fecha"]:
        return f'obra {f["fecha_obra"]}, {pieza}'
    return f'{f["fecha"] or "Sin fecha"}, {pieza}'


def cita(f):
    return f'{f["autor"] or "Autor sin identificar"}. ({f["fecha"] or "s. f."}). {f["titulo"]}. [{f["tipo"]}]. Modernistmo, {f["id"]}.'


def fisico(f):
    return f["origen"] == ORIGENES[0]


def aplica(f, k):
    """Campos que cuentan como pendientes: los de siempre, y los físicos solo para originales en papel."""
    return k in SIEMPRE or (k in FISICOS and fisico(f))


def falta(f, k):
    return aplica(f, k) and not f[k]


def datos_ficha(f):
    """Lo que se muestra en la ficha. Lo que no se sabe no aparece."""
    filas = []
    if f["fecha_obra"]:
        filas.append(("Fecha de la obra", e(f["fecha_obra"])))
    filas += [("Fecha de la pieza", e(f["fecha"] or ("Sin fecha" if not f["fecha_obra"] else "Por completar"))), ("Tipo", e(f["tipo"]))]
    if f["origen"]:
        filas.append(("Origen", e(ORIGEN_VISIBLE.get(f["origen"], f["origen"]))))
    autor = e(f["autor"]) + (f' <span class="papel">({e(f["papel"].lower())})</span>' if f["papel"] and f["autor"] else "")
    filas.append(("Autor", autor if f["autor"] else "Sin identificar"))
    for k in ("obra", "lugar"):
        if f[k]:
            filas.append((NOMBRES[k], e(f[k])))
    enlace = f["enlace"] if f["enlace"].startswith("https://") else ""
    if f["fuente"] or enlace:
        v = e(f["fuente"])
        if enlace:
            v += (" · " if v else "") + f'<a href="{e(enlace)}">Ver en {e(host(enlace))}</a>'
        filas.append(("Fuente", v))
    if f["derechos"]:
        filas.append(("Derechos", e(f["derechos"])))
    if f["temas"]:
        filas.append(("Temas", e(", ".join(f["temas"]))))
    if fisico(f):
        for k in FISICOS:
            if f[k]:
                filas.append((NOMBRES[k], e(f[k])))
    return "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in filas)


# Biblioteca: cada libro es libros/ISBN.md. Si faltan datos, se completan desde Open Library por el ISBN.
LIBRO_CAMPOS = ["isbn", "titulo", "autor", "anio", "editorial", "portada"]
# Código del formulario de Formspree que envía las solicitudes de acceso al correo de Héctor.
# Vacío: el formulario se ve, pero no envía nada.
FORMULARIO = ""


def leer_libro(ruta):
    texto = ruta.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n?(.*)", texto, re.S)
    libro = {k: "" for k in LIBRO_CAMPOS}
    if m:
        for linea in m.group(1).split("\n"):
            if ":" in linea:
                k, v = linea.split(":", 1)
                libro[k.strip()] = str(valor(v) or "").strip()
    # Un libro puede traer varios ISBN, separados por punto y coma. El primero manda para la portada.
    libro["isbns"] = [re.sub(r"[^0-9Xx]", "", x).upper() for x in re.split(r"[;,]", libro["isbn"] or (ruta.stem if re.fullmatch(r"[0-9Xx-]{10,17}", ruta.stem) else "")) if x.strip()]
    libro["isbn"] = libro["isbns"][0] if libro["isbns"] else ""
    libro["notas"] = m.group(2).strip() if m else ""
    libro["id"] = ruta.stem
    return libro


def completar_libro(ruta, libro):
    """Pide a Open Library lo que falte. Sin conexión, deja el libro como está."""
    if not libro["isbn"] or all(libro[k] for k in ("titulo", "autor", "anio", "editorial")):
        return libro
    try:
        import urllib.request
        url = f"https://openlibrary.org/api/books?bibkeys=ISBN:{libro['isbn']}&format=json&jscmd=data"
        with urllib.request.urlopen(url, timeout=8) as r:
            d = json.load(r).get(f"ISBN:{libro['isbn']}") or {}
    except Exception:
        return libro
    if not d:
        return libro
    nuevo = {"titulo": d.get("title", ""), "autor": "; ".join(a.get("name", "") for a in d.get("authors", [])),
             "editorial": "; ".join(x.get("name", "") for x in d.get("publishers", [])),
             "anio": (re.search(r"\d{4}", d.get("publish_date", "")) or [""])[0]}
    for k, v in nuevo.items():
        if not libro[k] and v:
            libro[k] = v
    q = lambda v: " " + json.dumps(v, ensure_ascii=False) if v else ""
    guardar = dict(libro, isbn="; ".join(libro["isbns"]))
    texto = "---\n" + "\n".join(f"{k}:{q(guardar[k])}" for k in LIBRO_CAMPOS) + "\n---\n" + (("\n" + libro["notas"] + "\n") if libro["notas"] else "")
    ruta.write_text(texto, encoding="utf-8")
    return libro


def portada_url(libro):
    if libro["portada"]:
        return imagen_url(libro["portada"])
    if libro["isbn"]:
        return f"https://covers.openlibrary.org/b/isbn/{libro['isbn']}-M.jpg?default=false"
    return ""


def vista_biblioteca(libros, privado=False):
    dib = DIBUJOS["Libro"]
    tarjetas = ""
    for b in libros:
        u = portada_url(b)
        fig = (f'<div class="fig portada"><img src="{e(u)}" alt="" loading="lazy" data-sin="1"></div>' if u else
               f'<div class="fig portada"><svg viewBox="0 0 200 150" aria-hidden="true">{dib}</svg></div>')
        pie = " · ".join(x for x in (b["anio"], b["editorial"]) if x)
        tarjetas += (f'<li data-libro-id="{e(b["id"])}"><a class="abrir-libro" href="#libro-{e(b["id"])}">{fig}<strong>{e(b["titulo"] or "Título por completar")}</strong></a>'
                     f'<span>{e(b["autor"] or "Autor sin identificar")}</span>'
                     + (f'<span>{e(pie)}</span>' if pie else "")
                     + (f'<small>ISBN {e(" · ".join(b["isbns"]))}</small>' if b["isbns"] else "")
                     + (f'<button type="button" class="pedir" data-libro="{e(b["titulo"] or b["isbn"])}">Solicitar acceso</button>' if FORMULARIO or privado else "")
                     + (f'<b class="por-subir" hidden>Cambios guardados, por subir</b><button type="button" class="editar-libro" data-editar-libro="{e(b["id"])}">Editar</button>' if privado else "")
                     + '</li>')
    lista = f'<ul class="libros">{tarjetas}</ul>' if libros or privado else '<p class="vacio">Todavía no hay libros catalogados.</p>'
    if privado:
        jsn = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
        datos = [{k: b[k] for k in ["id", "isbn", "titulo", "autor", "anio", "editorial", "portada", "notas"]} | {"isbn": "; ".join(b["isbns"]), "portada_url": portada_url(b)} for b in libros]
        lista = (LIBRO_EDITOR + lista + f'<script type="application/json" id="datos-libros">{jsn(datos)}</script>')
    opciones = "".join(f'<option>{e(b["titulo"] or b["isbn"])}</option>' for b in libros)
    activo = bool(FORMULARIO)
    accion = f'https://formspree.io/f/{e(FORMULARIO)}' if activo else ""
    aviso = "" if activo else '<p class="nota-form">El formulario aún no está activo.</p>'
    destino = f' action="{accion}"' if activo else ""
    formulario = (
        f'<section id="solicitar" class="solicitud" aria-labelledby="sol-t"><h2 id="sol-t">Solicitar acceso a un libro</h2>'
        f'<p>Los libros se consultan con cita previa. Escribe para qué lo necesitas y Héctor Ayarza te responderá por correo.</p>'
        f'<form method="POST"{destino}>'
        f'<input type="hidden" name="_subject" value="Solicitud de acceso a un libro de Modernistmo">'
        f'<div class="trampa" aria-hidden="true"><label for="sol-web">No llenar</label><input id="sol-web" name="_gotcha" tabindex="-1" autocomplete="off"></div>'
        f'<div><label for="sol-libro">Libro</label><select id="sol-libro" name="libro" required><option value="">Elige un libro</option>{opciones}</select></div>'
        f'<div class="dos"><div><label for="sol-nombre">Nombre</label><input id="sol-nombre" name="nombre" autocomplete="name" required></div>'
        f'<div><label for="sol-correo">Correo</label><input id="sol-correo" name="email" type="email" autocomplete="email" required></div></div>'
        f'<div><label for="sol-inst">Institución <small>(opcional)</small></label><input id="sol-inst" name="institucion" autocomplete="organization"></div>'
        f'<div><label for="sol-motivo">Para qué lo necesitas</label><textarea id="sol-motivo" name="mensaje" rows="4" required></textarea></div>'
        f'<p><button type="submit" class="enviar"{"" if activo else " disabled"}>Enviar solicitud</button></p>{aviso}'
        f'<p><small>Tus datos solo se usan para responder a esta solicitud.</small></p></form></section>')
    if not activo and not privado:
        formulario = ANUNCIO
    elif not activo:
        formulario = ANUNCIO + formulario.replace('<section id="solicitar"', '<p class="nota-form">Vista previa: en el sitio público este formulario y los botones «Solicitar acceso» no aparecen hasta que configures Formspree.</p><section id="solicitar"')
    return (f'<main id="v-biblioteca" data-t="Biblioteca" hidden><div class="biblioteca"><h1>Biblioteca</h1>'
            f'<p class="intro">Libros de arquitectura de la biblioteca de Héctor Ayarza. No se prestan en línea: se consultan con cita previa.</p>'
            f'{lista}{formulario}</div></main>\n')


# Aviso del sitio público mientras el formulario no está activo.
ANUNCIO = ('<aside class="anuncio" aria-label="Anuncio"><p class="anuncio-et">Anuncio</p>'
           '<p>Pronto podrás pedir acceso a estos libros desde esta página.</p></aside>')


# Editor de libros (solo en la página de Claude).
LIBRO_EDITOR = ('<p class="lib-barra"><button type="button" id="lib-nuevo" class="primario-nf">Nuevo libro</button><span id="lib-resumen" role="status"></span></p>'
    '<section id="lib-editor" class="editor" hidden aria-labelledby="lib-titulo"><h2 id="lib-titulo" tabindex="-1">Nuevo libro</h2>'
    '<div class="lib-cuerpo"><div class="lib-portada"><div id="lib-vista" class="fig portada"></div>'
    '<div id="lib-portada-campo" hidden><label for="lib-archivo">Portada</label><input id="lib-archivo" type="file" accept="image/*"><small>Una foto o imagen de la portada. Se reduce a 1600 px.</small>'
    '<button type="button" id="lib-quitar" hidden>Quitar portada</button></div></div>'
    '<div class="ed-campos"><div><label for="lib-isbn">ISBN</label><input id="lib-isbn" type="text" inputmode="numeric"><small>Si trae varios, sepáralos con punto y coma</small></div>'
    '<div><label for="lib-anio">Año</label><input id="lib-anio" type="text" inputmode="numeric"></div>'
    '<div class="ancho"><label for="lib-tit">Título</label><input id="lib-tit" type="text"></div>'
    '<div><label for="lib-autor">Autor</label><input id="lib-autor" type="text"></div><div><label for="lib-editorial">Editorial</label><input id="lib-editorial" type="text"></div>'
    '<div class="ancho"><label for="lib-notas">Notas</label><textarea id="lib-notas" rows="4"></textarea><small>Edición, tirada, formato, contenido</small></div></div></div>'
    '<p class="ed-botones"><button type="button" id="lib-guardar" class="primario">Guardar libro</button><button type="button" id="lib-enviar" class="primario" hidden>Enviar a Claude</button><button type="button" id="lib-cerrar">Cerrar</button></p>'
    '<p id="lib-msg" role="status"></p></section>')


# Dirección del sitio público, para las descargas desde la página de Claude.
PUBLICO = "https://ayarzah.github.io/modernistmo/"
# Vistas que solo van en la página de Claude (privada).
NUEVA = '<main id="v-nueva" data-t="Nueva ficha" hidden><div class="nueva"><form id="nueva-f" data-repo="{REPO}"><h1>Nueva ficha</h1><p>Solo el título y el tipo son obligatorios. Lo que no sepas, déjalo vacío: no aparecerá en la ficha.</p>\n<h2 class="grupo">Siempre</h2><div class="dos"><div><label for="f-id">Número</label><input id="f-id" type="text" inputmode="numeric" value="{siguiente}"></div>\n<div><label for="f-tipo">Tipo</label><select id="f-tipo">{opciones}</select></div></div>\n<div><label for="f-titulo">Título</label><input id="f-titulo" type="text"></div><div class="dos"><div><label for="f-fecha_obra">Fecha de la obra</label><input id="f-fecha_obra" type="text"><small>Cuándo se proyectó o construyó: 1914, ca. 1950</small></div><div><label for="f-fecha">Fecha de la pieza</label><input id="f-fecha" type="text"><small>Cuándo se hizo la foto, el plano o el escaneo</small></div></div><div><label for="f-origen">Origen</label><select id="f-origen"><option value="">Sin clasificar</option>{opciones_origen}</select></div>\n<div class="dos"><div><label for="f-derechos">Derechos</label><select id="f-derechos"><option value="">Sin aclarar</option>{opciones_derechos}</select><small>Mira la página <a href="#derechos">Derechos</a> si dudas</small></div>\n<div><label for="f-derechos-detalle">Detalle de derechos</label><input id="f-derechos-detalle" type="text"><small>Quién dio el permiso o qué licencia trae, p. ej. CC BY-SA 4.0</small></div></div>\n<h2 class="grupo">Cuando se sepa</h2><div class="dos"><div><label for="f-autor">Autor</label><input id="f-autor" type="text"><small>Vacío se muestra como «sin identificar»</small></div><div><label for="f-papel">Papel del autor</label><input id="f-papel" type="text" list="papeles"><datalist id="papeles">{opciones_papel}</datalist><small>Arquitecto, fotógrafo, dibujante</small></div></div>\n<div class="dos"><div><label for="f-obra">Obra</label><input id="f-obra" type="text"><small>El edificio o proyecto</small></div><div><label for="f-lugar">Lugar</label><input id="f-lugar" type="text"><small>La ciudad</small></div></div>\n<div class="dos"><div><label for="f-fuente">Fuente</label><input id="f-fuente" type="text"><small>De dónde la obtuviste</small></div><div><label for="f-enlace">Enlace de la fuente</label><input id="f-enlace" type="url" inputmode="url"><small>Dirección https, si la hay</small></div></div>\n<div><label for="f-descripcion">Descripción</label><textarea id="f-descripcion" rows="2"></textarea><small>Una o dos líneas: qué es y qué muestra</small></div><div><label for="f-temas">Temas</label><input id="f-temas" type="text"><small>Separados por comas</small></div>\n<div id="f-fisico" hidden><h2 class="grupo">Original en papel</h2><div><label for="f-ubicacion">Ubicación física</label><input id="f-ubicacion" type="text"><small>Caja 2, carpeta 5</small></div><div class="dos"><div><label for="f-formato">Formato</label><input id="f-formato" type="text"><small>Papel vegetal, copia heliográfica, negativo</small></div><div><label for="f-dimensiones">Dimensiones</label><input id="f-dimensiones" type="text"><small>Alto × ancho, en cm</small></div></div></div>\n<h2 class="grupo">Imágenes y notas</h2><div id="nf-fotos-campo" hidden><label for="nf-fotos">Fotos desde tu dispositivo</label><input id="nf-fotos" type="file" accept="image/*" multiple><small>Elige una o varias. Se reducen a 1600 px por lado.</small><ul id="nf-lista" class="ed-fotos"></ul></div><div><label for="f-imagenes">Imágenes en otros sitios</label><input id="f-imagenes" type="text"><small>Separadas por comas. commons:Nombre.jpg, ia:identificador o una dirección https</small></div><div><label for="f-notas">Notas</label><textarea id="f-notas" rows="3"></textarea><small>Dudas, atribuciones</small></div></form>\n<section class="salida"><h2 id="nombre">items/{siguiente}.md</h2><pre id="md" tabindex="0"></pre><p><button type="button" id="nf-guardar" class="primario-nf" hidden>Guardar ficha</button><button type="button" id="nf-enviar" class="primario-nf" hidden>Enviar a Claude</button><button type="button" id="copiar">Copiar ficha</button><a id="github" hidden>Crear en GitHub</a></p><p id="nf-msg" role="status"></p><p id="msg" role="status">Escribe un título para empezar.</p></section></div></main>\n'
PEND = '<main id="v-pendientes" data-t="Pendientes" hidden><div class="texto"><h1>Pendientes</h1><p>Cuántas fichas tienen los datos de siempre. Ubicación, formato y dimensiones solo cuentan en originales en papel.</p><ul class="barras">{barras}</ul><h2>Fichas</h2><p>Pulsa «Editar» para completar o corregir una ficha y añadir o quitar fotos.</p><p id="ed-resumen" role="status"></p><section id="editor" class="editor" hidden aria-labelledby="ed-cabeza"><h2 id="ed-cabeza" tabindex="-1">Editar</h2>\n<div id="ed-campos" class="ed-campos"></div>\n<h3>Fotos</h3><ul id="ed-fotos" class="ed-fotos"></ul>\n<div id="ed-fotos-campo" hidden><label for="ed-fotos-nuevas">Añadir fotos</label><input id="ed-fotos-nuevas" type="file" accept="image/*" multiple><small>Se reducen a 1600 px por lado antes de guardarse.</small></div>\n<p class="ed-botones"><button type="button" id="ed-guardar" class="primario">Guardar cambios</button><button type="button" id="ed-enviar" class="primario" hidden>Enviar a Claude</button><button type="button" id="ed-cerrar">Cerrar</button></p>\n<p id="ed-msg" role="status"></p></section><ul class="faltan">{faltan}</ul></div></main>\n'
EXTRA_PRIVADO = '<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener(\'DOMContentLoaded\',r)).then(()=>document.querySelectorAll(\'input,textarea,select\').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test([\'\',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,\'\'].join().replace(/[A-Z]+/g,c=>\' \'+c)))was[e.id]=v(e)}));let n=0;for(const x of[\'keydown\',\'pointerdown\'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener(\'input\',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of[\'input\',\'change\'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>\n'


def vistas_libros(libros, privado=False):
    """Una ficha de catálogo por libro, con la portada grande y todos sus datos."""
    dib = DIBUJOS["Libro"]
    vistas = []
    for i, b in enumerate(libros):
        u = portada_url(b)
        img = (f'<div class="lib-grande"><img src="{e(u)}" alt="Portada de {e(b["titulo"])}" data-sin="1"></div>' if u else
               f'<div class="lib-grande fig portada"><svg viewBox="0 0 200 150" aria-hidden="true">{dib}</svg></div>')
        filas = [("Autor", b["autor"] or "Autor sin identificar"), ("Año", b["anio"]), ("Editorial", b["editorial"]),
                 ("ISBN", " · ".join(b["isbns"]))]
        datos = "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in filas if v)
        notas = "".join(f"<p>{e(p.strip())}</p>" for p in re.split(r"\n\s*\n", b["notas"]) if p.strip())
        partes = [x for x in (b["autor"], f'({b["anio"]})' if b["anio"] else "", b["titulo"], b["editorial"]) if x]
        cita_l = ". ".join(p.rstrip(".") for p in partes) + "." if partes else ""
        pedir = (f'<p><a class="boton-sol" href="#biblioteca" data-pedir="{e(b["titulo"] or b["isbn"])}">Solicitar acceso</a></p>' if FORMULARIO else "")
        pie = '<a href="#biblioteca">Volver a la Biblioteca</a>'
        if i > 0:
            pie += f'<a href="#libro-{e(libros[i - 1]["id"])}">Anterior: {e(libros[i - 1]["titulo"])}</a>'
        if i < len(libros) - 1:
            pie += f'<a href="#libro-{e(libros[i + 1]["id"])}">Siguiente: {e(libros[i + 1]["titulo"])}</a>'
        vistas.append(
            f'<main id="v-libro-{e(b["id"])}" data-t="{e(b["titulo"] or "Libro")}" hidden><article class="ficha libro-ficha"><div class="info">'
            f'<p class="num">Biblioteca</p><h1>{e(b["titulo"] or "Título por completar")}</h1>'
            f'<dl>{datos}</dl>' + (f'<h2>Notas</h2>{notas}' if notas else "")
            + (f'<h2>Cómo citar</h2><p>{e(cita_l)}</p>' if cita_l else "") + pedir
            + f'<p class="lib-consulta">Este libro no se presta en línea: se consulta con cita previa.</p></div>{img}</article>'
            f'<nav class="pie" aria-label="Otros libros">{pie}</nav></main>')
    return "".join(vistas)


def construir():
    rutas = sorted((RAIZ / "items").glob("*.md"))
    fichas = [leer(r) for r in rutas]
    libros = [completar_libro(r, leer_libro(r)) for r in sorted((RAIZ / "libros").glob("*.md"))]
    libros.sort(key=lambda b: (b["autor"].lower(), b["titulo"].lower()))
    biblioteca = vista_biblioteca(libros)
    biblioteca_privada = vista_biblioteca(libros, True)
    fichas_libros = vistas_libros(libros)
    n = len(fichas)
    siguiente = str(max([int(f["id"]) for f in fichas if f["id"].isdigit()] or [0]) + 1).zfill(4)

    # Selección por décadas (barra fija abajo)
    decadas = {}
    for f in fichas:
        for d in decadas_de(f) or [None]:
            decadas[d] = decadas.get(d, 0) + 1
    conocidas = [d for d in decadas if d]
    botones_dec = []
    if conocidas:
        filas = {}
        # La barra llega hasta la década actual, aunque todavía no tenga piezas.
        hasta = max(max(conocidas), date.today().year // 10 * 10)
        for d in range(min(conocidas), hasta + 1, 10):
            c = decadas.get(d)
            # En el celular se ven solo los dos últimos dígitos, una línea por siglo.
            etq = f'<span class="aa">{str(d)[:2]}</span>{str(d)[2:]}'
            if c:
                b_ = f'<button type="button" data-decada="{d}" aria-pressed="false" aria-label="Década de {d}, {c} {"pieza" if c == 1 else "piezas"}">{etq}</button>'
            else:
                b_ = f'<span class="vacia" aria-label="Década de {d}, sin piezas">{etq}</span>'
            filas.setdefault(d // 100, []).append(b_)
        sf = '<button type="button" data-decada="sf" aria-pressed="false">Sin fecha</button>' if None in decadas else ""
        ultimo = max(filas)
        for siglo, bs in sorted(filas.items()):
            botones_dec.append(f'<div class="fila"><span class="cent" aria-hidden="true">{siglo}</span>{"".join(bs)}{sf if siglo == ultimo else ""}</div>')
    elif None in decadas:
        botones_dec.append('<div class="fila"><button type="button" data-decada="sf" aria-pressed="false">Sin fecha</button></div>')

    tipos = "".join(
        f'<button type="button" data-tipo="{t}" aria-pressed="false">{plural} <small>{sum(f["tipo"] == t for f in fichas)}</small></button>'
        for t, plural in TIPOS if any(f["tipo"] == t for f in fichas))

    # Tarjetas del catálogo
    tarjetas = []
    for f in fichas:
        buscable = " ".join([f["id"], f["titulo"], f["autor"], f["obra"], f["lugar"], f["fuente"], f["descripcion"], " ".join(f["temas"])]).lower()
        tarjetas.append(
            f'<li data-tipo="{e(f["tipo"])}" data-decada="{" ".join(map(str, decadas_de(f))) or "sf"}" data-t="{e(buscable)}">'
            f'<a href="#pieza-{e(f["id"])}">{figura(f)}<strong>{e(f["titulo"])}</strong>'
            f'<span>{e(linea_corta(f))}</span><small>{e(f["id"])}</small></a></li>')

    # Fichas
    vistas = []
    for i, f in enumerate(fichas):
        datos = datos_ficha(f)
        notas = ""
        if f["notas"]:
            notas = "<h2>Notas</h2>" + "".join(
                f"<h3>{e(p.strip()[3:])}</h3>" if p.strip().startswith("## ") else f"<p>{e(p.strip())}</p>"
                for p in re.split(r"\n\s*\n", f["notas"]) if p.strip())
        pie = ""
        if i > 0:
            pie += f'<a href="#pieza-{fichas[i - 1]["id"]}">Anterior: {e(fichas[i - 1]["titulo"])}</a>'
        if i < n - 1:
            pie += f'<a href="#pieza-{fichas[i + 1]["id"]}">Siguiente: {e(fichas[i + 1]["titulo"])}</a>'
        editar = f'<p><small><a href="https://github.com/{e(REPO)}/edit/main/items/{e(f["id"])}.md">Corregir esta ficha en GitHub</a></small></p>'
        vistas.append(
            f'<main id="v-pieza-{e(f["id"])}" data-t="{e(f["titulo"])}" hidden><article class="ficha{" con-lector" if f["documento"] and publicable(f) else ""}"><div class="info">'
            f'<p class="num">{e(f["id"])}</p><h1>{e(f["titulo"])}</h1><p class="desc">{e(f["descripcion"])}</p>'
            f'<dl>{datos}</dl>{notas}<h2>Cómo citar</h2><p>{e(cita(f))}</p>{editar}</div>{galeria(f)}</article>'
            f'<nav class="pie" aria-label="Otras piezas">{pie}</nav></main>')

    # Pendientes
    barras = ""
    for k in SIEMPRE + FISICOS:
        total = sum(aplica(f, k) for f in fichas)
        if not total:
            continue
        c = sum(aplica(f, k) and bool(f[k]) for f in fichas)
        pct = round(100 * c / total)
        barras += f'<li><span>{NOMBRES[k]}</span><i><b style="width:{pct}%"></b></i><span>{c} de {total}</span></li>'
    faltan = ""
    for f in fichas:
        lista = [NOMBRES[k] for k in CAMPOS if falta(f, k)]
        faltan += (f'<li><a href="#pieza-{e(f["id"])}">{e(f["id"])} {e(f["titulo"])}</a>'
                   f'<span>{"Falta: " + ", ".join(lista) if lista else "Completa"}</span>'
                   f'<b class="por-subir" hidden>Cambios guardados, por subir</b>'
                   f'<button type="button" data-editar="{e(f["id"])}">Editar</button></li>')


    opciones = "".join(f"<option>{t}</option>" for t, _ in TIPOS)
    jsn = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
    datos_editor = (f'<script type="application/json" id="datos-fichas">{jsn([{k: f[k] for k in ["id"] + CAMPOS + EXTRA + ["notas"]} for f in fichas])}</script>'
                    f'<script type="application/json" id="datos-derechos">{jsn(DERECHOS)}</script>'
                    f'<script type="application/json" id="datos-origenes">{jsn(ORIGENES)}</script>'
                    f'<script type="application/json" id="datos-papeles">{jsn(PAPELES)}</script>')
    ruta_editor = RAIZ / "scripts" / "editor.js"  # solo existe en la copia local de la página de Claude
    editor_js = ruta_editor.read_text(encoding="utf-8") if ruta_editor.exists() else ""
    opciones_derechos = "".join(f"<option>{e(d)}</option>" for d in DERECHOS)
    opciones_origen = "".join(f"<option>{e(d)}</option>" for d in ORIGENES)
    opciones_papel = "".join(f'<option value="{e(d)}">' for d in PAPELES)
    estilo = (RAIZ / "scripts" / "estilo.css").read_text(encoding="utf-8")
    guion = (RAIZ / "scripts" / "sitio.js").read_text(encoding="utf-8")

    def armar(privado):
        menu = ('<a href="#inicio" aria-current=page>Catálogo</a><a href="#biblioteca">Biblioteca</a>'
                + ('<a href="#nueva">Nueva ficha</a><a href="#pendientes">Pendientes</a>' if privado else '')
                + '<a href="#derechos">Derechos</a><a href="#acerca">Acerca</a>')
        base = PUBLICO if privado else ""
        aviso_pend = " Los datos que faltan aparecen como pendientes." if privado else ""
        vista_nueva = NUEVA.format(e=e, REPO=REPO, siguiente=siguiente, opciones=opciones, opciones_derechos=opciones_derechos, opciones_origen=opciones_origen, opciones_papel=opciones_papel) if privado else ""
        vista_pend = PEND.format(barras=barras, faltan=faltan) if privado else ""
        extra = (EXTRA_PRIVADO + datos_editor + "<script>" + editor_js + "</script>") if privado else ""
        meta_busqueda = '<meta name="claude:search" content="Catálogo en línea de un archivo de arquitectura panameña. Se busca y filtra por tipo y por década, se abre la ficha de cada pieza y se redactan fichas nuevas. Página blanca y sobria; acervo, small archive.">' if privado else ""
        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Modernistmo</title>{meta_busqueda}<meta name="viewport" content="width=device-width"><meta name="color-scheme" content="only light"><meta name="theme-color" content="#fffdf2">
<meta name="description" content="Antología archivística de material de arquitectura panameña.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;700&display=swap"><style>{estilo}</style></head><body>
<!-- Esta página se genera sola desde items/ con scripts/build.py. No la edites a mano: cambia las fichas. -->
<header><nav aria-label="Principal">{menu}</nav><div class="tipos" role="group" aria-labelledby="tipo-t"><span id="tipo-t">Tipo</span>{tipos}</div></header>
<main id="v-inicio" data-t="Modernistmo"><div class="cabeza"><div><h1>Modernistmo</h1><p>Antología archivística de material de arquitectura panameña.</p></div>
<div class="busca"><label for="buscar" class="oculto">Buscar</label><input id="buscar" type="search" placeholder="Buscar título, autor, lugar, tema"></div></div>
<section aria-label="Piezas"><div class="barra"><p id="cuenta" aria-live="polite">{n} {"pieza" if n == 1 else "piezas"}</p><button type="button" id="limpiar" hidden>Quitar filtros</button></div>
<ul class="piezas">{''.join(tarjetas)}</ul><p id="nada" hidden>Ninguna pieza coincide. Prueba con otra palabra o quita un filtro.</p>
<p class="aviso">{n} {"pieza catalogada" if n == 1 else "piezas catalogadas"}. {aviso_pend} Descarga el catálogo en <a href="{base}catalogo.csv">CSV</a> o <a href="{base}catalogo.json">JSON</a>.</p></section></main>
{''.join(vistas)}
{biblioteca_privada if privado else biblioteca}{fichas_libros}{vista_nueva}{vista_pend}<main id="v-derechos" data-t="Derechos" hidden><div class="texto"><h1>Derechos</h1>
<p>Tener el original o una copia de una pieza no da derecho a publicarla. Eso depende de quién la hizo y de cuándo murió. Esta página es una guía práctica, no asesoría legal.</p>
<h2>Las opciones de cada ficha</h2><dl>
<dt>Obra propia</dt><dd>La hizo Héctor Ayarza, autor del archivo. Se publica bajo licencia <a href="https://creativecommons.org/licenses/by-nc/4.0/deed.es">CC BY-NC 4.0</a>: cualquiera puede usarla citando al autor y sin fines comerciales.</dd>
<dt>Dominio público</dt><dd>En Panamá, una obra queda libre 70 años después de la muerte de su autor, contados desde el 1 de enero siguiente (Ley 64 de 2012). Una obra anónima queda libre 70 años después de publicada.</dd>
<dt>Con permiso</dt><dd>El autor o sus herederos autorizaron publicarla. La ficha dice quién.</dd>
<dt>Licencia de la fuente</dt><dd>Viene de Wikimedia Commons, Internet Archive u otro sitio que la publica con una licencia. Se usa tal como la trae, y la ficha copia esa licencia.</dd>
<dt>Derechos sin aclarar, solo ficha</dt><dd>Se cataloga con sus datos, pero la imagen no se muestra. Si alguna institución la guarda, la ficha lleva a ella.</dd></dl>
<h2>Fotos de edificios</h2><p>La ley permite fotografiar y publicar la fachada de un edificio vista desde un lugar público. Los interiores de un edificio protegido no entran en esa excepción.</p>
<h2>Qué muestra el sitio</h2><p>Solo se ven las imágenes de las fichas con obra propia, dominio público, permiso o licencia de la fuente. Las demás muestran solo sus datos.</p>
<p>Si eres autor o heredero de una pieza de este archivo y quieres que se corrija algo, escribe al responsable del archivo.</p></div></main>
<main id="v-acerca" data-t="Acerca" hidden><div class="texto"><h1>Acerca del archivo</h1><p>Este archivo reúne material sobre arquitectura en Panamá: planos, fotografías, documentos, libros, fanzines y expedientes de proyecto. Cada pieza tiene un número, una ficha y un lugar físico donde se guarda.</p><h2>Cómo se cataloga</h2><p>Cada ficha es un archivo de texto. Lo que no se sabe se deja vacío y aparece en la página de pendientes. Una fecha estimada se escribe con «ca.» delante; una atribución dudosa se explica en las notas.</p><h2>Qué se publica</h2><p>Solo material que puede ser público. Tener el objeto no equivale a tener sus derechos, así que cada ficha indica su situación.</p><h2>Si el sitio deja de actualizarse</h2><p>Las fichas están en texto simple y se pueden copiar completas. El catálogo también se descarga como <a href="{base}catalogo.csv">CSV</a> y <a href="{base}catalogo.json">JSON</a>. Con esos archivos, cualquier persona puede reconstruirlo.</p></div></main>
<footer><p>Las obras de Héctor Ayarza en este archivo se publican bajo licencia <a href="https://creativecommons.org/licenses/by-nc/4.0/deed.es">CC BY-NC 4.0</a>. Las piezas de otros autores llevan sus propios derechos, indicados en cada ficha.</p></footer>
<div id="visor" class="visor" hidden role="dialog" aria-modal="true" aria-label="Imágenes"><img id="visor-img" alt=""><p id="visor-pie" class="visor-pie" hidden></p><button type="button" id="visor-ant" class="visor-ant" aria-label="Imagen anterior">‹</button><button type="button" id="visor-sig" class="visor-sig" aria-label="Imagen siguiente">›</button><button type="button" id="visor-cerrar" class="visor-cerrar" aria-label="Cerrar">×</button></div>
<nav class="decadas" aria-label="Décadas">{''.join(botones_dec)}</nav>
<script>{guion}</script>{extra}
</body></html>
"""
    (RAIZ / "index.html").write_text(armar(False), encoding="utf-8")
    if len(sys.argv) > 2 and sys.argv[1] == "--privado":
        Path(sys.argv[2]).write_text(armar(True), encoding="utf-8")
        print("Página privada en", sys.argv[2])

    columnas = ["id"] + CAMPOS + EXTRA + ["notas"]
    with open(RAIZ / "catalogo.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columnas)
        w.writeheader()
        for f in fichas:
            w.writerow({k: "; ".join(f[k]) if isinstance(f[k], list) else f[k] for k in columnas})
    (RAIZ / "catalogo.json").write_text(
        json.dumps([{k: f[k] for k in columnas} for f in fichas], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (RAIZ / "biblioteca.json").write_text(
        json.dumps([dict({k: b[k] for k in LIBRO_CAMPOS + ["notas"]}, isbn=b["isbns"]) for b in libros], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Listo: {n} fichas y {len(libros)} libros. Siguiente número: {siguiente}.")


if __name__ == "__main__":
    construir()
