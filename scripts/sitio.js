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
      const ok = (!sel.tipo || p.dataset.tipo === sel.tipo) && (!sel.decada || p.dataset.decada === sel.decada) && pal.every(x => t.includes(x));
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
  const armar = () => {
    const id = (v('id').replace(/\D/g, '') || '0').padStart(4, '0');
    const t = '---\n' + ['titulo', 'fecha', 'tipo', 'autor', 'lugar', 'descripcion', 'procedencia', 'formato', 'dimensiones', 'derechos', 'ubicacion', 'enlace'].map(k => k + ':' + q(k === 'derechos' ? [v('derechos'), v('derechos-detalle')].filter(Boolean).join(': ') : v(k))).join('\n')
      + '\ntemas:' + lista('temas') + '\nimagenes:' + lista('imagenes') + '\n---\n' + (v('notas') ? '\n' + v('notas') + '\n' : '');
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
  $('nueva-f').addEventListener('input', armar);
  $('nueva-f').addEventListener('submit', ev => ev.preventDefault());
  $('copiar').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText($('md').textContent); $('msg').textContent = 'Copiada. Pégala en ' + $('nombre').textContent + '.'; }
    catch { getSelection().selectAllChildren($('md')); $('msg').textContent = 'No se pudo copiar sola. El texto quedó seleccionado: cópialo con el teclado.'; }
  });
  armar();
}
// Vistas: cada sección se abre por su dirección (#pieza-0001, #nueva, …).
const vistas = all('main');
const ir = () => { const k = location.hash.slice(1) || 'inicio', m = $('v-' + k) || vistas[0]; vistas.forEach(x => x.hidden = x !== m); document.title = m.dataset.t === 'Modernistmo' ? 'Modernistmo' : m.dataset.t + ' · Modernistmo'; all('header a').forEach(a => a.hash === '#' + m.id.slice(2) ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); scrollTo(0, 0); };
addEventListener('hashchange', ir); ir();
}
