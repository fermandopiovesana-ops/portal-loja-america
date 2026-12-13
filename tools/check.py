"""Valida o site antes de publicar: JSON legível, ids únicos, traduções alinhadas e fotos existentes.
Uso: python3 tools/check.py  (sai com erro se algo estiver errado)"""
import json, os, sys
B = os.path.join(os.path.dirname(__file__), '..', 'site')
M = json.load(open(f'{B}/data/marcos.json', encoding='utf-8'))
err = []
ids = [m.get('id') for m in M]
if None in ids: err.append('marco sem id')
if len(ids) != len(set(ids)): err.append('ids duplicados')
for m in M:
    for f in m.get('fotos', []) or []:
        if not os.path.exists(f"{B}/{f['f']}"): err.append(f"foto ausente: {f['f']}")
for lang in ('en', 'es'):
    T = json.load(open(f'{B}/data/i18n/{lang}.json', encoding='utf-8'))['marcos']
    for m in M:
        x = T.get(m['id'])
        if not x: err.append(f'{lang}: falta tradução de {m["id"]}'); continue
        for k, mk in (('detalhe', 'detalhe'), ('fotos', 'fotos'), ('papeis', 'irmaos')):
            if k in x and m.get(mk) and len(x[k]) != len(m[mk]):
                err.append(f'{lang}: {m["id"]} {k} com {len(x[k])} itens, PT tem {len(m[mk])}')
# O totem da Loja usa um navegador antigo (Android WebView): o script do portal não pode usar ?. ?? ??= ||= &&=
import re
H = open(f'{B}/index.html', encoding='utf-8').read()
for s in re.findall(r'<script>(.*?)</script>', H, re.S):
    for m in re.finditer(r'\?\?|\?\.(?!\d)|\|\|=|&&=', s):
        err.append(f'index.html: operador {m.group()} não roda no totem — reescreva sem ele (…{s[max(0,m.start()-40):m.end()+20]}…)')
print('\n'.join(err) or f'ok: {len(M)} marcos')
sys.exit(1 if err else 0)
