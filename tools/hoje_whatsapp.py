"""Card diário "Hoje na história da América" para envio por WhatsApp.

Abre o portal localmente com ?hoje=DD-MM (o mesmo pop-up do site), fotografa o cartão em 1080 px de largura
e grava site/hoje/AAAA-MM-DD.jpg (publicado pelo Cloudflare para servir de imagem no WhatsApp).
Imprime um JSON com os textos da mensagem. Sem acontecimento no dia: {"tem": false}.

Uso: python3 tools/hoje_whatsapp.py [AAAA-MM-DD]   (padrão: hoje em São Paulo)
     --limpa N   apaga cards com mais de N dias (padrão 7)
     --com-avisos  inclui os convites/avisos de site/data/avisos.json em primeiro lugar (padrão: só a história;
                   --sem-avisos é aceito e não muda nada)
"""
import datetime as dt, functools, http.server, json, os, re, socketserver, sys, threading
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE = os.path.join(RAIZ, 'site')
SAIDA = os.path.join(SITE, 'hoje')
PORTAL = 'https://memoria-loja-america.pages.dev'
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro',
         'novembro', 'dezembro']


def limpo(s, n):
    """Texto simples para parâmetro de modelo do WhatsApp: sem quebras, sem tabulação, sem espaços repetidos."""
    s = re.sub(r'\s+', ' ', str(s or '')).strip()
    if len(s) <= n:
        return s
    corte = s[:n]
    p = max(corte.rfind('. '), corte.rfind('; '))
    return corte[:p + 1] if p > n * .5 else corte.rsplit(' ', 1)[0] + '…'


def main():
    args = [a for a in sys.argv[1:]]
    dias_guarda = 7
    sem_avisos = '--com-avisos' not in args  # padrão: só a história; --com-avisos põe os convites (como no pop-up)
    args = [a for a in args if a not in ('--sem-avisos', '--com-avisos')]
    if '--limpa' in args:
        i = args.index('--limpa'); dias_guarda = int(args[i + 1]); del args[i:i + 2]
    dia = dt.date.fromisoformat(args[0]) if args else dt.datetime.now(ZoneInfo('America/Sao_Paulo')).date()
    dd, mm = dia.day, dia.month

    class Quieto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    handler = functools.partial(Quieto, directory=SITE)
    srv = socketserver.TCPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    porta = srv.server_address[1]

    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 600, 'height': 2400}, device_scale_factor=2, color_scheme='light',
                        locale='pt-BR', timezone_id='America/Sao_Paulo')
        if sem_avisos:  # card só com a história; entram apenas os avisos marcados com "card": true (ex.: homenagens)
            so_card = [v for v in json.load(open(os.path.join(SITE, 'data', 'avisos.json'), encoding='utf-8')) if v.get('card')]
            corpo = json.dumps(so_card, ensure_ascii=False)
            pg.route('**/data/avisos.json', lambda r: r.fulfill(status=200, content_type='application/json', body=corpo))
        pg.clock.set_fixed_time(dt.datetime(dia.year, mm, dd, 7, 0, tzinfo=ZoneInfo('America/Sao_Paulo')))
        pg.goto(f'http://127.0.0.1:{porta}/?hoje={dd:02d}-{mm:02d}', wait_until='networkidle')
        try:
            pg.wait_for_selector('#hoje .hj-box', timeout=8000)
        except Exception:
            print(json.dumps({'tem': False, 'data': dia.isoformat()}, ensure_ascii=False)); return
        info = pg.evaluate('''() => {
          const H=S.hoje, ch=o=>o.k==='v'?o.v.pt.t:o.k==='m'?o.m.titulo:(hojeEd(o).t||hojeBreve(o.a.h,90));
          const um=o=>o.k==='v'?{k:'v',ano:o.ano,t:o.v.pt.t,x:o.v.pt.x,r:o.v.pt.r||'',lk:o.v.lk||'',sa:o.v.so_arte?o.v.img:'',d:o.v.d,h:o.v.h||''}
            :o.k==='m'?{k:'m',ano:o.ano,t:hojeTitulo(o),x:hojeTexto(o),ctx:hojeCtx(o),alvo:`ano-${o.ano}:mc-${o.m.id}`}
            :{k:'a',ano:o.ano,t:hojeTitulo(o),x:hojeTexto(o),ctx:hojeCtx(o),alvo:`ano-${o.ano}:at-${o.a.i}`};
          return H.it.map(o=>({...um(o),c:ch(o)}));
        }''')
        # cartão para imagem: sem botões, sem rolagem, com rodapé do portal
        pg.add_style_tag(content='''
          .hj{position:static;background:none;padding:0;animation:none;display:block}
          .hj-box{max-height:none;overflow:visible;box-shadow:none;width:540px;margin:0}
          .hj-x,.hj-acts,.hj-more{display:none!important}
          .hj-chip{cursor:default}
          .hj-rod{font-family:var(--f-body);font-size:.8em;color:var(--muted);border-top:1px solid var(--line);
            margin-top:16px;padding-top:10px;display:flex;justify-content:space-between;gap:8px}
          body>*:not(#hoje){display:none!important}
          body{background:#fff;margin:0;padding:0}''')
        pg.evaluate('''() => {const b=document.querySelector('#hoje .hj-body');const d=document.createElement('div');
          d.className='hj-rod';d.innerHTML='<span>Loja Maçônica América nº 189</span><span>memoria-loja-america.pages.dev</span>';b.appendChild(d)}''')
        pg.wait_for_timeout(400)
        os.makedirs(SAIDA, exist_ok=True)
        png = os.path.join(SAIDA, f'{dia.isoformat()}.png')
        pg.locator('#hoje .hj-box').screenshot(path=png)
        b.close()
    srv.shutdown()

    from PIL import Image
    jpg = png[:-4] + '.jpg'
    # aviso com "so_arte": true na capa (ex.: homenagem) -> o card é só a arte; o texto vai na mensagem
    arte = info[0].get('sa') if info and info[0].get('k') == 'v' else ''
    origem = os.path.join(SITE, arte) if arte else png
    Image.open(origem).convert('RGB').save(jpg, 'JPEG', quality=86, optimize=True, progressive=True)
    os.remove(png)

    # apaga cards antigos
    for f in os.listdir(SAIDA):
        m = re.match(r'(\d{4}-\d\d-\d\d)\.(jpg|html)$', f)
        if m and (dia - dt.date.fromisoformat(m[1])).days > dias_guarda:
            os.remove(os.path.join(SAIDA, f))

    pri, resto = info[0], info[1:]
    if pri['k'] == 'v':
        y, m_, d_ = map(int, pri['d'].split('-'))
        titulo = f"{pri.get('r') or 'Convite da Loja'}: {pri['t']}"
        quando = f"{d_} de {MESES[m_ - 1]} de {y}" + (f", às {pri['h']}" if pri['h'] else '')
        texto = pri['x']
    else:
        anos = dia.year - pri['ano']
        titulo = pri['t']
        quando = f"{dd} de {MESES[mm - 1]} de {pri['ano']}" + (f" (há {anos} {'ano' if anos == 1 else 'anos'})" if anos > 0 else '')
        texto = pri['x']
    ctx = pri.get('ctx') or ''
    # link direto para o fato da capa na linha do tempo (aviso com lk "#..." ou o marco/ata da capa)
    alvo_capa = pri['lk'][1:] if pri['k'] == 'v' and (pri.get('lk') or '').startswith('#') else pri.get('alvo', '')
    fato = f"{PORTAL}/#{alvo_capa}" if alvo_capa else ''
    partes = []
    for o in resto:
        x = f"{o['ano']}: {limpo(o['c'], 80)}"
        if len('; '.join(partes + [x])) > 150 or len(partes) == 3:
            break
        partes.append(x)
    outros = '; '.join(partes) + (f"; e mais {len(resto) - len(partes)} no portal" if len(resto) > len(partes) else '')
    iso = dia.isoformat()
    pagina(iso, dd, mm, limpo(titulo, 120), limpo(quando, 80), limpo(texto, 700), [o['alvo'] for o in info if o.get('alvo')], limpo(ctx, 320), fato)
    out = {
        'tem': True, 'data': iso,
        'imagem': f"{PORTAL}/hoje/{iso}.jpg", 'arquivo': os.path.relpath(jpg, RAIZ),
        'link': f"{PORTAL}/hoje/{iso}", 'portal': f"{PORTAL}/?hoje={dd:02d}-{mm:02d}",
        'dia': f"{dd} de {MESES[mm - 1]}",
        'quando': limpo(quando, 80), 'titulo': limpo(titulo, 120), 'texto': limpo(texto, 700), 'contexto': limpo(ctx, 320),
        'outros': limpo(outros or 'nenhum outro registro', 180),
        'itens': len(info),
        'link_fato': fato,
        'legenda': limpo(f"Hoje na história da Loja América nº 189 – {titulo}, {quando}. {limpo(texto, 700)}"
                         + (f" Na linha do tempo: {fato}" if fato else f" Veja no Portal de Memória: {PORTAL}/hoje/{iso}"), 1000),
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


def pagina(iso, dd, mm, titulo, quando, texto, alvos=(), ctx='', fato=''):
    """Página do cartão do dia: mostra a imagem, com prévia (og:image) e botão de compartilhar imagem + texto."""
    from html import escape as e
    img, portal = f'{PORTAL}/hoje/{iso}.jpg', f'{PORTAL}/?hoje={dd:02d}-{mm:02d}'
    msg = f'*Hoje na história da Loja América nº 189*\n\n*{titulo}*\n{quando}\n\n{texto}' + (f'\n\n_No contexto da época:_ {ctx}' if ctx else '') + (f'\n\n_Na linha do tempo:_ {fato}' if fato else f'\n\n{portal}')
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>Hoje na história da América – {e(titulo)}</title>
<meta property="og:type" content="article"><meta property="og:title" content="Hoje na história da América: {e(titulo)}">
<meta property="og:description" content="{e(quando)}. {e(texto)}"><meta property="og:image" content="{img}">
<meta property="og:image:type" content="image/jpeg"><meta property="og:url" content="{PORTAL}/hoje/{iso}">
<meta name="twitter:card" content="summary_large_image">
<meta name="hoje:alvos" content="{e(','.join(alvos))}">
<style>:root{{--bg:#F4F1EA;--ink:#14213D;--gold:#B8913A;--navy:#16305A}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0B1A31;--ink:#F5EFDD}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}}
main{{max-width:560px;margin:0 auto;padding:16px}}img{{display:block;width:100%;height:auto;border-radius:12px;box-shadow:0 6px 24px rgba(0,0,0,.25)}}
.b{{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}}.b a,.b button{{flex:1 1 160px;min-height:46px;display:inline-flex;align-items:center;justify-content:center;
border-radius:999px;font:700 15px system-ui,sans-serif;text-decoration:none;cursor:pointer;border:1px solid var(--gold)}}
.p{{background:#1F7A4D;color:#fff;border-color:#1F7A4D}}.s{{background:var(--navy);color:#F5EFDD}}.n{{background:transparent;color:var(--ink)}}
small{{display:block;opacity:.7;text-align:center}}</style></head><body><main>
<div class="b"><button class="p" id="sh">Compartilhar no WhatsApp</button><a class="s" href="{portal}">Abrir no portal</a></div>
<img src="{iso}.jpg" alt="{e(titulo)}">
<div class="b"><button class="n" id="cp">Copiar a imagem</button><a class="n" href="{iso}.jpg" download="hoje-na-historia-{iso}.jpg">Baixar a imagem</a></div>
<small>Loja Maçônica América nº 189 · Portal de Memória</small></main>
<script>const M={json.dumps(msg, ensure_ascii=False)};
document.getElementById('cp').onclick=async()=>{{const cp=document.getElementById('cp');
  try{{const png=fetch('{iso}.jpg').then(r=>r.blob()).then(createImageBitmap).then(i=>{{const c=document.createElement('canvas');
      c.width=i.width;c.height=i.height;c.getContext('2d').drawImage(i,0,0);return new Promise(r=>c.toBlob(r,'image/png'))}});
    await navigator.clipboard.write([new ClipboardItem({{'image/png':png}})]);cp.textContent='Imagem copiada ✓'}}
  catch(x){{cp.textContent='Não foi possível copiar'}}
}};
document.getElementById('sh').onclick=async()=>{{
  try{{const r=await fetch('{iso}.jpg'),b=await r.blob(),f=new File([b],'hoje-na-historia-{iso}.jpg',{{type:'image/jpeg'}});
    if(navigator.canShare&&navigator.canShare({{files:[f]}})){{await navigator.share({{files:[f],text:M}});return}}}}catch(x){{if(x&&x.name==='AbortError')return}}
  location.href='https://wa.me/?text='+encodeURIComponent(M);
}};</script></body></html>"""
    open(os.path.join(SAIDA, f'{iso}.html'), 'w', encoding='utf-8').write(html)


if __name__ == '__main__':
    main()
