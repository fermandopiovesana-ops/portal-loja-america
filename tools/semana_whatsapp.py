"""Card "A semana na história da América" — usado nos dias sem acontecimento próprio.

Abre o portal localmente, usa as mesmas regras do pop-up (hojeItens/hojePeso) para cada dia da semana
(segunda a domingo) e escolhe só os acontecimentos mais relevantes (padrão: 4; no máximo 3 por dia), deixando de fora os dias que já tiveram
card diário publicado (site/hoje/AAAA-MM-DD.jpg) e os fatos já enviados em cards "A semana" anteriores da
mesma semana (meta semana:alvos de site/hoje/semana-AAAA-MM-DD.html); --todos inclui todos.
Monta um cartão no estilo do pop-up, com arte alusiva (foto do marco principal ou emblema pelo tema e as datas
da semana), fotografa em 1080 px e grava um JPG (não vai para site/, não é publicado).
Imprime um JSON com os textos. Semana sem nenhum acontecimento: {"tem": false}.

Uso: python3 tools/semana_whatsapp.py [AAAA-MM-DD] [--saida arquivo.jpg] [--max N] [--todos] [--publicar] [--incluir ALVO ...]
     --incluir ano-AAAA:mc-<id> (ou :at-<i>) põe esse fato como item secundário, mesmo em dia já enviado
     --publicar grava site/hoje/semana-AAAA-MM-DD.jpg e .html (página com Compartilhar no WhatsApp; guarda 7 dias)
     (data padrão: hoje em São Paulo; saída padrão: <tmp>/semana-AAAA-MM-DD.jpg)
"""
import datetime as dt, functools, http.server, json, os, re, socketserver, sys, tempfile, threading
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE = os.path.join(RAIZ, 'site')
PORTAL = 'https://memoria-loja-america.pages.dev'
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro',
         'novembro', 'dezembro']
SEMANA = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']

# título da capa quando o fato é uma ata: sem CAIXA ALTA (exceto siglas), sem notas do índice entre colchetes ou
# parêntese cortado, e sem repetir o ano se ele já está no tipo da ata
JS_TITULO = '''(tp, ano) => {
  const siglas=new Set(['GO','GOB','GOSP','FEB','RR','VV','LL']);
  let s=tp.replace(/\\s*\\[[^\\]]*\\]/g,'').replace(/\\s*\\([^)]*$/,'')
    .replace(/(^|\\s)([A-ZÀ-Ú])(?=\\s(?:\\d|[A-ZÀ-Ú]{3,}(?![a-zà-ú])))/g,(m,e,l)=>e+l.toLowerCase())
    .replace(/[A-ZÀ-Ú]{2,}(?![a-zà-ú])/g,w=>siglas.has(w)?w:w==='LOJA'?'Loja':w.toLowerCase()).trim();
  s=s?s[0].toUpperCase()+s.slice(1):'Sessão';
  return s.includes(String(ano))?s:s+' de '+ano;
}'''

JS_COLETA = '''([dias, maxN, ja, forca, diasTodos]) => {
  const titulo=''' + JS_TITULO + ''';
  const out=[], jaS=new Set(ja||[]), fS=new Set(forca||[]);
  for(const [dd,mm,ds] of dias){
    hojeItens(dd,mm,[]).forEach(o=>{if(o.k==='v')return;
      const alvo=o.k==='m'?`ano-${o.ano}:mc-${o.m.id}`:`ano-${o.ano}:at-${o.a.i}`;
      if(!jaS.has(alvo)&&!fS.has(alvo))out.push({o,dd,mm,ds,peso:-o.s})});
  }
  const total=out.length, nd=new Set(out.map(x=>x.dd+'/'+x.mm)).size;
  const porPeso=[...out].sort((a,b)=>b.peso-a.peso||a.o.ano-b.o.ano), esc_=[], cont={};
  for(const x of porPeso){const k=x.dd+'/'+x.mm;if((cont[k]||0)>=3)continue;cont[k]=(cont[k]||0)+1;esc_.push(x);if(esc_.length>=maxN)break}
  /* --incluir: fatos escolhidos à mão entram como itens secundários, mesmo em dia com card diário */
  for(const [dd,mm,ds] of (diasTodos||[]))hojeItens(dd,mm,[]).forEach(o=>{if(o.k==='v')return;
    const alvo=o.k==='m'?`ano-${o.ano}:mc-${o.m.id}`:`ano-${o.ano}:at-${o.a.i}`;
    if(fS.has(alvo)&&!esc_.some(x=>x.o===o||(x.dd===dd&&x.mm===mm&&x.o.ano===o.ano&&(x.o.m||x.o.a)===(o.m||o.a))))esc_.push({o,dd,mm,ds,peso:-o.s})});
  const capa=esc_[0], capaX=capa;
  const um=x=>{const o=x.o;return o.k==='m'
    ?{k:'m',dd:x.dd,mm:x.mm,ds:x.ds,ano:o.ano,peso:x.peso,t:o.m.titulo,x:hojeBreve(o.m.texto,x===capaX?320:220),alvo:`ano-${o.ano}:mc-${o.m.id}`}
    :{k:'a',dd:x.dd,mm:x.mm,ds:x.ds,ano:o.ano,peso:x.peso,t:x===capaX?hojeTitulo(o):(hojeEd(o).t||hojeBreve(o.a.h,220)),x:x===capaX?hojeTexto(o):'',alvo:`ano-${o.ano}:at-${o.a.i}`}};
  return {total,nd,capa:capa?um(capa):null,capaRaw:capa||null,
    itens:esc_.map(um).sort((a,b)=>(a.mm-b.mm)||(a.dd-b.dd)||(a.ano-b.ano))};
}'''


def main():
    args = sys.argv[1:]
    todos = '--todos' in args
    args = [a for a in args if a != '--todos']
    if '--publicar' in args:
        args.remove('--publicar'); args.append('--publicar')
    saida, max_n, forca = None, 4, []
    while '--incluir' in args:
        i = args.index('--incluir'); forca.append(args[i + 1]); del args[i:i + 2]
    if '--saida' in args:
        i = args.index('--saida'); saida = args[i + 1]; del args[i:i + 2]
    if '--max' in args:
        i = args.index('--max'); max_n = int(args[i + 1]); del args[i:i + 2]
    hoje = dt.date.fromisoformat(args[0]) if args and args[0] != '--publicar' else dt.datetime.now(ZoneInfo('America/Sao_Paulo')).date()
    seg = hoje - dt.timedelta(days=hoje.weekday())
    dias = [seg + dt.timedelta(days=i) for i in range(7)]
    iso = hoje.isoformat()
    # dias que já tiveram card diário publicado (site/hoje/AAAA-MM-DD.jpg) ficam de fora: seus fatos já foram enviados
    # (a página do card diário guarda na meta hoje:alvos os fatos que o dia tinha; só esses ficam de fora e o dia
    #  continua na consulta, para pegar fatos que entraram no portal depois do card; card antigo sem a meta: dia inteiro fora)
    ja, cards_antes, pulados = [], [], []
    for d in dias:
        if todos or d == hoje or not os.path.exists(os.path.join(SITE, 'hoje', f'{d.isoformat()}.jpg')):
            continue
        arq = os.path.join(SITE, 'hoje', f'{d.isoformat()}.html')
        m = os.path.exists(arq) and re.search(r'<meta name="hoje:alvos" content="([^"]*)"', open(arq, encoding='utf-8').read())
        if m:
            ja += [a for a in m[1].split(',') if a]
        else:
            pulados.append(d)
    consulta = [d for d in dias if d not in pulados]
    # fatos já enviados em cards "A semana" anteriores desta mesma semana também ficam de fora (não repetir)
    if not todos:
        for d in dias:
            arq = os.path.join(SITE, 'hoje', f'semana-{d.isoformat()}.html')
            if d < hoje and os.path.exists(arq):
                m = re.search(r'<meta name="semana:alvos" content="([^"]*)"', open(arq, encoding='utf-8').read())
                if m:
                    ja += [a for a in m[1].split(',') if a]; cards_antes.append(f'{d:%d/%m}')
    publicar = '--publicar' in args
    if publicar:  # grava em site/hoje/ (publicado pelo Cloudflare) junto com a página de compartilhar
        saida = os.path.join(SITE, 'hoje', f'semana-{iso}.jpg'); os.makedirs(os.path.dirname(saida), exist_ok=True)
    saida = saida or os.path.join(tempfile.gettempdir(), f'semana-{iso}.jpg')

    class Quieto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quieto, directory=SITE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    porta = srv.server_address[1]

    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 600, 'height': 2400}, device_scale_factor=2, color_scheme='light',
                        locale='pt-BR', timezone_id='America/Sao_Paulo')
        pg.route('**/data/avisos.json', lambda r: r.fulfill(status=200, content_type='application/json', body='[]'))
        pg.clock.set_fixed_time(dt.datetime(hoje.year, hoje.month, hoje.day, 7, 0, tzinfo=ZoneInfo('America/Sao_Paulo')))
        pg.goto(f'http://127.0.0.1:{porta}/?hoje=0', wait_until='networkidle')
        pg.wait_for_function('() => typeof S!=="undefined" && S.marcos && S.marcos.length && S.atas && S.atas.length', timeout=15000)
        pg.evaluate("async()=>{if(!S.hjTx)S.hjTx=await getJ('data/hoje_textos.json').catch(()=>({}))}")
        info = pg.evaluate(JS_COLETA, [[[d.day, d.month, SEMANA[d.weekday()]] for d in consulta], max_n, ja, forca, [[d.day, d.month, SEMANA[d.weekday()]] for d in dias]])
        if not info['capa']:
            b.close(); srv.shutdown()
            print(json.dumps({'tem': False, 'data': iso, 'ja_enviados': len(ja)}, ensure_ascii=False)); return

        # o dia da semana mostrado é o da data do fato (ex.: 20/12/1944 = quarta-feira), não o do ano corrente
        for x in [info['capa']] + info['itens']:
            x['ds'] = SEMANA[dt.date(x['ano'], x['mm'], x['dd']).weekday()]
        ini, fim = dias[0], dias[-1]
        faixa = (f'{ini.day} a {fim.day} de {MESES[fim.month - 1]}' if ini.month == fim.month
                 else f'{ini.day} de {MESES[ini.month - 1]} a {fim.day} de {MESES[fim.month - 1]}')
        nota = (f'Hoje, {hoje.day} de {MESES[hoje.month - 1]}, não há acontecimento registrado na história da Loja. '
                f'Por isso, os destaques desta semana ({faixa}).')
        pg.evaluate('''([info, ini, fim, mesIni, mesFim, nota, faixa]) => {
          const c=info.capa, raw=info.capaRaw.o;
          const motivo=hojeMotivo(raw.k==='m'?raw.m.tema+' '+raw.m.titulo:(raw.a.tm||'')+' '+(raw.a.tp||''));
          const foto=raw.k==='m'&&(raw.m.fotos||[])[0];
          const dias=ini+'–'+fim, mes=(mesIni===mesFim?mesFim:mesIni.slice(0,3)+'/'+mesFim.slice(0,3)).toUpperCase();
          let pav='';for(let i=0;i<30;i++)pav+=`<rect x="${i*20}" y="${i%2?288:278}" width="20" height="10"/>`;
          const svg=`<svg class="hj-svg" viewBox="0 0 600 300" xmlns="http://www.w3.org/2000/svg">
            <defs><radialGradient id="hjg" cx="27%" cy="48%" r="60%"><stop offset="0" stop-color="#2A4A80"/><stop offset="1" stop-color="#0B1A31"/></radialGradient></defs>
            <rect width="600" height="300" fill="url(#hjg)"/><g fill="#D8B45C" opacity=".22">${pav}</g>
            <rect x="12" y="12" width="576" height="262" rx="6" fill="none" stroke="#D8B45C" stroke-opacity=".45"/>
            <g fill="#D8B45C" opacity=".5">${[[60,46],[520,40],[470,94],[90,238],[548,226],[300,30]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="1.6"/>`).join('')}</g>
            <circle cx="165" cy="143" r="104" fill="none" stroke="#D8B45C" stroke-opacity=".35"/>
            <circle cx="165" cy="143" r="96" fill="none" stroke="#D8B45C" stroke-opacity=".2" stroke-dasharray="2 6"/>
            <g transform="translate(165 143)" style="color:#D8B45C;--hj-bg:#16305A">${hojeEmblema(motivo)}</g>
            <text x="430" y="82" text-anchor="middle" font-family="Source Sans 3,system-ui,sans-serif" font-weight="700" font-size="17" letter-spacing="5" fill="#D8B45C">A SEMANA</text>
            <text x="430" y="170" text-anchor="middle" font-family="Cormorant Garamond,Georgia,serif" font-weight="700" font-size="${dias.length>5?78:92}" fill="#F5EFDD">${dias}</text>
            <text x="430" y="208" text-anchor="middle" font-family="Source Sans 3,system-ui,sans-serif" font-weight="700" font-size="22" letter-spacing="6" fill="#D8B45C">${esc(mes)}</text>
            <path d="M370 226h120" stroke="#D8B45C" stroke-opacity=".6"/>
            <text x="430" y="254" text-anchor="middle" font-family="Cormorant Garamond,Georgia,serif" font-style="italic" font-size="24" fill="#CFD6E6">na história da América</text>
          </svg>`;
          const arte=foto?`<div class="hj-art hj-foto"><img src="${esc(foto.f)}" alt=""><div class="hj-badge"><span>A semana</span><b style="font-size:2.6em">${dias}</b><span>${esc(mesFim)}</span></div></div>`
                         :`<div class="hj-art">${svg}</div>`;
          const dl=x=>`${x.ds}, ${x.dd} de ${['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'][x.mm-1]} de ${x.ano}`;
          const outros=info.itens.filter(x=>x.alvo!==c.alvo);
          let el=document.getElementById('hoje');if(!el){el=document.createElement('div');el.id='hoje';el.className='hj';document.body.appendChild(el)}
          el.hidden=false;
          el.innerHTML=`<div class="hj-box">${arte}<div class="hj-body">
            <h2>A semana na história da América</h2>
            <p class="hj-note" style="margin-top:6px">${esc(nota)}</p>
            <div class="hj-when" style="margin-top:12px">${esc(dl(c))}</div>
            <h3>${esc(c.t)}</h3>${c.x?`<p>${esc(c.x)}</p>`:''}
            ${outros.length?`<div class="hj-mais"><h4>Outros destaques da semana</h4>${outros.map(x=>`<div class="sm-it"><div class="hj-when">${esc(dl(x))}</div>${x.k==='a'?`<div class="sm-a">${esc(x.t)}</div>`:`<b>${esc(x.t)}</b>`}${x.x&&x.k==='m'?`<div class="sm-x">${esc(x.x)}</div>`:''}</div>`).join('')}</div>`:''}
            <div class="hj-rod"><span>Loja Maçônica América nº 189</span><span>memoria-loja-america.pages.dev</span></div>
          </div></div>`;
        }''', [info, dias[0].day, dias[-1].day, MESES[dias[0].month - 1], MESES[dias[-1].month - 1], nota, faixa])
        pg.add_style_tag(content='''
          .hj{position:static;background:none;padding:0;animation:none;display:block}
          .hj-box{max-height:none;overflow:visible;box-shadow:none;width:540px;margin:0}
          .hj-badge b{font-size:2.6em}
          .sm-it{margin-top:10px}.sm-it b{display:block;font-family:var(--f-text);font-size:1.02em;line-height:1.35;margin-top:2px}
          .sm-a{font-family:var(--f-text);font-size:1em;line-height:1.45;margin-top:2px}
          .sm-x{font-family:var(--f-text);font-size:.92em;line-height:1.45;color:var(--ink);opacity:.85;margin-top:2px}
          .hj-mais h4{font-family:var(--f-body);font-size:.78em;letter-spacing:.12em;text-transform:uppercase;color:var(--gold)}
          .hj-rod{font-family:var(--f-body);font-size:.8em;color:var(--muted);border-top:1px solid var(--line);
            margin-top:16px;padding-top:10px;display:flex;justify-content:space-between;gap:8px}
          body>*:not(#hoje){display:none!important}
          body{background:#fff;margin:0;padding:0}''')
        pg.wait_for_timeout(500)
        png = saida[:-4] + '.png'
        pg.locator('#hoje .hj-box').screenshot(path=png)
        b.close()
    srv.shutdown()

    from PIL import Image
    Image.open(png).convert('RGB').save(saida, 'JPEG', quality=82, optimize=True, progressive=True)
    os.remove(png)

    def dl(x):
        return f"{x['ds']}, {x['dd']} de {MESES[x['mm'] - 1]} de {x['ano']}"
    capa = info['capa']
    link = None
    if publicar:
        link = f'{PORTAL}/hoje/semana-{iso}'
        pagina(iso, faixa, capa, info['itens'], dl)
        pasta = os.path.join(SITE, 'hoje')
        for f in os.listdir(pasta):  # guarda 7 dias, como o card diário
            m = re.match(r'semana-(\d{4}-\d\d-\d\d)\.(jpg|html)$', f)
            if m and (hoje - dt.date.fromisoformat(m[1])).days > 7:
                os.remove(os.path.join(pasta, f))
    print(json.dumps({
        'link': link, 'imagem': f'{PORTAL}/hoje/semana-{iso}.jpg' if publicar else None,
        'tem': True, 'data': iso, 'arquivo': os.path.abspath(saida),
        'semana': f'{dias[0]:%d/%m} a {dias[-1]:%d/%m}', 'faixa': faixa, 'nota': nota,
        'total': info['total'], 'dias_com': info['nd'],
        'capa': {**capa, 'quando': dl(capa)},
        'itens': [{**x, 'quando': dl(x)} for x in info['itens']],
        'pulados': [f'{d:%d/%m}' for d in pulados], 'cards_anteriores': cards_antes, 'ja_enviados': len(ja),
        'portal': PORTAL,
    }, ensure_ascii=False, indent=1))


def pagina(iso, faixa, capa, itens, dl):
    """Página do card da semana: imagem, prévia (og:image) e botões Compartilhar no WhatsApp / Copiar / Baixar."""
    from html import escape as e
    img = f'{PORTAL}/hoje/semana-{iso}.jpg'
    outros = [x for x in itens if x['alvo'] != capa['alvo']]
    tit = capa['t'] if capa['k'] == 'm' else (capa['x'] or capa['t'])
    capa = {**capa, 'quando': dl(capa)}
    msg = (f'*A semana na história da Loja América nº 189 – {faixa}*\n\n*{capa["quando"]}*\n{tit}\n\n'
           + ''.join(f'• {x["dd"]:02d}/{x["mm"]:02d}/{x["ano"]} – {x["t"]}\n' for x in outros)
           + f'\n{PORTAL}')
    desc = f'{capa["quando"]}. {tit}'
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>A semana na história da América – {e(faixa)}</title>
<meta property="og:type" content="article"><meta property="og:title" content="A semana na história da América: {e(faixa)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{img}">
<meta property="og:image:type" content="image/jpeg"><meta property="og:url" content="{PORTAL}/hoje/semana-{iso}">
<meta name="twitter:card" content="summary_large_image">
<meta name="semana:alvos" content="{e(','.join([capa['alvo']] + [x['alvo'] for x in outros]))}">
<style>:root{{--bg:#F4F1EA;--ink:#14213D;--gold:#B8913A;--navy:#16305A}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0B1A31;--ink:#F5EFDD}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}}
main{{max-width:560px;margin:0 auto;padding:16px}}img{{display:block;width:100%;height:auto;border-radius:12px;box-shadow:0 6px 24px rgba(0,0,0,.25)}}
.b{{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}}.b a,.b button{{flex:1 1 160px;min-height:46px;display:inline-flex;align-items:center;justify-content:center;
border-radius:999px;font:700 15px system-ui,sans-serif;text-decoration:none;cursor:pointer;border:1px solid var(--gold)}}
.p{{background:#1F7A4D;color:#fff;border-color:#1F7A4D}}.s{{background:var(--navy);color:#F5EFDD}}.n{{background:transparent;color:var(--ink)}}
small{{display:block;opacity:.7;text-align:center}}</style></head><body><main>
<div class="b"><button class="p" id="sh">Compartilhar no WhatsApp</button><a class="s" href="{PORTAL}/">Abrir o portal</a></div>
<img src="semana-{iso}.jpg" alt="A semana na história da América – {e(faixa)}">
<div class="b"><button class="n" id="cp">Copiar a imagem</button><a class="n" href="semana-{iso}.jpg" download="semana-na-historia-{iso}.jpg">Baixar a imagem</a></div>
<small>Loja Maçônica América nº 189 · Portal de Memória</small></main>
<script>const M={json.dumps(msg, ensure_ascii=False)};
document.getElementById('cp').onclick=async()=>{{const cp=document.getElementById('cp');
  try{{const png=fetch('semana-{iso}.jpg').then(r=>r.blob()).then(createImageBitmap).then(i=>{{const c=document.createElement('canvas');
      c.width=i.width;c.height=i.height;c.getContext('2d').drawImage(i,0,0);return new Promise(r=>c.toBlob(r,'image/png'))}});
    await navigator.clipboard.write([new ClipboardItem({{'image/png':png}})]);cp.textContent='Imagem copiada ✓'}}
  catch(x){{cp.textContent='Não foi possível copiar'}}
}};
document.getElementById('sh').onclick=async()=>{{
  try{{const r=await fetch('semana-{iso}.jpg'),b=await r.blob(),f=new File([b],'semana-na-historia-{iso}.jpg',{{type:'image/jpeg'}});
    if(navigator.canShare&&navigator.canShare({{files:[f]}})){{await navigator.share({{files:[f],text:M}});return}}}}catch(x){{if(x&&x.name==='AbortError')return}}
  location.href='https://wa.me/?text='+encodeURIComponent(M);
}};</script></body></html>"""
    open(os.path.join(SITE, 'hoje', f'semana-{iso}.html'), 'w', encoding='utf-8').write(html)


if __name__ == '__main__':
    main()
