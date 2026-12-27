# Portal de Memória da Loja América nº 189

Site estático publicado pelo Cloudflare Pages a partir da pasta `site/` deste repositório.
Todo push na branch `main` publica automaticamente em https://memoria-loja-america.pages.dev
(link reservado aos Irmãos: `site/` tem noindex, robots.txt e `_headers` — não remover).

## Estrutura

- `site/index.html` — o portal (uma página; carrega os dados de `site/data/`).
  Pop-up "Hoje na história da América": ao abrir, se o dia/mês de hoje tem marco com `data` ou ata histórica (`c`=3, com `h`),
  mostra arte alusiva (foto do marco ou emblema pelo tema), texto curto e link `#ano-AAAA:mc-<id>`/`#ano-AAAA:at-<i>`.
  Uma vez por visita. Testar outro dia: `?hoje=DD-MM`; desligar: `?hoje=0`. Marcos novos com data completa entram sozinhos.
  Convites/avisos da Loja: `site/data/avisos.json` (`de`/`ate` AAAA-MM-DD = dias em que aparecem, `d` data do evento, `h` hora,
  `img` em `site/fotos/avisos/`, `pt`/`en`/`es` com `t` e `x`) aparecem em primeiro lugar no pop-up nesses dias. Cortar telefones da arte.
  Aviso pode ter `lk` (link do botão), `pt.r` (rótulo, ex.: "Homenagem da Loja América"), `pt.f` (faixa com o selo sobre a arte, ex.: "Homenagem da Loja América nº 189") `pt.b` (texto do botão) e `bg` (cor de fundo ao redor da arte); `lk` começando com `#`
  (ex.: `#ano-2026:mc-<id>`) abre o item no próprio portal e fecha o pop-up; outros links abrem em nova aba.
  Card diário para o WhatsApp (tarefa agendada às 7h): `python3 tools/hoje_whatsapp.py [AAAA-MM-DD]` fotografa o pop-up do dia
  em `site/hoje/AAAA-MM-DD.jpg`, gera a página `site/hoje/AAAA-MM-DD.html` (imagem + botão Compartilhar; guarda 7 dias) e imprime os textos da mensagem em JSON (`tem: false` = dia sem acontecimento).
  Ordem dos acontecimentos: convites primeiro; depois `hojePeso()` (tema do marco/assunto da ata, Ilustres citados, foto,
  aniversário redondo; atas de rotina pesam menos) — o de maior peso é a capa. O card diário é só a história (padrão; `--com-avisos` inclui os convites), mais os avisos com `"card": true` em avisos.json (ex.: homenagens), que entram como capa com o rótulo `pt.r` no título. Aviso com `"so_arte": true`: o card do dia é só a arte (`img`) e o texto vai na mensagem. O JSON traz `link_fato` (link direto do fato da capa na linha do tempo) e a `legenda` e a mensagem da página levam o texto e esse link.
  Dia sem acontecimento: `python3 tools/semana_whatsapp.py [AAAA-MM-DD] [--saida x.jpg]` gera o card "A semana na história"
  (segunda a domingo, sem os fatos que o card diário do dia já tinha — meta `hoje:alvos` da página `site/hoje/AAAA-MM-DD.html`,
  gravada pelo `hoje_whatsapp.py`; fatos que entraram no portal depois do card diário entram na semana; card diário sem a meta tira o dia inteiro —, sem os fatos já enviados em cards "A semana"
  anteriores da mesma semana — lidos da meta `semana:alvos` de `site/hoje/semana-AAAA-MM-DD.html`; se não sobrar nada, `tem: false`; só os mais relevantes pelo `hojePeso()`,
  até 4 e no máximo 3 por dia; `--todos` inclui todos os dias; `--incluir ano-AAAA:mc-<id>` força um fato como item secundário) e imprime o JSON. Com `--publicar` grava
  `site/hoje/semana-AAAA-MM-DD.jpg` e a página `.html` com o botão Compartilhar no WhatsApp (guarda 7 dias).
  Textos do pop-up e do card: `site/data/hoje_textos.json` (chave `at-<i>` da ata ou `mc-<id>` do marco; `pt`/`en`/`es` com
  `t` título, `x` texto e `ctx` contexto histórico) prevalece sobre o automático. Ata nunca é apresentada pelo tipo de sessão
  (nada de "Econômica", "Ordinária" etc.): título pelo que aconteceu, texto contando o fato e o bloco "No contexto da época"
  ligando o fato ao Brasil/São Paulo daquele momento (base: `contexto.json`, marcos, sedes, Veneráveis; sem inventar).
  Sem texto editorial, o portal monta título pelos assuntos (`tt`) e o contexto pelos eventos do ano ou pela era.
  **Tarefa diária do card (7h)**: antes de rodar `hoje_whatsapp.py`, veja quais acontecimentos o dia tem (`?hoje=DD-MM`);
  se a capa for uma ata sem entrada em `hoje_textos.json`, escreva a entrada (PT/EN/ES) a partir do resumo `r`/`h` da ata e dos
  dados do portal: título que diga o que aconteceu, 2–3 frases de texto e 1–2 frases de contexto histórico; depois gere o card,
  confira a imagem e faça commit de `hoje_textos.json` junto com `site/hoje/`.
  Envio diário (duas tarefas): e-mail com o card às 7h (nuvem) e WhatsApp Web no Chrome do Ir∴ Fernando às 7h05 (botão
  "Copiar a imagem" da página do card + Ctrl+V na conversa).
  Linha do tempo: a régua fixa mostra as décadas no topo; ao entrar numa década vira a régua dos anos dela
  ("Décadas" volta à lista, "‹ 1940"/"1960 ›" pulam para a vizinha; `rulerSync()` no scroll). Fica logo abaixo da barra de
  seções pela altura real dela (`--navh`, que quebra em duas linhas em telas largas).
- `site/data/marcos.json` — marcos da linha do tempo (lista em ordem cronológica).
- `site/data/i18n/en.json`, `site/data/i18n/es.json` — traduções; `marcos` é um objeto indexado pelo `id` do marco.
- `site/fotos/` — fotos dos marcos (WebP, até 1400 px). `site/img/` — fac-símiles das atas (não mexer).
- `contrib/estado.json` — controle das contribuições recebidas pelo formulário.
- `contrib/pendentes/<id>/` — fotos e proposta de marco aguardando aprovação (fora de `site/`, não é publicado).
- `tools/foto.py` (otimiza foto), `tools/check.py` (valida antes de publicar).
- Compatibilidade: o portal também roda no totem da Loja (TV box Android com WebView antigo). O script de `site/index.html`
  não pode usar sintaxe posterior a ES2018 (`?.`, `??`, `??=`, `||=`, `&&=`, campos de classe etc.); o `tools/check.py` acusa.
  CSS novo (`inset`, `aspect-ratio`, `gap` em flexbox) precisa de alternativa antiga ao lado (ver `.ar` nas páginas do manuscrito
  e as regras `html.no-fgap`: ao criar um flex com `gap`, acrescente a margem equivalente ali).
- Versão do totem: o mesmo `index.html` aberto com `?totem` (atalho `/totem`, em `site/_redirects`) — Modo totem fixo (letra do tamanho normal do site),
  sem o botão de alternar, botões flutuantes "Fechar" (janela aberta) e "Voltar ao topo". Atualiza junto com o portal.
  Descanso de tela do totem: `site/descanso.html` (Fully › Screensaver Wallpaper URL), fotos de `site/fotos/` em transição lenta,
  alternadas com atas manuscritas (folha única ou "mesas" de atas empilhadas, com marca d’água) geradas por
  `tools/descanso_slides.py` em `site/fotos/descanso/`. Nada no descanso pode mencionar o GOB (o script confere as atas).
  Irmãos ilustres no descanso: retrato (recriação artística, sem a plaqueta) + cartão com rótulo, nome e resumo da mini-bio
  (campo `c` em `FOTOS` de `site/descanso.html`; 14 s na tela); a lista dos retratos fica em `ILUSTRES` no script.
  Telas do IHF no descanso (painéis `p-conheca`, `p-padrinho`, `p-pix` juntos e, 7 quadros depois, `p-pix` sozinho — o Pix aparece 2× por ciclo): apadrinhamento
  R$ 50/mês (QR abre e-mail para padrinho@herdeirosdofuturo.org.br) e doação pelo Pix (QR estático BR Code da chave CNPJ
  08.346.099/0001-90, em `site/fotos/descanso/ihf-pix-qr.png`), conforme herdeirosdofuturo.org.br/faca-sua-doacao.php.
  Busca no totem: o teclado do sistema da TV box (Aquario) não responde ao toque e só fecha pelo controle remoto, então
  em `?totem` todo campo de texto/busca fica `readonly` + `inputmode="none"` e abre o teclado da própria página (`#vk`,
  com "Apagar tudo", "espaço" e "Pronto"; fecha também ao tocar fora). Campo de busca novo entra sozinho (MutationObserver).
  Vídeos nunca tocam sozinhos (só após toque do visitante); no totem, links para outros sites (Instagram) não abrem
  e a linha do tempo não mostra os filtros "Mostrar" (tudo sempre ativo).

## Formato de um marco (`site/data/marcos.json`)

```json
{"id":"2026-palavras-do-titulo","ano":2026,"data":"DD/MM/AAAA","tema":"Fraternidade",
 "titulo":"…","texto":"2–3 frases","contexto":"1–2 frases de contexto histórico",
 "atas":[],"fora":true,"fonte":"Contribuição do Ir∴ Fulano (formulário do Acervo)",
 "detalhe":["parágrafo", "parágrafo"],
 "irmaos":[["Nome completo","papel no evento"]],
 "fotos":[{"f":"fotos/2026-evento-desc.webp","l":"legenda","c":"Acervo do Ir∴ Fulano"}]}
```
Temas existentes: Abolição, Cidadania, Cultura e educação, Filantropia, Fraternidade, Fundação, Guerra e paz,
Imprensa, Institucional, Maçonaria, Memória, Política, República, Rito Brasileiro, Sede, Sesquicentenário, Sociedade.
`id` = ano + até 5 primeiras palavras do título, sem acento, minúsculas, com hífens; único.
`fora: true` = marco que não vem das atas (aparece também em "Além das atas").

Tradução (em `en.json` e `es.json`, chave = id):
`{"titulo","texto","contexto","detalhe":[…],"papeis":[…],"fotos":[legendas…]}` — mesmas quantidades de itens do português.
Use "Bro∴"/"H∴" para Ir∴, "Worshipful Master"/"Venerable" para Venerável, "Lodge"/"Logia" para Loja.

## Fluxo das contribuições dos Irmãos (tarefa agendada a cada 2 h)

Fontes:
- Formulário "Portal de Memória da Loja América nº 189 – Contribuições dos Irmãos" (id `1agNJw98j3SxvmHIfOWzMXz9cb1L1PH179kmQfTuI_28`).
- Planilha de respostas: `1fheuioFHOZejrlDbTIVdrXroT7yrSmF479MbCtPJV8c`, aba "Respostas ao formulário 1".
  Leia as colunas pelo **cabeçalho**, não pela posição: A data/hora, B nome, C contato, D assunto, E data/período,
  F local/endereço, G descrição, H quem aparece, I arquivos (links do Drive), J autorização, K e-mail,
  L **tipo da contribuição** ("O que você deseja enviar?"), M **fonte/como confirmar**.
  Linhas antigas sem tipo (L vazia) são "Evento".
- Arquivos: links do Google Drive na coluna "Fotos e documentos" (pasta de uploads do formulário).
- Aprovador: Ir∴ Fernando Piovesana, fermando.piovesana@gmail.com (Gmail conectado).

### Tipos de contribuição (coluna L) e o que cada um gera

| Tipo (começa com) | Proposta | Arquivos que pode alterar (só após aprovação) |
|---|---|---|
| Evento, fotos ou documentos de um evento | marco novo (ou fotos/detalhes num marco existente) | `site/data/marcos.json`, `i18n/en.json`, `i18n/es.json`, `site/fotos/` |
| Correção ou alteração de algo já publicado | lista de alterações pontuais: onde, texto atual, texto proposto, fonte | o arquivo do item citado, exceto os proibidos abaixo |
| Documento, ata, diploma, convite ou recorte | arquivo otimizado + marco ou anexo ao marco/ata correspondente | `site/fotos/`, `marcos.json` (+ i18n) |
| Personagem | entrada nova ou ajuste em `site/data/ilustres.json` (e, se Venerável, `veneraveis.json`) com bio curta, período, destaques e fontes | `ilustres.json`, `veneraveis.json`, `site/fotos/ilustres/`, `site/fotos/veneraveis/` |
| Sede ou endereço | nova sede ou ajuste em `site/data/sedes.json` (endereço, período, fonte) | `sedes.json` |
| Outra sugestão | só um e-mail de resumo ao aprovador, sem alterar arquivos, salvo se for claramente um dos tipos acima | — |

Regras para todos os tipos:
- Não invente fatos: use só o que o Irmão relatou e o que se confirma nas atas/dados existentes. Compare a sugestão com
  `atas.json`, `membros.json`, `marcos.json`, `sedes.json`, `ilustres.json` e diga na proposta se confere, contradiz ou
  não pode ser verificada. Se contradisser as atas, **não altere**: apresente a divergência ao aprovador com as duas fontes.
- Correção de dado vindo das atas ou de transcrição (`site/data/atas.json`, `membros.json`, `site/img/`, transcrições)
  **nunca é aplicada por este fluxo**: vira uma nota em "A conferir" no índice (Indice_Atas_Loja_America.xlsx) e é
  encaminhada ao aprovador para decisão manual.
- Português formal, "Ir∴" antes do nome de Irmão, sem "[?]". Não publique telefone nem e-mail de quem enviou.
- Se faltar a data exata, use a informada e diga que é aproximada.
- Sem autorização marcada (coluna J), ignore a linha.

A cada execução:
1. **Respostas novas** (linhas depois de `ultima_linha_lida`): para cada uma, identifique o tipo (coluna L), baixe os
   arquivos, otimize fotos com `tools/foto.py` para `contrib/pendentes/<id>/` e redija a proposta conforme a tabela.
   Se o envio já está coberto por algo existente, proponha acrescentar em vez de duplicar.
2. Grave a proposta em `contrib/pendentes/<id>/proposta.json` (campo `tipo`; marco PT + traduções EN/ES quando houver
   texto público; para correções, lista `alteracoes` com arquivo, campo, valor atual e valor proposto) e registre em
   `contrib/estado.json` (`propostas`: id, linha, tipo, remetente, status `aguardando`, threadId do e-mail).
3. **Envie e-mail de aprovação** para fermando.piovesana@gmail.com, assunto
   `[Portal Loja América] Aprovação: <título> (#<id>)` (para correção: `Correção: <item> (#<id>)`; para personagem/sede,
   o nome ou endereço), com: tipo, quem enviou, o texto proposto (ou o "antes e depois" nas correções), a verificação
   contra as atas e as fotos anexadas em tamanho reduzido. Peça resposta "ok" para publicar ou a correção desejada.
4. **Respostas do aprovador**: leia os threads das propostas `aguardando`. Mensagem do aprovador (que não seja a enviada
   pela tarefa) dizendo ok/aprovado/pode publicar → publique (passo 5). Pedido de ajuste → ajuste, reenvie no mesmo
   thread e mantenha `aguardando`. "Não"/recusa → status `recusada`, nada publicado.
5. **Publicar**: aplique a proposta aprovada nos arquivos permitidos para o tipo, copie as fotos para `site/fotos/`,
   rode `python3 tools/check.py` (tem de dar ok), commit e push na `main`. O Cloudflare publica sozinho em ~2 minutos.
   Marque `publicada` e responda no thread confirmando, com o link do portal.
6. Atualize `ultima_linha_lida` e faça commit de `contrib/` mesmo quando nada for publicado.

Nunca publique sem a aprovação explícita do aprovador no thread. Nunca altere `site/img/`, `site/data/atas.json`,
`site/data/membros.json` nem as transcrições por este fluxo. Se nada houver de novo, termine sem enviar e-mail.

## Instagram: seções IHF e SCORB e linha do tempo da Loja (tarefa diária)

Arquivos: `site/data/ihf.json` e `site/data/scorb.json` (lista em ordem cronológica do acontecimento) e fotos em
`site/fotos/insta/<código>_<n>.webp` (até 4 por post, 1080 px, WebP). Formato de um item:
`{"id":"<código do post>","d":"AAAA-MM-DD (data do acontecimento)","dp":"AAAA-MM-DD (data do post)","f":["fotos/insta/..."],
"pt":{"t":"título","x":"1–2 frases"},"en":{...},"es":{...},"ano":2026 (só se também estiver na linha da Loja)}`.

Perfis: @arlsamerica189 (Loja), @herdeiros.do.futuro (IHF), @scorb.ritobrasileiro (SCORB) e @grandeorientesp (GOSP: só posts
que citam a Loja América). Controle em `contrib/estado.json`, chave `instagram` (`posts_vistos`, `incluidos_ate`).

Regras:
- Só eventos e notícias: sessões, iniciações e elevações, fundações, posses, homenagens, ações sociais, parcerias, doações
  recebidas, aniversários com evento, palestras. Fora: datas comemorativas, frases, convites, pedidos de doação, campanhas
  genéricas e textos de conscientização.
- Texto redigido a partir da legenda (sem inventar), em PT/EN/ES; data do acontecimento quando diferente da do post; se a
  legenda trouxer data impossível, usar a do post e escrever "(data aproximada)".
- Posts do IHF vão para `ihf.json`; do SCORB para `scorb.json`; da Loja (e do GOSP que citem a Loja) viram marco na linha
  do tempo da Loja.
- Os mais relevantes para a Loja (fundações, aniversários do IHF/SCORB, novas unidades, eventos no templo da Loja, Irmãos da
  Loja homenageados ou à frente) ficam nos dois lugares: item na seção + marco em `marcos.json` (com `"ano"` no item).
  Os demais ficam só na seção do IHF ou do SCORB.
- Do GOSP só entram posts que digam respeito à Loja América nº 189 (a Loja, seus Irmãos, o IHF, o SCORB ou eventos no templo da Loja); os demais só vão para `posts_vistos`.
- Se a legenda divergir de um dado do portal (nome, data), vale o do portal; a divergência vai no aviso. Ex.: o iniciado de 09/12/2026 é Adriano **Marcos** Gotola (o Instagram escreveu "Arthur").
- Coleta pelo Chrome do usuário: ler o perfil e, para cada post novo, a página `instagram.com/p/<código>/embed/captioned/`
  (legenda e fotos); a página normal do post pode dar HTTP 429. Não usar a API interna do Instagram.
