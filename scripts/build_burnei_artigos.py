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
    ('Quando cobrar virou assediar?', 'quando-cobrar-virou-assediar',
     'Entre o direito de liderar e o direito de ser respeitado, existe uma fronteira que empresas, gestores e trabalhadores precisam aprender a reconhecer.', 'quando-cobrar-virou-assediar.jpg',
     'Uma gestora e um trabalhador conversam com seriedade e respeito, sentados em lados opostos de uma mesa.'),
    ('Por que tanta gente boa adoece fazendo um trabalho em que acredita?', 'por-que-tanta-gente-boa-adoece',
     'Sustentável é o que dura… e nada dura feito por pessoas esgotadas.', 'por-que-tanta-gente-boa-adoece.jpg',
     None),
    ('Burnout não é doença!', 'burnout-nao-e-doenca',
     'Pelo menos, não para a OMS. Isso não diminui o problema.', 'burnout-nao-e-doenca.jpg',
     'Pilha de livros com as lombadas CID-11, Saúde Mental, Burnout e Trabalho, com um estetoscópio por cima'),
    ('A empresa bateu todas as metas. E as pessoas bateram na empresa. E agora?', 'a-empresa-bateu-todas-as-metas',
     None, 'a-empresa-bateu-todas-as-metas.jpg', None),
    ('Burnout não é mimimi. É um dado.', 'burnout-nao-e-mimimi',
     'Burnout não é fraqueza... não é mimimi... É um dado.', 'burnout-nao-e-mimimi.jpg',
     'Homem segura um bilhete com a palavra mimimi riscada e uma folha com o gráfico de afastamentos por saúde mental e os dizeres dado real'),
]

# Metadados de artigos exclusivos do BURNEI!, sem publicação no site SM.
EXCLUSIVOS = {
    'Quando cobrar virou assediar?': {
        "data": "2026-12-31",
        "resumo": 'Entre o direito de liderar e o direito de ser respeitado, existe uma fronteira que empresas, gestores e trabalhadores precisam aprender a reconhecer.',
        "imagemAlt": 'Uma gestora e um trabalhador conversam com seriedade e respeito, sentados em lados opostos de uma mesa.',
    },
}

e = html.escape


def com_marca(origem, destino):
    """Copia a foto da capa com a marca BURNEI! (logo sobre fundo branco) no canto inferior direito.
    Fotos próprias do burnei ficam em scripts/burnei_capas/<capa>; as demais vêm do editorial.json do site SM."""
    from PIL import Image, ImageDraw
    foto = Image.open(origem).convert('RGB')
    if foto.width > 1600:
        foto = foto.resize((1600, round(1600 * foto.height / foto.width)), Image.LANCZOS)
    logo = Image.open(RAIZ / 'scripts/burnei_capas/_marca-burnei.png').convert('RGBA')
    lw = round(foto.width * 0.11)
    logo = logo.resize((lw, round(lw * logo.height / logo.width)), Image.LANCZOS)
    pad, m = round(lw * 0.12), round(foto.width * 0.025)
    caixa = Image.new('RGBA', (logo.width + 2 * pad, logo.height + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(caixa).rounded_rectangle((0, 0, caixa.width - 1, caixa.height - 1), radius=pad, fill=(255, 255, 255, 255))
    caixa.alpha_composite(logo, (pad, pad))
    foto.paste(caixa, (foto.width - caixa.width - m, foto.height - caixa.height - m), caixa)
    foto.save(destino, 'JPEG', quality=84, optimize=True, progressive=True)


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


def corpo_markdown(texto, titulo):
    """Renderiza títulos, ênfase, listas e links HTTPS do manuscrito editorial."""
    def inline(valor):
        valor = e(valor)
        valor = re.sub(r'\[([^\]\n]+)\]\((https://[^\s)]+)\)', r'<a href="\2">\1</a>', valor)
        valor = re.sub(r'\*\*([^*\n]+)\*\*', r'<strong>\1</strong>', valor)
        return re.sub(r'(?<!\*)\*([^*\n]+)\*(?!\*)', r'<em>\1</em>', valor)

    saida = []
    for bloco in re.split(r'\n\s*\n', texto.strip().removeprefix(titulo).strip()):
        if bloco.startswith('## '):
            saida.append('<h2>' + inline(bloco[3:]) + '</h2>')
        elif all(linha.startswith('- ') for linha in bloco.splitlines()):
            saida.append('<ul>' + ''.join('<li>' + inline(linha[2:]) + '</li>' for linha in bloco.splitlines()) + '</ul>')
        else:
            saida.append('<p>' + inline(bloco).replace('\n', '<br>') + '</p>')
    return '\n'.join(saida)


def data_br(iso):
    a, m, d = iso.split('-')
    return f'{d}/{m}/{a}'


def main():
    dados = json.loads((FONTE / 'data/editorial.json').read_text(encoding='utf-8'))
    todos = {x['titulo']: x for x in dados['artigos'] + dados['posts']}
    todos.update(EXCLUSIVOS)
    itens = []
    for titulo, slug, resumo, capa, alt in SELECAO:
        x = todos[titulo]
        if capa.endswith('.jpg'):
            propria = RAIZ / 'scripts/burnei_capas' / capa
            com_marca(propria if propria.exists() else FONTE / x['imagem'], SITE / 'capas/artigos' / capa)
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
               f'{(corpo_markdown if i["titulo"] in EXCLUSIVOS else corpo)(i["texto"], i["titulo"])}\n</div></article>\n'
               f'<section><div class="wrap prose">\n{leia_tambem(i)}\n'
               '<div class="actions"><a class="btn" href="/palestras/">Palestra Burnout Sem Lados</a><a class="btn ghost" href="/o-livro/">Conheça o livro</a></div>\n</div></section>')

    # página inicial: nota da NR-1 (mantida à mão) e os dois textos mais recentes, em cartões
    def chamada(i):
        return (f'<article><img class="thumb" src="{i["capa"]}" alt="{e(i["alt"])}"><p class="kicker">Artigo</p>'
                f'<h3><a href="/artigos/{i["slug"]}/">{e(i["titulo"])}</a></h3><p>{e(i["resumo"])}</p></article>')
    inicio = SITE / 'index.html'
    nr1 = re.search(r'<article>(?:<img[^>]*>)?<p class="kicker">NR-1</p>.*?</article>', inicio.read_text(encoding='utf-8'), re.S).group(0)
    bloco = ('<!-- artigo-destaque -->\n<h2>Agora no BURNEI!</h2>\n<div class="news">\n' + nr1 + '\n'
             + '\n'.join(chamada(i) for i in itens[:2])
             + '\n</div><p class="mais"><a href="/artigos/">Todos os artigos →</a></p>\n<!-- /artigo-destaque -->\n')
    inicio = SITE / 'index.html'
    t = inicio.read_text(encoding='utf-8')
    if '<!-- artigo-destaque -->' in t:
        t = re.sub(r'<!-- artigo-destaque -->.*?<!-- /artigo-destaque -->\n', lambda _: bloco, t, flags=re.S)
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

