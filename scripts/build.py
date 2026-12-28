#!/usr/bin/env python3
"""Arma el sitio de Modernistmo a partir de las fichas en items/.

Lee cada items/NNNN.md y escribe, en la raíz del repositorio:
  index.html     el catálogo completo (una sola página)
  catalogo.csv   el catálogo en una tabla
  catalogo.json  el catálogo en JSON

Uso: python3 scripts/build.py
No necesita nada instalado aparte de Python 3.
"""
import csv
import html
import json
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REPO = "ayarzah/Modernistmo"

CAMPOS = ["titulo", "fecha", "tipo", "autor", "lugar", "descripcion", "procedencia",
          "formato", "dimensiones", "derechos", "ubicacion", "temas", "imagenes"]
# Campos opcionales: van en la ficha y en las descargas, pero no cuentan como pendientes.
EXTRA = ["enlace"]
NOMBRES = {"titulo": "Título", "fecha": "Fecha", "tipo": "Tipo", "autor": "Autor", "lugar": "Lugar",
           "descripcion": "Descripción", "procedencia": "Procedencia", "formato": "Formato",
           "dimensiones": "Dimensiones", "derechos": "Derechos", "ubicacion": "Ubicación física",
           "temas": "Temas", "imagenes": "Imágenes", "enlace": "Dónde verla"}
EN_FICHA = ["fecha", "tipo", "autor", "lugar", "procedencia", "formato", "dimensiones",
            "derechos", "ubicacion", "temas"]
# Opciones fijas del campo Derechos. Solo las de PUBLICABLES dejan ver la imagen en el sitio.
DERECHOS = ["Obra propia", "Dominio público", "Con permiso", "Licencia de la fuente", "Derechos sin aclarar, solo ficha"]
PUBLICABLES = DERECHOS[:4]

TIPOS = [("Plano", "Planos"), ("Foto", "Fotos"), ("Documento", "Documentos"),
         ("Libro", "Libros"), ("Expediente", "Expedientes")]

DIBUJOS = {
    "Foto": '<path class="h" d="M34 24h132v104H34z"/><path class="p" d="M44 34h112v76H44z"/><path d="M44 96l32-28 22 18 20-14 38 28"/>',
    "Plano": '<path class="h" d="M22 28h156v98H22z"/><path d="M28 34h144v86H28zM128 100h44M128 100v20M128 110h44"/><path d="M48 52h62v48H48zM80 52v28M48 80h20M92 80h18M80 100v-8"/>',
    "Libro": '<path class="h" d="M60 16h80v118H60z"/><path class="p" d="M60 16h12v118H60z"/><path d="M84 42h44M84 52h30"/>',
    "Documento": '<path class="h" d="M58 14h84v122H58z"/><path d="M70 34h42M70 50h60M70 60h60M70 70h60M70 80h48M70 98h60M70 108h34"/>',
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
    for k in ("temas", "imagenes"):
        v = ficha.get(k) or []
        ficha[k] = [v] if isinstance(v, str) else [str(x) for x in v]
    for k in CAMPOS[:11] + EXTRA:
        ficha[k] = str(ficha.get(k) or "").strip()
    ficha["id"] = ruta.stem
    ficha["notas"] = m.group(2).strip()
    return ficha


def anio(f):
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", f["fecha"])
    return int(m.group(1)) if m else None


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


def galeria(f):
    """Imágenes de la ficha en dos columnas; cada una abre el visor a pantalla completa."""
    urls = [u for u in map(imagen_url, f["imagenes"]) if u]
    if not urls or not publicable(f):
        return f'<div class="galeria sola">{figura(f, True)}</div>'
    botones = "".join(
        f'<button type="button" class="ver" aria-label="Ver imagen {i + 1} de {len(urls)} a pantalla completa">'
        f'<img src="{e(u)}" alt="{e(f["titulo"])}, imagen {i + 1}" loading="lazy"></button>'
        for i, u in enumerate(urls))
    return f'<div class="galeria">{botones}</div>'


def linea_corta(f):
    return f'{f["fecha"] or "Sin fecha"}, {(f["tipo"] or "pieza").lower()}'


def cita(f):
    return f'{f["autor"] or "Autor sin identificar"}. ({f["fecha"] or "s. f."}). {f["titulo"]}. [{f["tipo"]}]. Modernistmo, {f["id"]}.'


def falta(f, k):
    return not f[k]


# Dirección del sitio público, para las descargas desde la página de Claude.
PUBLICO = "https://ayarzah.github.io/modernistmo/"
# Vistas que solo van en la página de Claude (privada).
NUEVA = '<main id="v-nueva" data-t="Nueva ficha" hidden><div class="nueva"><form id="nueva-f" data-repo="{REPO}"><h1>Nueva ficha</h1><p>Solo el título y el tipo son obligatorios. Lo demás puede quedar pendiente.</p>\n<div class="dos"><div><label for="f-id">Número</label><input id="f-id" type="text" inputmode="numeric" value="{siguiente}"></div>\n<div><label for="f-tipo">Tipo</label><select id="f-tipo">{opciones}</select></div></div>\n<div><label for="f-titulo">Título</label><input id="f-titulo" type="text"></div><div class="dos"><div><label for="f-fecha">Fecha</label><input id="f-fecha" type="text"><small>1954, ca. 1950 o 1953-1959</small></div><div><label for="f-autor">Autor</label><input id="f-autor" type="text"></div></div>\n<div><label for="f-lugar">Lugar</label><input id="f-lugar" type="text"></div><div><label for="f-descripcion">Descripción</label><textarea id="f-descripcion" rows="3"></textarea><small>Qué es y qué muestra. Si el reverso está en blanco, anótalo.</small></div>\n<div><label for="f-procedencia">Procedencia</label><input id="f-procedencia" type="text"><small>De quién o de qué archivo viene</small></div>\n<div class="dos"><div><label for="f-formato">Formato</label><input id="f-formato" type="text"><small>Papel vegetal, copia heliográfica, negativo</small></div><div><label for="f-dimensiones">Dimensiones</label><input id="f-dimensiones" type="text"><small>Alto × ancho, en cm</small></div></div>\n<div class="dos"><div><label for="f-derechos">Derechos</label><select id="f-derechos"><option value="">Pendiente</option>{opciones_derechos}</select><small>Mira la página <a href="#derechos">Derechos</a> si dudas</small></div>\n<div><label for="f-derechos-detalle">Detalle de derechos</label><input id="f-derechos-detalle" type="text"><small>Quién dio el permiso o qué licencia trae, p. ej. CC BY-SA 4.0</small></div></div>\n<div><label for="f-enlace">Dónde verla</label><input id="f-enlace" type="url" inputmode="url"><small>Dirección https de la institución o página que guarda la pieza</small></div>\n<div class="dos"><div><label for="f-ubicacion">Ubicación física</label><input id="f-ubicacion" type="text"><small>Caja 2, carpeta 5</small></div><div><label for="f-temas">Temas</label><input id="f-temas" type="text"><small>Separados por comas</small></div></div>\n<div id="nf-fotos-campo" hidden><label for="nf-fotos">Fotos desde tu dispositivo</label><input id="nf-fotos" type="file" accept="image/*" multiple><small>Elige una o varias. Se reducen a 1600 px por lado.</small><ul id="nf-lista" class="ed-fotos"></ul></div><div><label for="f-imagenes">Imágenes en otros sitios</label><input id="f-imagenes" type="text"><small>Separadas por comas. commons:Nombre.jpg, ia:identificador o una dirección https</small></div><div><label for="f-notas">Notas</label><textarea id="f-notas" rows="3"></textarea><small>Dudas, atribuciones, fuentes</small></div></form>\n<section class="salida"><h2 id="nombre">items/{siguiente}.md</h2><pre id="md" tabindex="0"></pre><p><button type="button" id="nf-guardar" class="primario-nf" hidden>Guardar ficha</button><button type="button" id="nf-enviar" class="primario-nf" hidden>Enviar a Claude</button><button type="button" id="copiar">Copiar ficha</button><a id="github" hidden>Crear en GitHub</a></p><p id="nf-msg" role="status"></p><p id="msg" role="status">Escribe un título para empezar.</p></section></div></main>\n'
PEND = '<main id="v-pendientes" data-t="Pendientes" hidden><div class="texto"><h1>Pendientes</h1><p>Cuántas fichas tienen cada dato.</p><ul class="barras">{barras}</ul><h2>Fichas</h2><p>Pulsa «Editar» para completar o corregir una ficha y añadir o quitar fotos.</p><p id="ed-resumen" role="status"></p><section id="editor" class="editor" hidden aria-labelledby="ed-titulo"><h2 id="ed-titulo" tabindex="-1">Editar</h2>\n<div id="ed-campos" class="ed-campos"></div>\n<h3>Fotos</h3><ul id="ed-fotos" class="ed-fotos"></ul>\n<div id="ed-fotos-campo" hidden><label for="ed-fotos-nuevas">Añadir fotos</label><input id="ed-fotos-nuevas" type="file" accept="image/*" multiple><small>Se reducen a 1600 px por lado antes de guardarse.</small></div>\n<p class="ed-botones"><button type="button" id="ed-guardar" class="primario">Guardar cambios</button><button type="button" id="ed-enviar" class="primario" hidden>Enviar a Claude</button><button type="button" id="ed-cerrar">Cerrar</button></p>\n<p id="ed-msg" role="status"></p></section><ul class="faltan">{faltan}</ul></div></main>\n'
EXTRA_PRIVADO = '<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener(\'DOMContentLoaded\',r)).then(()=>document.querySelectorAll(\'input,textarea,select\').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test([\'\',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,\'\'].join().replace(/[A-Z]+/g,c=>\' \'+c)))was[e.id]=v(e)}));let n=0;for(const x of[\'keydown\',\'pointerdown\'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener(\'input\',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of[\'input\',\'change\'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>\n'


def construir():
    rutas = sorted((RAIZ / "items").glob("*.md"))
    fichas = [leer(r) for r in rutas]
    n = len(fichas)
    siguiente = str(max([int(f["id"]) for f in fichas if f["id"].isdigit()] or [0]) + 1).zfill(4)

    # Selección por décadas (barra fija abajo)
    decadas = {}
    for f in fichas:
        a = anio(f)
        d = a // 10 * 10 if a else None
        decadas[d] = decadas.get(d, 0) + 1
    conocidas = [d for d in decadas if d]
    botones_dec = []
    if conocidas:
        for d in range(min(conocidas), max(conocidas) + 1, 10):
            c = decadas.get(d)
            if c:
                botones_dec.append(f'<button type="button" data-decada="{d}" aria-pressed="false" aria-label="Década de {d}, {c} {"pieza" if c == 1 else "piezas"}">{d}</button>')
            else:
                botones_dec.append(f"<span>{d}</span>")
    if None in decadas:
        botones_dec.append('<button type="button" data-decada="sf" aria-pressed="false">Sin fecha</button>')

    tipos = "".join(
        f'<button type="button" data-tipo="{t}" aria-pressed="false">{plural} <small>{sum(f["tipo"] == t for f in fichas)}</small></button>'
        for t, plural in TIPOS if any(f["tipo"] == t for f in fichas))

    # Tarjetas del catálogo
    tarjetas = []
    for f in fichas:
        buscable = " ".join([f["id"], f["titulo"], f["autor"], f["lugar"], f["descripcion"], " ".join(f["temas"])]).lower()
        tarjetas.append(
            f'<li data-tipo="{e(f["tipo"])}" data-decada="{anio(f) // 10 * 10 if anio(f) else "sf"}" data-t="{e(buscable)}">'
            f'<a href="#pieza-{e(f["id"])}">{figura(f)}<strong>{e(f["titulo"])}</strong>'
            f'<span>{e(linea_corta(f))}</span><small>{e(f["id"])}</small></a></li>')

    # Fichas
    vistas = []
    for i, f in enumerate(fichas):
        datos = ""
        for k in EN_FICHA:
            v = ", ".join(f[k]) if k == "temas" else f[k]
            datos += f"<dt>{NOMBRES[k]}</dt>" + (f"<dd>{e(v)}</dd>" if v else "<dd class=falta>Pendiente</dd>")
        if f["enlace"].startswith("https://"):
            datos += f'<dt>{NOMBRES["enlace"]}</dt><dd><a href="{e(f["enlace"])}">Ver la pieza en {e(host(f["enlace"]))}</a></dd>'
        notas = ""
        if f["notas"]:
            notas = "<h2>Notas</h2>" + "".join(f"<p>{e(p.strip())}</p>" for p in re.split(r"\n\s*\n", f["notas"]) if p.strip())
        pie = ""
        if i > 0:
            pie += f'<a href="#pieza-{fichas[i - 1]["id"]}">Anterior: {e(fichas[i - 1]["titulo"])}</a>'
        if i < n - 1:
            pie += f'<a href="#pieza-{fichas[i + 1]["id"]}">Siguiente: {e(fichas[i + 1]["titulo"])}</a>'
        editar = f'<p><small><a href="https://github.com/{e(REPO)}/edit/main/items/{e(f["id"])}.md">Corregir esta ficha en GitHub</a></small></p>'
        vistas.append(
            f'<main id="v-pieza-{e(f["id"])}" data-t="{e(f["titulo"])}" hidden><article class="ficha"><div class="info">'
            f'<p class="num">{e(f["id"])}</p><h1>{e(f["titulo"])}</h1><p class="desc">{e(f["descripcion"])}</p>'
            f'<dl>{datos}</dl>{notas}<h2>Cómo citar</h2><p>{e(cita(f))}</p>{editar}</div>{galeria(f)}</article>'
            f'<nav class="pie" aria-label="Otras piezas">{pie}</nav></main>')

    # Pendientes
    barras = ""
    for k in CAMPOS:
        c = sum(not falta(f, k) for f in fichas)
        pct = round(100 * c / n) if n else 0
        barras += f'<li><span>{NOMBRES[k]}</span><i><b style="width:{pct}%"></b></i><span>{c} de {n}</span></li>'
    faltan = ""
    for f in fichas:
        lista = [NOMBRES[k] for k in CAMPOS if falta(f, k)]
        faltan += (f'<li><a href="#pieza-{e(f["id"])}">{e(f["id"])} {e(f["titulo"])}</a>'
                   f'<span>{"Falta: " + ", ".join(lista) if lista else "Completa"}</span>'
                   f'<b class="por-subir" hidden>Cambios guardados, por subir</b>'
                   f'<button type="button" data-editar="{e(f["id"])}">Editar</button></li>')

    etiquetas = "".join(
        f'<li><b>{e(f["id"])}</b><strong>{e(f["titulo"])}</strong><span>{e(linea_corta(f))}</span>'
        f'<span>Ubicación: {e(f["ubicacion"]) if f["ubicacion"] else "________________"}</span><small>Modernistmo</small></li>'
        for f in fichas)

    opciones = "".join(f"<option>{t}</option>" for t, _ in TIPOS)
    jsn = lambda x: json.dumps(x, ensure_ascii=False).replace("<", "\\u003c")
    datos_editor = (f'<script type="application/json" id="datos-fichas">{jsn([{k: f[k] for k in ["id"] + CAMPOS + EXTRA + ["notas"]} for f in fichas])}</script>'
                    f'<script type="application/json" id="datos-derechos">{jsn(DERECHOS)}</script>')
    ruta_editor = RAIZ / "scripts" / "editor.js"  # solo existe en la copia local de la página de Claude
    editor_js = ruta_editor.read_text(encoding="utf-8") if ruta_editor.exists() else ""
    opciones_derechos = "".join(f"<option>{e(d)}</option>" for d in DERECHOS)
    estilo = (RAIZ / "scripts" / "estilo.css").read_text(encoding="utf-8")
    guion = (RAIZ / "scripts" / "sitio.js").read_text(encoding="utf-8")

    def armar(privado):
        menu = ('<a href="#inicio" aria-current=page>Catálogo</a>'
                + ('<a href="#nueva">Nueva ficha</a><a href="#pendientes">Pendientes</a>' if privado else '')
                + '<a href="#etiquetas">Etiquetas</a><a href="#derechos">Derechos</a><a href="#acerca">Acerca</a>')
        base = PUBLICO if privado else ""
        aviso_pend = " Los datos que faltan aparecen como pendientes." if privado else ""
        vista_nueva = NUEVA.format(e=e, REPO=REPO, siguiente=siguiente, opciones=opciones, opciones_derechos=opciones_derechos) if privado else ""
        vista_pend = PEND.format(barras=barras, faltan=faltan) if privado else ""
        extra = (EXTRA_PRIVADO + datos_editor + "<script>" + editor_js + "</script>") if privado else ""
        meta_busqueda = '<meta name="claude:search" content="Catálogo en línea de un archivo de arquitectura panameña. Se busca y filtra por tipo y por década, se abre la ficha de cada pieza y se redactan fichas nuevas. Página blanca y sobria; acervo, small archive.">' if privado else ""
        return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Modernistmo</title>{meta_busqueda}<meta name="viewport" content="width=device-width">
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
{vista_nueva}{vista_pend}<main id="v-derechos" data-t="Derechos" hidden><div class="texto"><h1>Derechos</h1>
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
<main id="v-acerca" data-t="Acerca" hidden><div class="texto"><h1>Acerca del archivo</h1><p>Este archivo reúne material sobre arquitectura en Panamá: planos, fotografías, documentos, libros y expedientes de proyecto. Cada pieza tiene un número, una ficha y un lugar físico donde se guarda.</p><h2>Cómo se cataloga</h2><p>Cada ficha es un archivo de texto. Lo que no se sabe se deja vacío y aparece en la página de pendientes. Una fecha estimada se escribe con «ca.» delante; una atribución dudosa se explica en las notas.</p><h2>Qué se publica</h2><p>Solo material que puede ser público. Tener el objeto no equivale a tener sus derechos, así que cada ficha indica su situación.</p><h2>Si el sitio deja de actualizarse</h2><p>Las fichas están en texto simple y se pueden copiar completas. El catálogo también se descarga como <a href="{base}catalogo.csv">CSV</a> y <a href="{base}catalogo.json">JSON</a>. Con esos archivos, cualquier persona puede reconstruirlo.</p></div></main>
<main id="v-etiquetas" data-t="Etiquetas" hidden><div class="etiquetas"><h1>Etiquetas</h1><p>Para imprimir, recortar y guardar junto a cada pieza. Así, quien encuentre la caja también encuentra la ficha.</p><ul>{etiquetas}</ul></div></main>
<footer><p>Las obras de Héctor Ayarza en este archivo se publican bajo licencia <a href="https://creativecommons.org/licenses/by-nc/4.0/deed.es">CC BY-NC 4.0</a>. Las piezas de otros autores llevan sus propios derechos, indicados en cada ficha.</p></footer>
<div id="visor" class="visor" hidden role="dialog" aria-modal="true" aria-label="Imágenes"><img id="visor-img" alt=""><button type="button" id="visor-ant" class="visor-ant" aria-label="Imagen anterior">‹</button><button type="button" id="visor-sig" class="visor-sig" aria-label="Imagen siguiente">›</button><button type="button" id="visor-cerrar" class="visor-cerrar" aria-label="Cerrar">×</button></div>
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
    print(f"Listo: {n} fichas. Siguiente número: {siguiente}.")


if __name__ == "__main__":
    construir()
