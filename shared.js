// Código comum a todas as páginas: vocabulário (países, bandeiras, níveis),
// grelha XYZ, URLs dos dados, formatação e avisos. Nada de Leaflet nem de
// estado de página.

// Códigos de país por ordem de apresentação. Acrescentar um país é acrescentar
// aqui + a bandeira em BANDEIRA_PATHS; o resto (toggles, tabelas, pills) lê
// destas tabelas em vez de ter a lista escrita à mão.
const PAIS_NOME = {
  PT: 'Portugal',
  ES: 'Espanha',
  AD: 'Andorra',
  DE: 'Alemanha',
  MA: 'Marrocos',
  // resto da Europa (nomes pt, Natural Earth): só para dar nome a um país
  // DETETADO por contorno num square sem dados de região (ver classify.py).
  // Sem bandeira própria em BANDEIRA_PATHS -> bandeiraSvg devolve uma genérica.
  AL: 'Albânia', AT: 'Áustria', AX: 'Åland', BA: 'Bósnia e Herzegovina',
  BE: 'Bélgica', BG: 'Bulgária', BY: 'Bielorrússia', CH: 'Suíça',
  CZ: 'Chéquia', DK: 'Dinamarca', EE: 'Estónia', FI: 'Finlândia',
  FO: 'Ilhas Feroe', FR: 'França', GB: 'Reino Unido', GG: 'Guernsey',
  GR: 'Grécia', HR: 'Croácia', HU: 'Hungria', IE: 'República da Irlanda',
  IM: 'Ilha de Man', IS: 'Islândia', IT: 'Itália', JE: 'Jersey',
  LI: 'Liechtenstein', LT: 'Lituânia', LU: 'Luxemburgo', LV: 'Letónia',
  MC: 'Mónaco', MD: 'Moldávia', ME: 'Montenegro', MK: 'Macedónia do Norte',
  MT: 'Malta', NL: 'Países Baixos', NO: 'Noruega', PL: 'Polónia',
  RO: 'Roménia', RS: 'Sérvia', RU: 'Rússia', SE: 'Suécia',
  SI: 'Eslovénia', SK: 'Eslováquia', SM: 'San Marino', UA: 'Ucrânia',
  VA: 'Vaticano', XK: 'Kosovo',
};

// Interior do <svg> de cada bandeira, sempre no mesmo viewBox 15x11, o tamanho
// final é escolhido por quem chama (o index usa 15x11, o club 13x10).
// SVG e não emoji (🇵🇹/🇪🇸) de propósito: o emoji depende da fonte do sistema e
// em vários ambientes (Linux/Chrome headless, algumas versões mobile) cai para
// as letras "PT"/"ES". Simplificadas, sem brasão, servem para identificar o
// país num relance, não para serem exactas.
const BANDEIRA_PATHS = {
  PT: '<rect width="15" height="11" fill="#da020e"/><rect width="6" height="11" fill="#046a38"/><circle cx="6" cy="5.5" r="2" fill="#ffd400"/>',
  ES: '<rect width="15" height="11" fill="#aa151b"/><rect y="2.75" width="15" height="5.5" fill="#f1bf00"/>',
  AD: '<rect width="15" height="11" fill="#fcdd09"/><rect width="5" height="11" fill="#0018a8"/><rect x="10" width="5" height="11" fill="#d50032"/>',
  DE: '<rect width="15" height="3.67" y="0" fill="#000000"/><rect width="15" height="3.67" y="3.67" fill="#dd0000"/><rect width="15" height="3.67" y="7.33" fill="#ffce00"/>',
  MA: '<rect width="15" height="11" fill="#c1272d"/><polygon points="7.5,2.5 8.2,4.53 10.35,4.57 8.64,5.87 9.26,7.93 7.5,6.7 5.74,7.93 6.36,5.87 4.65,4.57 6.8,4.53" fill="#006233"/>',
};

function bandeiraSvg(cc, largura, altura) {
  // país sem bandeira própria (detetado por contorno): pendão cinzento
  // genérico, para aparecer na mesma com "sem dados por região".
  const inner = BANDEIRA_PATHS[cc]
    || '<rect width="15" height="11" fill="#3a3550"/><rect x="1" y="1" width="13" height="9" fill="none" stroke="#5a5478" stroke-width="1"/>';
  return `<svg width="${largura}" height="${altura}" viewBox="0 0 15 11" class="bandeira">${inner}</svg>`;
}

// Tabela de bandeiras já dimensionada, para quem só quer indexar por código.
function bandeiras(largura, altura) {
  const t = {};
  for (const cc of Object.keys(BANDEIRA_PATHS)) t[cc] = bandeiraSvg(cc, largura, altura);
  return t;
}

// Nomes neutros dos três níveis: "distrito/concelho" só serve em Portugal.
const NIVEL_LABEL = { pais: 'País', regiao: 'Região', zona: 'Zona' };

// Slug de uma região, igual ao pipeline/slugs.py::slugify (NFKD, sem acentos,
// minúsculas, não-alfanumérico -> "-"). Tem de bater certo com os nomes dos
// ficheiros lugares/<key>.html gerados no build.
function slugify(s) {
  return String(s).normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
}

// URL da página de um lugar. Espelha o pipeline/regioes.py::key_de:
//   PT           c-<slug> (concelho) / d-<slug> (distrito), sem cc (os
//                bookmarks e os links antigos já assim, não mudam)
//   país         pais-<ccl>
//   estrangeiro  <ccl>-r-<slug> (nível 2) / <ccl>-z-<slug> (nível 3)
// `cc` é opcional: sem ele assume PT.
function regiaoHref(nivel, nome, cc) {
  cc = (cc || 'PT').toUpperCase();
  if (nivel === 'pais') return `lugares/pais-${cc.toLowerCase()}.html`;
  if (cc === 'PT') return `lugares/${nivel === 'concelho' ? 'c' : 'd'}-${slugify(nome)}.html`;
  const p = (nivel === 'zona' || nivel === 'concelho' || nivel === 'municipio') ? 'z' : 'r';
  return `lugares/${cc.toLowerCase()}-${p}-${slugify(nome)}.html`;
}

// --- primitivas de render partilhadas ---

// Cores de identidade dos atletas. Fonte em runtime: data/membros_cores.json,
// que carregarCores() funde em CORES. Este objecto é o fallback offline E a
// única lista do plantel escrita à mão que resta no front-end: as páginas
// derivam os nomes de club.json / club_regioes.json (que os têm por ordem de
// bit) e só caem aqui quando não há rede.
const COR_FALLBACK = {
  'Zé': '#f0476f', 'Xeira': '#9c46d8', 'Carolina': '#c99a00',
  'Inês S.': '#b8e04a', 'Pedro': '#2f5fd0',
};
let CORES = { ...COR_FALLBACK };
const cor = n => CORES[n] || '#7d8598';

// funde membros_cores.json em CORES. Falha em silêncio: fica o fallback.
async function carregarCores(url, opts) {
  try {
    const r = await fetch(url, opts);
    if (r.ok) { const j = await r.json(); CORES = { ...COR_FALLBACK, ...(j.cores || {}) }; }
  } catch (e) { /* offline: fallback */ }
}

const esc = s => String(s).replace(/[&<>"]/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// número em pt-PT; null/undefined -> "·", não "0".
const nfmt = n => (n == null ? '·' : n.toLocaleString('pt-PT'));

// Ordena linhas pela coluna `col` ({num, val}) e `sort.dir`. Numéricas: null
// vai para o fim em desc; `desempate(a, b)` (opcional) resolve os empates.
function sortBy(linhas, col, sort, desempate) {
  const dir = sort.dir === 'asc' ? 1 : -1;
  return [...linhas].sort((a, b) => {
    let va = col.val(a), vb = col.val(b);
    if (col.num) {
      va = va == null ? -Infinity : va;
      vb = vb == null ? -Infinity : vb;
      return (va - vb) * dir || (desempate ? desempate(a, b) : 0);
    }
    return String(va).localeCompare(String(vb), 'pt') * dir;
  });
}

// quadrado de cor do atleta (.tile do site.css)
const tile = n => `<span class="tile" style="background:${cor(n)}"></span>`;

// link para o perfil do atleta. O ../ entra sozinho a partir de atletas/ ou
// lugares/ (mesmo teste do nav.js: não conta segmentos, aguenta o prefixo do
// repo no GitHub Pages).
const atl = n => `<a class="atl" href="${/\/(atletas|lugares)\//.test(location.pathname) ? '../' : ''}atletas/${slugify(n)}.html">${esc(n)}</a>`;

// --- ganhos por região (perfil e diário) ---
// Etiquetas de crescimento: yardinho e übersquadratinho só aparecem no dia em
// que crescem. As chaves são também os únicos campos de daily_gains.json, além
// de squadratinhos, que a UI lê (os antigos, ex. backyards, ficam de fora).
const ETIQUETA_GANHO = { yardinho: 'yardinho', ubersquadratinho: 'übersquadratinho' };

const _UP = /\/(atletas|lugares)\//.test(location.pathname) ? '../' : '';

// {nome: n} -> chips, maior primeiro. Distrito e concelho ligam à página do
// lugar; o país (estrangeiro, sem página) fica num span tracejado.
function chipsRegioes(o, nivel) {
  return Object.entries(o || {}).sort((a, b) => b[1] - a[1]).map(([nome, n]) => nivel === 'pais'
    ? `<span class="gan-pais">${esc(PAIS_NOME[nome] || nome)} <b>+${n}</b></span>`
    : `<a class="gan-chip" href="${_UP}${regiaoHref(nivel, nome)}">${esc(nome)} <b>+${n}</b></a>`).join('');
}

// Onde caiu um "+N" de squadratinhos (`reg` = {concelho, distrito, pais}).
// Completo: distrito primeiro, concelhos na linha muda por baixo. `curto`
// (diário): só concelhos. Em ambos o país e o resíduo sem classificação.
function ganhoDetalhe(reg, total, curto) {
  const soma = o => Object.values(o || {}).reduce((s, n) => s + n, 0);
  const resid = total - soma(reg.distrito) - soma(reg.pais);
  const fim = chipsRegioes(reg.pais, 'pais')
    + (resid > 0 ? `<span class="gan-resid">+${resid} sem classificação</span>` : '');
  if (curto) return `<div class="gan-linha">${chipsRegioes(reg.concelho, 'concelho')}${fim}</div>`;
  let h = `<div class="gan-linha">${chipsRegioes(reg.distrito, 'distrito')}${fim}</div>`;
  if (soma(reg.concelho)) {
    h += `<div class="gan-linha gan-sub">concelhos: ${chipsRegioes(reg.concelho, 'concelho')}</div>`;
  }
  return h;
}

// --- resumo por atleta (índice dos perfis) ---
// Trabalha sobre data/atletas/<slug>.json (ganhos_diarios já com as regiões,
// as mesmas linhas que o perfil mostra e que vêm de daily_gains.json +
// gains_regioes.json, correcções incluídas). Funções puras: `hoje` é um
// "AAAA-MM-DD" (hojeLisboa()) para se poderem testar com datas fixas.

// "AAAA-MM-DD" do dia de calendário em Europe/Lisbon.
function hojeLisboa(agora) {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Europe/Lisbon', year: 'numeric', month: '2-digit', day: '2-digit',
  }).format(agora || new Date());
}

// dias de calendário de `a` até `b` (b - a), ambos "AAAA-MM-DD"
function diasEntre(a, b) {
  return Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / 864e5);
}

// Onde caiu um dia de ganho: o sítio com mais squadratinhos nesse dia
// (concelhos de PT e países estrangeiros, os mesmos que o Diário mostra) e
// quantos outros sítios tocou. null se o dia não tem regiões.
function localDoGanho(reg) {
  const sitios = [];
  Object.entries((reg && reg.concelho) || {}).forEach(([nome, n]) => sitios.push([nome, n]));
  Object.entries((reg && reg.pais) || {}).forEach(([cc, n]) => sitios.push([PAIS_NOME[cc] || cc, n]));
  if (!sitios.length) return null;
  sitios.sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'pt'));
  return { nome: sitios[0][0], outros: sitios.length - 1 };
}

// {total, g7, ultimo: {data, local} | null}. g7 = soma dos dias com ganho
// (> 0) nos 7 dias de calendário até `hoje` inclusive; um dia líquido <= 0 (re-scan) não é ganho.
function resumoAtleta(dados, hoje) {
  const dias = (dados.ganhos_diarios || []).filter(d => (d.squadratinhos || 0) > 0);
  const g7 = dias.filter(d => d.data <= hoje && diasEntre(d.data, hoje) < 7)
    .reduce((s, d) => s + d.squadratinhos, 0);
  const ult = dias.reduce((m, d) => (!m || d.data > m.data ? d : m), null);
  return {
    nome: dados.nome, slug: dados.slug,
    total: (dados.totais || {}).squadratinhos || 0,
    g7,
    ultimo: ult ? { data: ult.data, local: localDoGanho(ult.regioes) } : null,
  };
}

// "Último ganho há 3 dias em Rio Maior +2" (texto simples)
function fraseUltimoGanho(ultimo, hoje) {
  if (!ultimo) return 'Sem ganhos registados';
  const n = Math.max(0, diasEntre(ultimo.data, hoje));
  const quando = n === 0 ? 'hoje' : n === 1 ? 'ontem' : `há ${n} dias`;
  const l = ultimo.local;
  return `Último ganho ${quando}` + (l ? ` em ${l.nome}` + (l.outros ? ` +${l.outros}` : '') : '');
}

// mais ganhos nos últimos 7 dias primeiro; empate: maior total; depois o nome
function ordenarResumos(resumos) {
  return [...resumos].sort((a, b) => b.g7 - a.g7 || b.total - a.total
    || String(a.nome).localeCompare(String(b.nome), 'pt'));
}

// tira de quota: `frac` (0..1) -> N células na cor `corHex`, comparáveis em
// comprimento dentro do mesmo grupo. NÃO é magnitude (o número mono leva
// isso). `n` = máximo de células.
function tira(corHex, frac, n) {
  n = n || 16;
  const cheias = frac > 0 ? Math.max(1, Math.min(n, Math.round(frac * n))) : 0;
  return `<span class="tira" style="color:${corHex}">${'<i></i>'.repeat(cheias)}</span>`;
}

// --- datas ---
// Formato único do site: "6 set 2026" (dia sem zero, mês abreviado em
// minúsculas, ano). A linha "Actualizado" mantém a hora: "8 set 2026, 00:11 UTC"
// (sem segundos). Tudo UTC, como os campos `gerado`/`atualizado` dos JSON.
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

function fmtData(iso) {
  const p = String(iso || '').slice(0, 10).split('-');
  if (p.length !== 3) return String(iso || '');
  return `${+p[2]} ${MESES[+p[1] - 1]} ${p[0]}`;
}

// "AAAA-MM-DDTHH:MM:SSZ" -> "8 set 2026, 00:11 UTC"
function fmtDataHora(ts) {
  const m = String(ts || '').match(/^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})/);
  if (!m) return String(ts || '').replace('T', ' ').replace('Z', ' UTC');
  return `${fmtData(m[1])}, ${m[2]}:${m[3]} UTC`;
}

// lat/lng -> tile x/y da grelha XYZ, para um dado zoom. Mesma convenção do
// pipeline (pipeline/kml_parse.py lonlat_to_tile), se um dia divergirem, os
// squares desenhados deixam de bater com os capturados.
function lonlatParaTile(lat, lng, zoom) {
  const n = Math.pow(2, zoom);
  const rad = lat * Math.PI / 180;
  return [
    Math.floor((lng + 180) / 360 * n),
    Math.floor((1 - Math.asinh(Math.tan(rad)) / Math.PI) / 2 * n),
  ];
}

// canto noroeste de um tile -> [lat, lon]. Inverso do lonlatParaTile.
function tileNoroeste(x, y, z) {
  const n = Math.pow(2, z);
  return [
    Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI,
    x / n * 360 - 180,
  ];
}

// --- URLs dos dados ---
// Em produção os JSON dinâmicos lêem-se da branch `data` via
// raw.githubusercontent (sem rebuild do Pages, ver fetch-map-data.yml); em
// localhost/ficheiro lêem-se da cópia local em data/ (feita com
// `git checkout origin/data -- data/`), para dar para testar sem publicar.
// O membros_cores.json e o adjacency.json vivem no `main`.
const _RAW = 'https://raw.githubusercontent.com/JustAnotherDud/squadrats-club/';
const _LOCAL = ['localhost', '127.0.0.1', ''].includes(location.hostname);
const _DATA_LOCAL = (/\/(atletas|lugares)\//.test(location.pathname) ? '../' : '') + 'data/';
const NC = { cache: 'no-cache' };  // revalida sempre (304 quando não mudou)

// ficheiro regenerado pelo cron (branch `data`): club.json, stats.json,
// events.json, club_regioes.json, regioes_index.json, daily_gains.json,
// gains_regioes.json, tile_info_*.json, trophies.json, suggestions.json,
// atletas/<slug>.json, regioes/<key>.json.
const dadosUrl = nome => _LOCAL ? _DATA_LOCAL + nome : _RAW + 'data/data/' + nome;
// ficheiro estático do `main`: membros_cores.json, adjacency.json.
const mainUrl = nome => _LOCAL ? _DATA_LOCAL + nome : _RAW + 'main/data/' + nome;

// --- carregamento de dados com erro sempre visível ---
// fetch + .json() que lança sempre em falha (rede ou status != 2xx). Quem
// chama mostra o erro com mostrarErroDados().
async function carregarJson(url, opts) {
  const nome = url.split('/').pop();
  let r;
  try {
    r = await fetch(url, opts || NC);
  } catch (e) {
    throw new Error(`sem rede (${nome})`);
  }
  if (!r.ok) throw new Error(`${r.status} (${nome})`);
  return r.json();
}

// Mensagem única de "não deu para carregar", no elemento indicado (ou no
// <main>, ou no <body>). Formato igual em todas as páginas.
function mostrarErroDados(alvo, e) {
  const el = alvo || document.querySelector('main') || document.body;
  const detalhe = e && e.message ? ` (${esc(String(e.message))})` : '';
  el.innerHTML = `<p class="erro-dados">Não consegui carregar os dados${detalhe}. `
    + `Tenta recarregar a página. Se persistir, o pipeline pode estar em baixo: `
    + `vê o <a href="https://github.com/JustAnotherDud/squadrats-club/actions">estado das corridas</a>.</p>`;
}

// --- barras de aviso no topo ---
// Insere uma barra logo a seguir à navbar sticky (o fluxo põe-na nos 46px
// certos e o sticky segura-a lá; antes da navbar no DOM sobrepunham-se). Sem
// navbar (analise.html) ou navbar em overlay (club.html): fixa no topo. As
// barras empilham por ordem de inserção.
function _barraTopo(el) {
  const nav = document.getElementById('site-nav');
  const antes = document.getElementById('aviso-stale');
  if (nav && document.body.dataset.nav !== 'overlay') {
    (antes || nav).after(el);
  } else {
    el.classList.add('overlay');
    document.body.insertBefore(el, (antes && antes.nextSibling) || document.body.firstChild);
    _empilharOverlay();
  }
}

// Barras em overlay (position:fixed) ficam por baixo da navbar, nunca por
// cima: antes cobriam-na (top:0, z-index acima) e não dava para mudar de
// separador enquanto o aviso estava visível. Empilham umas sob as outras e
// publicam a altura total em --aviso-h, para a página empurrar o que está
// no topo (club.html: #topbar).
function _empilharOverlay() {
  const nav = document.getElementById('site-nav');
  let y = nav ? nav.offsetHeight : 0;
  for (const b of document.querySelectorAll('#aviso-stale.overlay, #aviso-classificar.overlay')) {
    b.style.top = y + 'px';
    y += b.offsetHeight;
  }
  document.documentElement.style.setProperty('--aviso-h',
    (y - (nav ? nav.offsetHeight : 0)) + 'px');
}
if (typeof window !== 'undefined') window.addEventListener('resize', _empilharOverlay);

// Se o snapshot tem mais de DADOS_VELHOS_H horas, o trigger pode ter falhado e
// os números estão a mostrar o dia anterior com ar de frescos.
// O trigger externo (cron-job.org) corre de 2 em 2 h, pontual. 5 h são duas
// corridas falhadas seguidas (2 h + 2 h + folga para a duração do run), por
// isso um atraso isolado não acende o aviso, mas duas falhas sim. Antes do
// trigger externo eram 14 h, porque o cron nativo do GitHub chegava a ~12,5 h
// entre corridas (nov 2026).
const DADOS_VELHOS_H = 5;
function avisoDadosVelhos(iso) {
  const antigo = document.getElementById('aviso-stale');
  if (antigo) { antigo.remove(); _empilharOverlay(); }
  if (!iso) return false;
  const h = (Date.now() - Date.parse(iso)) / 3.6e6;
  if (!(h > DADOS_VELHOS_H)) return false;
  const el = document.createElement('div');
  el.id = 'aviso-stale';
  el.textContent = `⚠ Os dados têm mais de ${DADOS_VELHOS_H} h. O pipeline pode não `
    + `ter corrido, e os números aqui podem estar a repetir o dia anterior. `
    + `Última actualização há ~${h.toFixed(0)} h.`;
  _barraTopo(el);
  return true;
}

// --- aviso de squares por classificar ---
// O pipeline avisa quando alguém foi a um sítio que precisa de trabalho
// manual (clip_misses = fora do recorte de 10 km; sem_dados_regiao = país
// sem geometria de região), mas só nos logs do Actions. Isto torna-o visível
// a quem abre o site. `avisos` vem de club_regioes.json.avisos (classify_club.py).
function avisoPorClassificar(avisos) {
  const antigo = document.getElementById('aviso-classificar');
  if (antigo) { antigo.remove(); _empilharOverlay(); }
  avisos = avisos || {};
  const partes = [];
  const total = o => Object.values(o || {}).reduce((s, n) => s + n, 0);
  const lista = o => Object.entries(o || {}).map(([cc, n]) => `${cc} ${n}`).join(', ');
  const nClip = total(avisos.clip_misses), nSem = total(avisos.sem_dados_regiao);
  if (nClip) partes.push(`${lista(avisos.clip_misses)} fora do recorte de 10 km`);
  if (nSem) partes.push(`${lista(avisos.sem_dados_regiao)} num país sem dados de região`);
  if (!partes.length) return false;
  const el = document.createElement('div');
  el.id = 'aviso-classificar';
  el.textContent = `⚠ ${nClip + nSem} squadratinho${nClip + nSem === 1 ? '' : 's'} por `
    + `classificar (${partes.join('; ')}). Falta trabalho manual no pipeline. `
    + `Ver o README e o `;
  const a = document.createElement('a');
  a.href = 'https://github.com/JustAnotherDud/squadrats-club/actions';
  a.textContent = 'estado das corridas';
  el.append(a, document.createTextNode('.'));
  _barraTopo(el);
  return true;
}

// --- eventos regionais (events.json) ---------------------------------------
// Entrada: {data, nivel, cc, regiao, quem, partes: [{tipo, sobre?, valores?}], contagem}
// com as partes por esta ordem: primeira_presenca, marco, ultrapassagem,
// novo_lider. Usado pelo historico.html e pelas páginas de lugar.
const ICO_EVENTO = { novo_lider: '👑', ultrapassagem: '⇅', marco: '🚩', primeira_presenca: '📍' };
const _FORTE = ['novo_lider', 'ultrapassagem', 'marco', 'primeira_presenca'];  // mais forte primeiro
const ATLETAS_FEM = ['Carolina', 'Inês S.'];  // para o artigo (o/a, ao/à); os outros: masculino

// Legenda dos ícones (<details class="legenda">), uma só para o histórico e as
// páginas de lugar, por ordem de força. `aqui` = página de uma região (frases
// sem o nome da região); `extra` = linhas a acrescentar (HTML de <span>).
function legendaEvento(aqui, extra) {
  const reg = aqui ? 'desta região' : 'da região';
  return `<details class="legenda">
    <summary>${_FORTE.map(t => ICO_EVENTO[t]).join(' ')} <span class="lg-q">o que significam</span></summary>
    <div class="lg-corpo">
      <span>Uma linha por atleta ${aqui ? '' : 'e região '}em cada dia; o ícone é o do movimento mais forte:</span>
      <span>${ICO_EVENTO.novo_lider} <b>nova liderança</b> ${reg} (tirou o 1.º lugar a alguém)</span>
      <span>${ICO_EVENTO.ultrapassagem} <b>ultrapassagem</b> (superou alguém fora do topo)</span>
      <span>${ICO_EVENTO.marco} <b>marco</b> de squadratinhos ${aqui ? '' : 'na região '}(25/50/100/…)</span>
      <span>${ICO_EVENTO.primeira_presenca} <b>primeira presença</b> ${aqui ? 'de um atleta aqui' : 'numa região que já tinha outro atleta'}</span>
      <span><b>(26 vs 12)</b>: squadratinhos do atleta contra os do rival mais próximo que superou; sem ultrapassagem, <b>agora N</b> é o total dele ${aqui ? 'aqui' : 'na região'}</span>
      ${extra || ''}
    </div>
  </details>`;
}

// ícone da parte mais forte da entrada
const icoEvento = e => ICO_EVENTO[_FORTE.find(t => e.partes.some(p => p.tipo === t))] || '';

// a entrada envolve o atleta? (é `quem` ou foi superado/destronado)
const eventoDe = (e, atleta) => e.quem === atleta ||
  e.partes.some(p => p.sobre && [].concat(p.sobre).includes(atleta));

// "a, b e c"
const _juntar = xs => xs.length < 2 ? xs.join('')
  : xs.slice(0, -1).join(', ') + ' e ' + xs[xs.length - 1];

// Frase (HTML) de uma entrada. `f.atleta(nome)` e `f.regiao(nivel, nome)` dão o
// HTML de cada nome (f.regiao pode ser null: página da própria região, que não
// repete o nome). A região aparece uma vez, na estreia ou, se esta não existir,
// logo a seguir à 1.ª parte. A contagem vem no fim, uma só vez.
function fraseEvento(e, f) {
  const art = (n, m, fem) => (ATLETAS_FEM.includes(n) ? fem : m);
  const reg = f.regiao ? f.regiao(e.nivel, e.regiao) : null;
  const textos = e.partes.map(p => {
    if (p.tipo === 'primeira_presenca')
      return `estreou-se ${reg ? 'em ' + reg : 'aqui'}${e.partes.length === 1 ? ` com <span class="num">${nfmt(e.contagem)}</span>` : ''}`;
    if (p.tipo === 'marco') return `passou os <b>${nfmt(p.valores[0])}</b>`;
    if (p.tipo === 'ultrapassagem')
      return 'superou ' + _juntar(p.sobre.map(n => `${art(n, 'o', 'a')} ${f.atleta(n)}`));
    if (p.tipo === 'novo_lider')
      return `tirou a liderança ${art(p.sobre, 'ao', 'à')} ${f.atleta(p.sobre)}`;
    return '';
  });
  if (e.partes[0].tipo !== 'primeira_presenca' && reg) textos[0] += ' em ' + reg;

  // rival: o ex-líder (novo_lider) ou, nas ultrapassagens, o superado com mais
  // squadratinhos no fim do dia (o mais próximo)
  const sup = e.partes.filter(p => p.sobre).pop();
  const fim = sup
    ? ` <span class="num">(${nfmt(e.contagem)} vs ${nfmt(Math.max(...sup.valores))})</span>`
    : (e.partes.length === 1 && e.partes[0].tipo === 'primeira_presenca' ? ''
      : `, <span class="num">agora ${nfmt(e.contagem)}</span>`);
  return `${f.atleta(e.quem)} ${_juntar(textos)}${fim}`;
}
