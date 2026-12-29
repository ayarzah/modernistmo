{
const $ = i => document.getElementById(i), all = s => [...document.querySelectorAll(s)];
// Catálogo: buscar y filtrar. Sin este script, todas las piezas siguen visibles y enlazadas.
if ($('buscar')) {
  const sel = {tipo: '', decada: ''}, piezas = all('.piezas li');
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const ver = () => {
    const pal = norm($('buscar').value).split(/\s+/).filter(Boolean);
    let n = 0;
    for (const p of piezas) {
      const t = norm(p.dataset.t);
      const ok = (!sel.tipo || p.dataset.tipo === sel.tipo) && (!sel.decada || p.dataset.decada.split(' ').includes(sel.decada)) && pal.every(x => t.includes(x));
      p.hidden = !ok; n += ok;
    }
    $('cuenta').textContent = n + (n === 1 ? ' pieza' : ' piezas');
    $('nada').hidden = n > 0;
    $('limpiar').hidden = !(sel.tipo || sel.decada || pal.length);
    for (const k of ['tipo', 'decada']) all(`button[data-${k}]`).forEach(b => b.setAttribute('aria-pressed', b.dataset[k] === sel[k]));
  };
  for (const k of ['tipo', 'decada']) all(`button[data-${k}]`).forEach(b => b.addEventListener('click', () => { sel[k] = sel[k] === b.dataset[k] ? '' : b.dataset[k]; ver(); if (location.hash.slice(1) && location.hash !== '#inicio') location.hash = 'inicio'; }));
  $('buscar').addEventListener('input', ver);
  $('limpiar').addEventListener('click', () => { sel.tipo = sel.decada = $('buscar').value = ''; ver(); });
  ver();
}
// Nueva ficha: arma el archivo de texto mientras se escribe.
if ($('nueva-f')) {
  const v = k => $('f-' + k).value.trim(), q = s => s ? ' ' + JSON.stringify(s.replace(/\s*\n\s*/g, ' ')) : '';
  const lista = k => ' [' + v(k).split(',').map(s => s.trim()).filter(Boolean).map(s => JSON.stringify(s)).join(', ') + ']';
  // Ubicación, formato y dimensiones solo para originales en papel (la primera opción de Origen).
  const FIS = ['ubicacion', 'formato', 'dimensiones'], fisico = () => $('f-origen').selectedIndex === 1;
  const armar = () => {
    $('f-fisico').hidden = !fisico();
    const id = (v('id').replace(/\D/g, '') || '0').padStart(4, '0');
    const t = '---\n' + ['titulo', 'tipo', 'fecha', 'fecha_obra', 'origen', 'derechos', 'autor', 'papel', 'obra', 'lugar', 'fuente', 'enlace', 'descripcion', 'ubicacion', 'formato', 'dimensiones'].map(k => k + ':' + q(k === 'derechos' ? [v('derechos'), v('derechos-detalle')].filter(Boolean).join(': ') : FIS.includes(k) && !fisico() ? '' : v(k))).join('\n')
      + '\ntemas:' + lista('temas') + '\nimagenes:' + lista('imagenes') + '\npies: []\n---\n' + (v('notas') ? '\n' + v('notas') + '\n' : '');
    $('nombre').textContent = 'items/' + id + '.md'; $('md').textContent = t;
    const falta = !v('titulo'), repo = $('nueva-f').dataset.repo;
    $('copiar').disabled = falta; $('copiar').style.opacity = falta ? .45 : 1;
    $('msg').textContent = falta ? 'Escribe un título para empezar.' : (repo ? 'Pulsa «Crear en GitHub» y, en la página que se abre, el botón verde «Commit changes».' : 'Guárdala con ese nombre en la carpeta items.');
    $('github').hidden = falta || !repo;
    if (repo) $('github').href = 'https://github.com/' + repo + '/new/main/items?filename=' + id + '.md&value=' + encodeURIComponent(t);
  };
  // Obra propia lleva por defecto la licencia del archivo.
  const LIC = 'CC BY-NC 4.0';
  $('f-derechos').addEventListener('change', () => {
    const d = $('f-derechos-detalle');
    if ($('f-derechos').value === 'Obra propia' && !d.value.trim()) d.value = LIC;
    else if ($('f-derechos').value !== 'Obra propia' && d.value.trim() === LIC) d.value = '';
    armar();
  });
  // Lo creado por mí lleva por defecto Obra propia con la licencia del archivo.
  $('f-origen').addEventListener('change', () => {
    if ($('f-origen').value === 'Creado por mí' && !$('f-derechos').value) { $('f-derechos').value = 'Obra propia'; if (!$('f-derechos-detalle').value.trim()) $('f-derechos-detalle').value = LIC; }
    armar();
  });
  $('nueva-f').addEventListener('input', armar);
  $('nueva-f').addEventListener('submit', ev => ev.preventDefault());
  $('copiar').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('md').textContent); $('msg').textContent = 'Copiada. Pégala en ' + $('nombre').textContent + '.'; }
    catch { getSelection().selectAllChildren($('md')); $('msg').textContent = 'No se pudo copiar sola. El texto quedó seleccionado: cópialo con el teclado.'; }
  });
  armar();
}
// Biblioteca: «Solicitar acceso» elige el libro en el formulario; una portada que no carga se cambia por el dibujo.
all('.pedir').forEach(b => b.addEventListener('click', () => {
  $('sol-libro').value = b.dataset.libro; $('solicitar').scrollIntoView({behavior: 'smooth', block: 'start'}); $('sol-nombre').focus({preventScroll: true});
}));
all('[data-pedir]').forEach(a => a.addEventListener('click', () => setTimeout(() => {
  if (!$('solicitar')) return; $('sol-libro').value = a.dataset.pedir; $('solicitar').scrollIntoView({block: 'start'}); $('sol-nombre').focus({preventScroll: true});
}, 50)));
all('.portada img').forEach(img => {
  const cambiar = () => { img.closest('.portada').innerHTML = '<svg viewBox="0 0 200 150" aria-hidden="true"><path class="h" d="M60 16h80v118H60z"/><path class="p" d="M60 16h12v118H60z"/><path d="M84 42h44M84 52h30"/></svg>'; };
  img.addEventListener('error', cambiar); if (img.complete && !img.naturalWidth) cambiar();
});
// Lector de PDF (fichas con documento). Carga PDF.js solo cuando se abre una ficha que lo tiene.
const PDFJS = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/';
let pdfjsListo = null;
const cargarPdfjs = () => pdfjsListo || (pdfjsListo = new Promise((ok, mal) => {
  if (window.pdfjsLib) return ok(window.pdfjsLib);
  const sc = document.createElement('script');
  sc.src = PDFJS + 'pdf.min.js';
  sc.onload = () => { window.pdfjsLib.GlobalWorkerOptions.workerSrc = PDFJS + 'pdf.worker.min.js'; ok(window.pdfjsLib); };
  sc.onerror = mal;
  document.head.append(sc);
}));
const abrirLector = async lec => {
  if (lec.dataset.listo) return;
  lec.dataset.listo = '1';
  const canvas = lec.querySelector('canvas'), aviso = lec.querySelector('.lector-cargando'), pag = lec.querySelector('.lector-pag');
  let doc = null, n = 1, pintando = false, pendiente = null;
  // Cada página del PDF es una página sola. En pantallas anchas se ven de a dos, como un libro abierto,
  // con la portada sola al principio. En pantallas angostas, una página a la vez.
  // En computadora el lector toma el alto de la ventana: el par de páginas cabe entero a la vista.
  const ordenador = () => innerWidth >= 1024 || (innerWidth >= 700 && matchMedia('(hover: hover) and (pointer: fine)').matches);
  const ancha = () => innerWidth >= 700 && lec.querySelector('.lector-hoja').clientWidth >= 560;
  const vista = i => {
    if (!ancha() || i === 1) return [i];
    const izq = i % 2 === 0 ? i : i - 1;
    return izq + 1 <= doc.numPages ? [izq, izq + 1] : [izq];
  };
  try {
    const lib = await cargarPdfjs();
    doc = await lib.getDocument(lec.dataset.pdf).promise;
  } catch {
    aviso.textContent = 'No se pudo abrir el documento aquí. Intenta recargar la página.';
    lec.querySelectorAll('.lector-ant,.lector-sig,.lector-pantalla').forEach(b => b.hidden = true);
    return;
  }
  let actual = [1];
  const pintar = async i => {
    if (pintando) { pendiente = i; return; }
    pintando = true;
    actual = vista(i); n = actual[0];
    const pags = await Promise.all(actual.map(j => doc.getPage(j)));
    const vs = pags.map(p => p.getViewport({scale: 1}));
    const caja = lec.querySelector('.lector-hoja');
    const ancho = Math.max(280, caja.clientWidth), alto = document.fullscreenElement === lec ? innerHeight - 110 : ordenador() ? Math.max(320, innerHeight - 96) : Infinity;
    const anchoTotal = vs.reduce((t, v) => t + v.width, 0), altoMax = Math.max(...vs.map(v => v.height));
    const esc = Math.min(ancho / anchoTotal, alto / altoMax), dpr = devicePixelRatio || 1;
    const vv = pags.map(p => p.getViewport({scale: esc * dpr}));
    const w = Math.floor(vv.reduce((t, v) => t + v.width, 0)), h = Math.floor(Math.max(...vv.map(v => v.height)));
    canvas.width = w; canvas.height = h;
    canvas.style.width = w / dpr + 'px';
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, w, h);
    // PDF.js pinta de blanco todo el lienzo antes de cada página, así que cada página
    // se dibuja aparte y luego se pega en su lugar.
    let x = 0;
    for (let k = 0; k < pags.length; k++) {
      const aparte = document.createElement('canvas');
      aparte.width = Math.floor(vv[k].width); aparte.height = Math.floor(vv[k].height);
      await pags[k].render({canvasContext: aparte.getContext('2d'), viewport: vv[k]}).promise;
      ctx.drawImage(aparte, x, 0);
      x += aparte.width;
    }
    aviso.hidden = true;
    const ult = actual[actual.length - 1];
    pag.textContent = (actual.length > 1 ? 'Páginas ' + n + '-' + ult : 'Página ' + n) + ' de ' + doc.numPages;
    lec.querySelector('.lector-ant').disabled = n <= 1; lec.querySelector('.lector-sig').disabled = ult >= doc.numPages;
    pintando = false;
    if (pendiente !== null) { const j = pendiente; pendiente = null; pintar(j); }
  };
  const ir = d => {
    const j = d > 0 ? actual[actual.length - 1] + 1 : actual[0] - 1;
    if (j >= 1 && j <= doc.numPages) pintar(j);
  };
  lec.querySelector('.lector-ant').addEventListener('click', () => ir(-1));
  lec.querySelector('.lector-sig').addEventListener('click', () => ir(1));
  lec.querySelector('.lector-pantalla').addEventListener('click', () => document.fullscreenElement ? document.exitFullscreen() : lec.requestFullscreen?.());
  lec.querySelector('.lector-pantalla').hidden = !lec.requestFullscreen;
  document.addEventListener('fullscreenchange', () => { lec.querySelector('.lector-pantalla').textContent = document.fullscreenElement === lec ? 'Salir de pantalla completa' : 'Pantalla completa'; pintar(n); });
  addEventListener('keydown', ev => { if (lec.closest('main').hidden || /input|textarea|select/i.test(ev.target.tagName)) return; if (ev.key === 'ArrowLeft') ir(-1); else if (ev.key === 'ArrowRight') ir(1); });
  let x0 = null;
  canvas.addEventListener('touchstart', ev => { x0 = ev.touches[0].clientX; }, {passive: true});
  canvas.addEventListener('touchend', ev => { if (x0 === null) return; const dx = ev.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) ir(dx < 0 ? 1 : -1); x0 = null; });
  let t = null; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => !lec.closest('main').hidden && pintar(n), 200); });
  pintar(1);
};
const verLectores = () => all('main:not([hidden]) .lector').forEach(abrirLector);
addEventListener('hashchange', () => setTimeout(verLectores, 0));

// Vistas: cada sección se abre por su dirección (#pieza-0001, #nueva, …).
const vistas = all('main');
const ir = () => { const k = location.hash.slice(1) || 'inicio', m = $('v-' + k) || vistas[0]; vistas.forEach(x => x.hidden = x !== m); document.title = m.dataset.t === 'Modernistmo' ? 'Modernistmo' : m.dataset.t + ' · Modernistmo'; const seccion = m.id.startsWith('v-libro-') ? 'biblioteca' : m.id.startsWith('v-pieza-') ? 'inicio' : m.id.slice(2); all('header a').forEach(a => a.hash === '#' + seccion ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); scrollTo(0, 0); };
addEventListener('hashchange', ir); ir(); verLectores();

// Visor de imágenes a pantalla completa: flechas, teclado y gesto de deslizar.
{
  const visor = $('visor');
  if (visor) {
    let fotos = [], pies = [], i = 0, antes = null, x0 = null;
    const mostrar = () => { $('visor-img').src = fotos[i]; $('visor-pie').textContent = pies[i] || ''; $('visor-pie').hidden = !pies[i]; $('visor-ant').hidden = $('visor-sig').hidden = fotos.length < 2; };
    const mover = d => { i = (i + d + fotos.length) % fotos.length; mostrar(); };
    const cerrar = () => { visor.hidden = true; $('visor-img').removeAttribute('src'); document.body.style.overflow = ''; if (antes) antes.focus(); };
    all('.galeria .ver').forEach(b => b.addEventListener('click', () => {
      const grupo = [...b.closest('.galeria').querySelectorAll('.ver img')];
      fotos = grupo.map(im => im.currentSrc || im.src); pies = grupo.map(im => im.closest('.ver').dataset.pie || ''); i = grupo.indexOf(b.querySelector('img'));
      antes = b; visor.hidden = false; document.body.style.overflow = 'hidden'; mostrar(); $('visor-cerrar').focus();
    }));
    $('visor-ant').addEventListener('click', () => mover(-1));
    $('visor-sig').addEventListener('click', () => mover(1));
    $('visor-cerrar').addEventListener('click', cerrar);
    visor.addEventListener('click', ev => { if (ev.target === visor) cerrar(); });
    addEventListener('keydown', ev => {
      if (visor.hidden) return;
      if (ev.key === 'Escape') cerrar(); else if (ev.key === 'ArrowLeft') mover(-1); else if (ev.key === 'ArrowRight') mover(1);
    });
    visor.addEventListener('touchstart', ev => { x0 = ev.touches[0].clientX; }, {passive: true});
    visor.addEventListener('touchend', ev => { if (x0 === null) return; const dx = ev.changedTouches[0].clientX - x0; if (Math.abs(dx) > 40) mover(dx < 0 ? 1 : -1); x0 = null; });
    addEventListener('hashchange', () => { if (!visor.hidden) cerrar(); });
  }
}
}
