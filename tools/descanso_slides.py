"""Gera os quadros de manuscritos do descanso de tela do totem (site/descanso.html).

Uso: python3 tools/descanso_slides.py
Precisa no disco dos fac-símiles usados (site/img/) e das fotos verticais (site/fotos/).
Grava site/fotos/descanso/*.webp (1920x1080) e legendas.json. Os fac-símiles saem com a marca d'água
da Loja, como no portal.

- ATAS: uma folha em destaque (o alto da primeira página).
- MESAS: várias atas empilhadas, como folhas sobre uma mesa.
- Nenhuma folha mostrada pode mencionar o Grande Oriente do Brasil (GOB): o script confere o texto de
  todas as atas que aparecem em cada página usada e para se encontrar menção (Gr∴ Or∴, Grão-Mestre etc.).
"""
import json, os, re
from PIL import Image, ImageFilter, ImageEnhance, ImageOps

B = os.path.join(os.path.dirname(__file__), '..', 'site')
OUT = f'{B}/fotos/descanso'
W, H = 1920, 1080
ATAS = [  # (id da ata em site/data/atas.json, legenda)
    (1, 'Ata de 26/08/1874 · Luiz Gama é eleito Venerável da Loja América'),
    (4, 'Ata de 23/09/1874 · A Loja contribui para a libertação de uma escravizada'),
    (295, 'Ata de 30/09/1887 · Meses antes da Abolição, a Loja se declara abolicionista'),
    (831, 'Ata de 07/03/1923 · A Loja lamenta a morte de Rui Barbosa, iniciado na América'),
]
MESAS = [  # (nome, [ids das atas, a última fica por cima], legenda)
    ('mesa-gama', [15, 71, 248], 'Atas de 1875 a 1881 · A Loja sob o veneralato de Luiz Gama'),
    ('mesa-republica', [321, 355, 386], 'Atas de 1888 e 1889 · Américo de Campos e a passagem para a República'),
    ('mesa-memoria', [649, 844, 912], 'Atas de 1919 a 1924 · A Loja evoca Rui Barbosa, a Convenção de Itu e Lopes Trovão'),
    ('mesa-seculo', [1132, 1566, 2105], 'Atas de 1931 a 1964 · Manifesto, democracia e o caminho para o centenário'),
]
RETRATOS = [  # fotos verticais que viram quadro 16:9: (arquivo em site/fotos, nome do quadro, fundo azul?)
    ('1911-carta-rui-barbosa-priminho.webp', 'carta-rui', True),
    ('2025-casamento-livro.webp', 'livro-da-lei', True),
]
ILUSTRES = [  # ids de site/data/ilustres.json com retrato (recriação artística); o quadro leva só o retrato
    'luiz-gama', 'rui-barbosa', 'americo-de-campos', 'antonio-carlos-ribeiro-de-andrada', 'antonio-bento',
    'americo-brasiliense', 'antonio-da-silva-jardim', 'amadeu-amaral', 'pedro-de-toledo', 'francisco-rangel-pestana',
    'joaquim-nabuco', 'bernardino-de-campos', 'luiz-piza', 'martim-francisco', 'salvador-de-mendonca',
    'ubaldino-do-amaral', 'cyro-werneck-de-souza-e-silva', 'martinico-prado', 'jose-luiz-flaquer', 'julio-cesar-ribeiro',
    'antonio-francisco-de-paula-souza', 'antonio-prado', 'prudente-de-morais', 'jose-gomes-pinheiro-machado',
]
GOB = re.compile(r'(?i)(Gr[\.∴:·]*\s*Or|Grande\s+Oriente|G\.?\s?O\.?\s?B\b|Oriente\s+do\s+Bra|Lavradio|Benedictinos|'
                 r'Gr[\.∴]*\s*Mest|Gr[aã]o[\s-]*Mestr)')


def marca(img):
    """Marca d'água da Loja em mosaico, como nos fac-símiles do portal."""
    t = Image.open(f'{B}/marca-v2.webp').convert('RGBA')
    s = max(1, img.width // 3)
    t = t.resize((s, s), Image.LANCZOS)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for y in range(0, img.height, s):
        for x in range(0, img.width, s):
            lay.alpha_composite(t, (x, y))
    return Image.alpha_composite(img.convert('RGBA'), lay)


def papel_antigo(pag):
    return ImageOps.colorize(pag.convert('L'), black='#2A1D10', white='#F6ECD6')


def fundo(img, papel=False):
    """Fundo desfocado e escurecido feito da própria imagem (folhas: o azul da Loja com a textura da folha)."""
    if papel:
        tx = ImageOps.fit(img.convert('L'), (W // 4, H // 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(6))
        bg = ImageOps.colorize(tx, black='#050B16', white='#1B3360')
        return bg.resize((W, H), Image.LANCZOS).convert('RGBA')
    bg = ImageOps.fit(img.convert('RGB'), (W // 4, H // 4), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(10))
    bg = ImageEnhance.Brightness(bg).enhance(.45)
    return bg.resize((W, H), Image.LANCZOS).convert('RGBA')


def mesa_fundo():
    """Tampo de mesa forrado de azul, com textura suave e cantos escurecidos."""
    n = Image.effect_noise((W // 6, H // 6), 40).filter(ImageFilter.GaussianBlur(1.2))
    bg = ImageOps.colorize(n, black='#071226', white='#1D3866').resize((W, H), Image.BICUBIC)
    v = Image.radial_gradient('L').resize((W, H)).point(lambda p: int(p * .85))
    escuro = Image.new('RGB', (W, H), '#03070F')
    return Image.composite(escuro, bg, v).convert('RGBA')


def folha(img, alt, angulo):
    """Folha com borda de papel, inclinada, e sua sombra."""
    pic = img.convert('RGBA')
    pic.thumbnail((W, alt), Image.LANCZOS)
    pic = ImageOps.expand(pic.convert('RGB'), border=10, fill='#F4EFE2').convert('RGBA')
    pic = pic.rotate(angulo, resample=Image.BICUBIC, expand=True)
    sh = Image.new('RGBA', pic.size, (0, 0, 0, 0))
    sh.putalpha(pic.getchannel('A').point(lambda a: 150 if a else 0))
    return pic, sh.filter(ImageFilter.GaussianBlur(18))


def salva(can, nome):
    can.convert('RGB').save(f'{OUT}/{nome}.webp', 'WEBP', quality=80, method=6)
    print(nome)


def quadro(img, nome, alt, topo=60, angulo=-2, papel=False):
    """Uma imagem em destaque, no alto à direita (o texto do descanso fica embaixo à esquerda)."""
    can = fundo(img, papel)
    pic, sh = folha(img, alt, angulo)
    x = W - pic.width - 140
    can.alpha_composite(sh, (x + 14, topo + 18))
    can.alpha_composite(pic, (x, topo))
    salva(can, nome)


class Acervo:
    def __init__(self):
        self.A = {a['i']: a for a in json.load(open(f'{B}/data/atas.json', encoding='utf-8'))}
        self.I = json.load(open(f'{B}/data/img.json', encoding='utf-8'))
        self.T = {}
        for d in 'abcd':
            self.T.update(json.load(open(f'{B}/data/tx/t{d}.json', encoding='utf-8')))
        self.P = {}
        for k in self.T:
            for pg in self.paginas(k):
                self.P.setdefault(pg, []).append(k)

    def paginas(self, k):
        book, out = k.split('/')[0], []
        for p in self.T[k].get('p', []):
            if isinstance(p, str) and ':' in p:
                b, pp = p.split(':')
                out.append((b, str(pp)))
            else:
                out.append((book, str(p)))
        return out

    def texto(self, k):
        x = self.T[k].get('x', '')
        return x if isinstance(x, str) else ' '.join(x)

    def primeira_pagina(self, i):
        """Primeira folha da ata, já recortada do fac-símile, em tom de papel antigo."""
        k = self.A[i]['tx'][0]
        pg = self.paginas(k)[0]
        for kk in self.P.get(pg, [k]):  # nenhuma ata visível na folha pode citar o GOB
            if GOB.search(self.texto(kk)):
                raise SystemExit(f'ata {i}: a folha {pg} traz menção ao GOB ({kk}); escolha outra ata')
        fn, y, h, _ = self.I[pg[0]][pg[1]]
        pag = Image.open(f'{B}/img/{fn}').crop((0, y, 1000, y + h))
        return papel_antigo(pag)


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    ac = Acervo()
    leg = {}
    for i, l in ATAS:
        pag = ac.primeira_pagina(i)
        pag = pag.crop((0, 0, pag.width, int(pag.height * .62)))  # o alto da folha: data, abertura e presenças
        quadro(marca(pag), f'ata-{i}', 650, topo=50, papel=True)
        leg[f'ata-{i}'] = l
    for nome, ids, l in MESAS:
        can = mesa_fundo()
        pos = [(860, 70, -9), (1130, 40, 6), (1360, 90, -2)]  # x, y, ângulo de cada folha (a última por cima)
        for (x, y, ang), i in zip(pos[-len(ids):], ids):
            pic, sh = folha(marca(ac.primeira_pagina(i)), 640, ang)
            can.alpha_composite(sh, (x + 16, y + 20))
            can.alpha_composite(pic, (x, y))
        salva(can, nome)
        leg[nome] = l
    il = {x['id']: x for x in json.load(open(f'{B}/data/ilustres.json', encoding='utf-8'))}
    for k in ILUSTRES:
        r = Image.open(f"{B}/{il[k]['retrato']}").convert('RGB')
        if r.width > 700:  # retratos com plaqueta de nome embaixo: o nome vai no texto do descanso
            r = r.crop((0, 0, r.width, int(r.height * .905)))
        can = mesa_fundo()
        pic = r.resize((round(r.width * 940 / r.height), 940), Image.LANCZOS)
        pic = ImageOps.expand(pic, border=6, fill='#C9A24A').convert('RGBA')
        sh = Image.new('RGBA', pic.size, (0, 0, 0, 170)).filter(ImageFilter.GaussianBlur(4))
        x, y = W - pic.width - 170, (H - pic.height) // 2
        sombra = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sombra.alpha_composite(sh, (x + 18, y + 22))
        can.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(16)))
        can.alpha_composite(pic, (x, y))
        salva(can, f'ilustre-{k}')
    for f, nome, papel in RETRATOS:
        quadro(Image.open(f'{B}/fotos/{f}'), nome, 650, topo=50, angulo=1.5, papel=papel)
    json.dump(leg, open(f'{OUT}/legendas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
