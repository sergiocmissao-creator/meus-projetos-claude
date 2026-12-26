#!/usr/bin/env python3
"""Gera /artigos/ do burnei.com.br a partir de sergiomissao-site/data/editorial.json.

Só entram os textos listados em SELECAO (saúde mental, esgotamento, assédio e afins).
Cabeçalho, aviso de ajuda e rodapé são copiados de burnei-site/leituras/index.html.
Os textos publicados são os de scripts/burnei_textos/<slug>.md (versão editorial, sem primeira pessoa).
Regras do Burnei: sem nome do autor, sem links pessoais (por isso sem link do LinkedIn).
Uso, na raiz do repositório: python3 scripts/build_burnei_artigos.py
"""
import html, json, re, shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITE = RAIZ / 'burnei-site'
FONTE = RAIZ / 'sergiomissao-site'
BASE = 'https://burnei.com.br'
ASSINATURA = 'Redação BURNEI!'

# titulo no editorial.json, slug, resumo (frase do próprio texto), capa, texto alternativo
SELECAO = [
    ('Por que tanta gente boa adoece fazendo um trabalho em que acredita?', 'por-que-tanta-gente-boa-adoece',
     'Sustentável é o que dura… e nada dura feito por pessoas esgotadas.', 'vinculo.svg',
     'Dois círculos entrelaçados'),
    ('Burnout não é doença!', 'burnout-nao-e-doenca',
     'Pelo menos, não para a OMS. Isso não diminui o problema.', 'contexto.svg',
     'O código QD85 da CID-11'),
    ('A empresa bateu todas as metas. E as pessoas bateram na empresa. E agora?', 'a-empresa-bateu-todas-as-metas',
     None, 'a-empresa-bateu-todas-as-metas.jpg', None),
    ('Burnout não é mimimi. É um dado.', 'burnout-nao-e-mimimi',
     'Burnout não é fraqueza... não é mimimi... É um dado.', 'bateria.svg',
     'Bateria quase descarregada'),
]

e = html.escape


def corpo(texto, titulo):
    saida = []
    # os posts repetem o título na primeira linha
    texto = texto.strip().removeprefix(titulo)
    for bloco in re.split(r'\n\s*\n', texto.strip()):
        bloco = bloco.strip()
        if not bloco or bloco.startswith('#Na'):
            continue
        if bloco.startswith('## '):
            saida.append(f'<h2>{e(bloco[3:])}</h2>')
        elif bloco.startswith('> '):
            saida.append(f'<blockquote><p>{e(bloco[2:])}</p></blockquote>')
        else:
            saida.append('<p>' + e(bloco).replace('\n', '<br>') + '</p>')
    return '\n'.join(saida)


def data_br(iso):
    a, m, d = iso.split('-')
    return f'{d}/{m}/{a}'


def main():
    dados = json.loads((FONTE / 'data/editorial.json').read_text(encoding='utf-8'))
    todos = {x['titulo']: x for x in dados['artigos'] + dados['posts']}
    itens = []
    for titulo, slug, resumo, capa, alt in SELECAO:
        x = todos[titulo]
        if capa.endswith('.jpg'):
            shutil.copyfile(FONTE / x['imagem'], SITE / 'capas/artigos' / capa)
        itens.append(dict(titulo=titulo, slug=slug, data=x['data'],
                          texto=(RAIZ / 'scripts/burnei_textos' / f'{slug}.md').read_text(encoding='utf-8'),
                          resumo=resumo or x['resumo'], capa=f'/capas/artigos/{capa}',
                          alt=alt or x['imagemAlt']))
    itens.sort(key=lambda i: i['data'], reverse=True)

    modelo = (SITE / 'leituras/index.html').read_text(encoding='utf-8')
    head = modelo[:modelo.index('<title>')]
    fontes = re.search(r'<link rel="preconnect".*?<link rel="stylesheet" href="/assets/site\.css\?v=\d+">', modelo, re.S).group(0)
    cabecalho = modelo[modelo.index('<body>'):modelo.index('<main id="conteudo">')]
    cabecalho = cabecalho.replace(' aria-current="page"', '').replace(
        '<a href="/artigos/">', '<a href="/artigos/" aria-current="page">').replace('comprar-menu-leituras', 'comprar-menu-artigos')
    fim = modelo[modelo.index('</main>') + len('</main>'):]

    def pagina(caminho, titulo, desc, imagem, tipo, miolo):
        url = f'{BASE}/{caminho}/'
        meta = (f'<title>{e(titulo)} | BURNEI!</title>\n<meta name="description" content="{e(desc)}">\n'
                f'<link rel="canonical" href="{url}">\n<meta property="og:type" content="{tipo}">\n'
                '<meta property="og:locale" content="pt_BR">\n<meta property="og:site_name" content="BURNEI!">\n'
                f'<meta property="og:title" content="{e(titulo)} | BURNEI!">\n<meta property="og:description" content="{e(desc)}">\n'
                f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{BASE}{imagem}">\n'
                '<meta name="twitter:card" content="summary_large_image">\n<meta name="theme-color" content="#F5EEE4">\n')
        destino = SITE / caminho / 'index.html'
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(f'{head}{meta}{fontes}\n</head>\n{cabecalho}<main id="conteudo">\n{miolo}\n</main>{fim}', encoding='utf-8')

    def cartao(i):
        return (f'<a class="card artigo-card" href="/artigos/{i["slug"]}/"><img src="{i["capa"]}" alt="{e(i["alt"])}" width="1200" height="675" loading="lazy">'
                f'<h3>{e(i["titulo"])}</h3><p>{e(i["resumo"])}</p><p class="small muted"><time datetime="{i["data"]}">{data_br(i["data"])}</time></p><span class="go">Ler o texto →</span></a>')

    def assinado(i):
        return f'<p class="small muted">{ASSINATURA} · <time datetime="{i["data"]}">{data_br(i["data"])}</time></p>'

    def leia_tambem(atual):
        dois = [o for o in itens if o is not atual][:2]
        links = ''.join(f'<li><a href="/artigos/{o["slug"]}/">{e(o["titulo"])}</a></li>' for o in dois)
        return f'<h2>Leia <span>também</span></h2>\n<ul>{links}</ul>'

    pagina('artigos', 'Artigos sobre burnout e saúde mental no trabalho',
           'Textos sobre burnout, esgotamento e saúde mental no trabalho, na íntegra.', '/livro.jpg', 'website',
           '<div class="wrap page-head">\n<p class="kicker">Compreender. Acolher. Reconstruir.</p>\n<h1>Artigos sobre <span>burnout</span></h1>\n'
           '<p class="lead">Saúde mental, esgotamento e o trabalho como ele é: reflexões para quem lidera e para quem é liderado.</p>\n</div>\n'
           '<section><div class="wrap"><div class="grid c2">\n' + '\n'.join(cartao(i) for i in itens) + '\n</div></div></section>')

    for i in itens:
        og = '/livro.jpg' if i['capa'].endswith('.svg') else i['capa']
        pagina(f'artigos/{i["slug"]}', i['titulo'], i['resumo'], og, 'article',
               f'<div class="wrap page-head">\n<p class="kicker"><a href="/artigos/">Artigos</a></p>\n<h1>{e(i["titulo"])}</h1>\n'
               f'{assinado(i)}\n</div>\n'
               f'<article class="wrap"><div class="prose">\n<img class="artigo-capa" src="{i["capa"]}" alt="{e(i["alt"])}" width="1200" height="675">\n'
               f'{corpo(i["texto"], i["titulo"])}\n</div></article>\n'
               f'<section><div class="wrap prose">\n{leia_tambem(i)}\n'
               '<div class="actions"><a class="btn" href="/palestras/">Palestra Burnout Sem Lados</a><a class="btn ghost" href="/o-livro/">Conheça o livro</a></div>\n</div></section>')

    # página inicial: o texto mais recente, na íntegra, com o "Leia também"
    d = itens[0]
    bloco = (f'<!-- artigo-destaque -->\n<section aria-labelledby="t-artigo"><div class="wrap prose">\n'
             f'<p class="kicker">Artigo em destaque</p>\n<h2 id="t-artigo">{e(d["titulo"])}</h2>\n{assinado(d)}\n'
             f'{corpo(d["texto"], d["titulo"])}\n{leia_tambem(d)}\n'
             '<p><a href="/artigos/">Todos os artigos →</a></p>\n</div></section>\n<!-- /artigo-destaque -->\n')
    inicio = SITE / 'index.html'
    t = inicio.read_text(encoding='utf-8')
    if '<!-- artigo-destaque -->' in t:
        t = re.sub(r'<!-- artigo-destaque -->.*?<!-- /artigo-destaque -->\n', lambda _: bloco, t, flags=re.S)
    else:
        t = t.replace('<section class="book-pitch"', bloco + '<section class="book-pitch"', 1)
    inicio.write_text(t, encoding='utf-8')

    # menu: "Artigos" logo depois de "Leituras" em todas as páginas
    for p in SITE.rglob('*.html'):
        t = p.read_text(encoding='utf-8')
        if '<a href="/artigos/"' not in t:
            t = re.sub(r'(<li><a href="/leituras/"(?: aria-current="page")?>Leituras</a></li>)', r'\1<li><a href="/artigos/">Artigos</a></li>', t)
        t = re.sub(r'/assets/site\.css\?v=\d+', '/assets/site.css?v=20261226', t)
        p.write_text(t, encoding='utf-8')

    mapa = SITE / 'sitemap.xml'
    t = mapa.read_text(encoding='utf-8')
    for caminho in ['artigos'] + [f'artigos/{i["slug"]}' for i in itens]:
        loc = f'<loc>{BASE}/{caminho}/</loc>'
        if loc not in t:
            t = t.replace('</urlset>', f'  <url>{loc}</url>\n</urlset>')
    mapa.write_text(t, encoding='utf-8')


if __name__ == '__main__':
    main()
