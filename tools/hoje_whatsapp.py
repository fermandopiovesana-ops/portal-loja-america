"""Card diário "Hoje na história da América" para envio por WhatsApp.

Abre o portal localmente com ?hoje=DD-MM (o mesmo pop-up do site), fotografa o cartão em 1080 px de largura
e grava site/hoje/AAAA-MM-DD.jpg (publicado pelo Cloudflare para servir de imagem no WhatsApp).
Imprime um JSON com os textos da mensagem. Sem acontecimento no dia: {"tem": false}.

Uso: python3 tools/hoje_whatsapp.py [AAAA-MM-DD]   (padrão: hoje em São Paulo)
     --limpa N   apaga cards com mais de N dias (padrão 7)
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
        pg.clock.set_fixed_time(dt.datetime(dia.year, mm, dd, 7, 0, tzinfo=ZoneInfo('America/Sao_Paulo')))
        pg.goto(f'http://127.0.0.1:{porta}/?hoje={dd:02d}-{mm:02d}', wait_until='networkidle')
        try:
            pg.wait_for_selector('#hoje .hj-box', timeout=8000)
        except Exception:
            print(json.dumps({'tem': False, 'data': dia.isoformat()}, ensure_ascii=False)); return
        info = pg.evaluate('''() => {
          const H=S.hoje, br=x=>hojeBreve(x,320), ch=o=>o.k==='v'?o.v.pt.t:o.k==='m'?o.m.titulo:hojeBreve(o.a.h,90);
          const um=o=>o.k==='v'?{k:'v',ano:o.ano,t:o.v.pt.t,x:o.v.pt.x,d:o.v.d,h:o.v.h||''}
            :o.k==='m'?{k:'m',ano:o.ano,t:o.m.titulo,x:br(o.m.texto),alvo:`ano-${o.ano}:mc-${o.m.id}`}
            :{k:'a',ano:o.ano,t:tipo(o.a),x:o.a.h,alvo:`ano-${o.ano}:at-${o.a.i}`};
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
    Image.open(png).convert('RGB').save(jpg, 'JPEG', quality=82, optimize=True, progressive=True)
    os.remove(png)

    # apaga cards antigos
    for f in os.listdir(SAIDA):
        m = re.match(r'(\d{4}-\d\d-\d\d)\.jpg$', f)
        if m and (dia - dt.date.fromisoformat(m[1])).days > dias_guarda:
            os.remove(os.path.join(SAIDA, f))

    pri, resto = info[0], info[1:]
    if pri['k'] == 'v':
        y, m_, d_ = map(int, pri['d'].split('-'))
        titulo = f"Convite da Loja: {pri['t']}"
        quando = f"{d_} de {MESES[m_ - 1]} de {y}" + (f", às {pri['h']}" if pri['h'] else '')
        texto = pri['x']
    else:
        anos = dia.year - pri['ano']
        titulo = pri['t']
        quando = f"{dd} de {MESES[mm - 1]} de {pri['ano']}" + (f" (há {anos} {'ano' if anos == 1 else 'anos'})" if anos > 0 else '')
        texto = pri['x']
    outros = '; '.join(f"{o['ano']}: {limpo(o['c'], 90)}" for o in resto[:3])
    if len(resto) > 3:
        outros += f"; e mais {len(resto) - 3}"
    out = {
        'tem': True, 'data': dia.isoformat(),
        'imagem': f"{PORTAL}/hoje/{dia.isoformat()}.jpg", 'arquivo': os.path.relpath(jpg, RAIZ),
        'link': f"{PORTAL}/?hoje={dd:02d}-{mm:02d}",
        'dia': f"{dd} de {MESES[mm - 1]}",
        'quando': limpo(quando, 80), 'titulo': limpo(titulo, 120), 'texto': limpo(texto, 420),
        'outros': limpo(outros or 'nenhum outro registro', 260),
        'itens': len(info),
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
