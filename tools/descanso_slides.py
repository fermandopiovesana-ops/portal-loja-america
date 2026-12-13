"""Gera os quadros "manuscrito" e "retrato" do descanso de tela do totem (site/descanso.html).

Uso: python3 tools/descanso_slides.py
Precisa dos fac-símiles usados (site/img/) e das fotos retrato (site/fotos/) no disco.
Grava site/fotos/descanso/*.webp (1920x1080). Os fac-símiles saem com a marca d'água da Loja,
como no portal. Para trocar as atas, edite ATAS abaixo (id da ata em site/data/atas.json + legenda).
"""
import json, os
from PIL import Image, ImageFilter, ImageEnhance, ImageOps

B = os.path.join(os.path.dirname(__file__), '..', 'site')
OUT = f'{B}/fotos/descanso'
W, H = 1920, 1080
ATAS = [  # (id da ata, legenda)
    (1, 'Ata de 26/08/1874 · Luiz Gama é eleito Venerável da Loja América'),
    (4, 'Ata de 23/09/1874 · A Loja contribui para a libertação de uma escravizada'),
    (320, 'Ata de 21/05/1888 · A Loja celebra a Abolição'),
    (385, 'Ata de 22/11/1889 · A Loja adere à República'),
    (831, 'Ata de 07/03/1923 · A Loja lamenta a morte de Rui Barbosa, iniciado na América'),
]
RETRATOS = [  # fotos verticais que viram quadro 16:9: (arquivo em site/fotos, nome do quadro, fundo azul de papel?)
    ('1911-carta-rui-barbosa-priminho.webp', 'carta-rui', True),
    ('2025-casamento-livro.webp', 'livro-da-lei', True),
]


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


def fundo(img, papel=False):
    """Fundo desfocado e escurecido feito da própria imagem (folha de ata: azul da Loja com a textura da folha)."""
    if papel:
        tx = ImageOps.fit(img.convert('L'), (W // 4, H // 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(6))
        bg = ImageOps.colorize(tx, black='#050B16', white='#1B3360')
        return bg.resize((W, H), Image.LANCZOS).convert('RGBA')
    bg = ImageOps.fit(img.convert('RGB'), (W // 4, H // 4), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(10))
    bg = ImageEnhance.Brightness(bg).enhance(.45)
    return bg.resize((W, H), Image.LANCZOS).convert('RGBA')


def quadro(img, nome, alt, topo=60, angulo=-2, papel=False):
    """Imagem em destaque, inclinada, com sombra, no alto à direita (o texto do descanso fica embaixo à esquerda)."""
    can = fundo(img, papel)
    pic = img.convert('RGBA')
    pic.thumbnail((W, alt), Image.LANCZOS)
    pic = ImageOps.expand(pic.convert('RGB'), border=10, fill='#F4EFE2').convert('RGBA')
    pic = pic.rotate(angulo, resample=Image.BICUBIC, expand=True)
    sh = Image.new('RGBA', pic.size, (0, 0, 0, 0))
    sh.putalpha(pic.getchannel('A').point(lambda a: 150 if a else 0))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    x = W - pic.width - 140
    can.alpha_composite(sh, (x + 14, topo + 18))
    can.alpha_composite(pic, (x, topo))
    can.convert('RGB').save(f'{OUT}/{nome}.webp', 'WEBP', quality=80, method=6)
    print(nome)


def main():
    os.makedirs(OUT, exist_ok=True)
    A = {a['i']: a for a in json.load(open(f'{B}/data/atas.json', encoding='utf-8'))}
    I = json.load(open(f'{B}/data/img.json', encoding='utf-8'))
    T = {}
    for d in 'abcd':
        T.update(json.load(open(f'{B}/data/tx/t{d}.json', encoding='utf-8')))
    leg = {}
    for i, l in ATAS:
        k = A[i]['tx'][0]
        book = k.split('/')[0]
        p = T[k]['p'][0]
        if isinstance(p, str) and ':' in p:
            book, p = p.split(':')
        fn, y, h, _ = I[book][str(p)]
        pag = Image.open(f'{B}/img/{fn}').crop((0, y, 1000, y + h))
        pag = pag.crop((0, 0, 1000, int(h * .62)))  # o alto da folha: data, abertura e presenças
        pag = ImageOps.colorize(pag.convert('L'), black='#2A1D10', white='#F6ECD6')  # tom de papel antigo
        quadro(marca(pag), f'ata-{i}', 650, topo=50, papel=True)
        leg[f'ata-{i}'] = l
    for f, nome, papel in RETRATOS:
        quadro(Image.open(f'{B}/fotos/{f}'), nome, 650, topo=50, angulo=1.5, papel=papel)
    json.dump(leg, open(f'{OUT}/legendas.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
