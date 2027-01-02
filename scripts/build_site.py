"""Gerador do site misson.com.br.

Uso: python3 scripts/build_site.py            (produção)
     SITE_PREVIEW=1 python3 scripts/build_site.py   (prévia: mostra blocos "a preencher")

Conteúdo editorial (artigos e posts) vem de sergiomissao-site/data/editorial.json.
Cada item aceita o campo "tema" (um dos TEMAS abaixo); sem ele, entra em "Liderança e gestão".
"""
from pathlib import Path
import re, json, html, os
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'sergiomissao-site'
OUT.mkdir(exist_ok=True)
E = html.escape
BASE = 'https://misson.com.br'
PREVIEW = os.environ.get('SITE_PREVIEW') == '1'
pages = {}          # path -> title (entram no sitemap)
noindex_pages = set()

WA_NUMBER = '5511910880128'
AGENDA = '/agendar/'  # página de escolha: conversa inicial ou sessão (dez/2026)
AGENDA_50 = 'https://calendar.app.google/fySRLxRJPkQRfTRTA'  # sessão de 50 min, R$ 445,00
PIX = 'af97f0c6-adb4-438e-a994-2406b0f6172d'  # chave Pix aleatória (dez/2026)

def _emv(id_, val):
    return id_ + f'{len(val):02d}' + val

def _crc16(payload):
    crc = 0xFFFF
    for b in payload.encode('utf-8'):
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f'{crc:04X}'

def pix_copia_cola(chave, valor, nome='SERGIO MISSAO', cidade='SAO PAULO', txid='SESSAO50'):
    """BR Code estático do Pix (padrão EMV do Banco Central), com valor fixo."""
    p = (_emv('00','01') + _emv('26', _emv('00','br.gov.bcb.pix') + _emv('01',chave))
         + _emv('52','0000') + _emv('53','986') + _emv('54',valor) + _emv('58','BR')
         + _emv('59',nome[:25]) + _emv('60',cidade[:15]) + _emv('62', _emv('05',txid)) + '6304')
    return p + _crc16(p)

PIX_50 = pix_copia_cola(PIX, '445.00')
try:  # gera o QR Code em SVG; sem a biblioteca, mantém o arquivo já existente
    import qrcode, qrcode.image.svg
    qrcode.make(PIX_50, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=10, border=2).save(str(OUT/'img/pix-sessao-50.svg'))
except ImportError:
    pass
AGENDA_50_PIX = 'https://calendar.google.com/calendar/appointments/schedules/AcZssZ1keBiaYtRyuRBuf76HkwsHeHRcTNBWFpeHziNqVzQolV3d4jkZ0srAidkMvz63TDDme1cICLgn'  # agenda de 50 min SEM Stripe, para quem paga por Pix: preencher quando existir
AGENDA_15 = 'https://calendar.google.com/calendar/appointments/schedules/AcZssZ2lK6d2fXd6nt-rnNxRc5NU70pUle0Vi8ovuJGdjMtFQy7DcI8zKdWE5eqWank7tqZ7nvG3GfJM'  # conversa inicial de 15 min: preencher quando a agenda existir
EMAIL = 'mailto:contato@sergiomissao.com.br'
BURNEI = 'https://burnei.com.br'
LIVRO = 'BURNEI! E agora?'

def write(path, text):
    p = OUT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')

def wa_text(text):
    return 'https://wa.me/' + WA_NUMBER + '?text=' + quote(text)

def wa(service):
    return wa_text('Olá! Gostaria de conversar sobre ' + service + '. Vim pelo site misson.com.br.')

def cta(service, label='Solicitar proposta'):
    return '<a class="button" href="'+E(wa(service))+'">'+E(label)+'</a>'

def msg_choice(service, label='Enviar mensagem', cls='button', opt_cls=('button', 'button secondary'), wa_url=None):
    """Botão de mensagem que se abre em dois: WhatsApp e e-mail (dez/2026). Funciona sem JavaScript."""
    wa_url = wa_url or wa(service)
    mail = (EMAIL + '?subject=' + quote('Contato pelo site: ' + service)
            + '&body=' + quote('Olá! Gostaria de conversar sobre ' + service + '. Vim pelo site misson.com.br.'))
    return ('<details class="msg-choice"><summary class="' + cls + '">' + E(label) + '</summary>'
            '<span class="msg-options" role="group" aria-label="Enviar mensagem por">'
            '<a class="' + opt_cls[0] + '" href="' + E(wa_url) + '" target="_blank" rel="noopener">WhatsApp</a>'
            '<a class="' + opt_cls[1] + '" href="' + E(mail) + '">E-mail</a></span></details>')

def pair(service, msg_label='Enviar mensagem', book_label='Agendar'):
    """Dois botões: mensagem (abre WhatsApp ou e-mail) e agendamento (agenda Google embutida em /agendar/)."""
    return (msg_choice(service, msg_label)
            + '<a class="button secondary" href="'+AGENDA+'">'+E(book_label)+'</a>')

def talk_pair(service):
    """Palestras: mensagem por WhatsApp ou e-mail."""
    return ('<a class="button" href="'+E(wa(service))+'">Enviar mensagem pelo WhatsApp</a>'
            '<a class="button secondary" href="'+EMAIL+'?subject='+quote('Palestra: '+service.replace('a palestra ',''))+'">Enviar e-mail</a>')

def closing(title, text, service):
    return section(title, '<p class="reading">'+E(text)+'</p><div class="actions">'+pair(service)+'</div>')

def link(url, label, cls='text-link', ext=False):
    extra = ' target="_blank" rel="noopener"' if ext else ''
    return f'<a class="{cls}" href="{E(url)}"{extra}>{E(label)}</a>'

def livro_link(label=None):
    """Toda menção ao livro leva ao site próprio (pedido de 25/11/2026)."""
    return '<a class="text-link" href="'+BURNEI+'" target="_blank" rel="noopener">'+E(label or LIVRO)+'</a>'

def ul(items):
    return '<ul>'+''.join('<li>'+E(x)+'</li>' for x in items)+'</ul>'

def ol(items):
    return '<ol class="steps">'+''.join('<li><strong>'+E(t)+'</strong>'+(('<span>'+E(d)+'</span>') if d else '')+'</li>' for t,d in items)+'</ol>'

def section(title, content, id='', cls=''):
    return (f'<section class="section{(" "+cls) if cls else ""}"'+(f' id="{id}"' if id else '')
            +f'><div class="wrap"><h2>{E(title)}</h2>{content}</div></section>')

def hero(tag, title, intro, action='', img='', crumb=''):
    return ('<section class="page-hero"><div class="wrap">'+crumb+'<div class="hero-grid"><div><p class="eyebrow">'+E(tag)
            +'</p><h1>'+E(title)+'</h1><p class="lead">'+E(intro)+'</p><div class="actions">'+action+'</div></div>'+img+'</div></div></section>')

RESPONSIVE = {}  # imagens com versão -800 para celular
for f in (OUT/'images/cooperativismo').glob('coop-*-800.jpg'):
    RESPONSIVE['images/cooperativismo/'+f.name.replace('-800.jpg','.jpg')] = 'images/cooperativismo/'+f.name

def image(src, alt, cls='', eager=False, sizes='(max-width: 700px) 100vw, 50vw'):
    extra = ''
    if src in RESPONSIVE:
        extra = f' srcset="/{RESPONSIVE[src]} 800w, /{src} 1672w" sizes="{sizes}" width="1672" height="941"'
    return f'<img class="{cls}" src="/{src}" alt="{E(alt)}"{extra} loading="'+('eager' if eager else 'lazy')+'" decoding="async"'+(' fetchpriority="high"' if eager else '')+'>'

def ilus(src, alt, cls='', eager=False, note='Imagem ilustrativa', sizes='(max-width: 700px) 100vw, 50vw'):
    """Imagens ilustrativas ficam identificadas como tal."""
    return '<figure class="ilus '+cls+'">'+image(src, alt, '', eager, sizes)+'<figcaption>'+E(note)+'</figcaption></figure>'

def preview_only(html_):
    return html_ if PREVIEW else ''

def depoimento():
    return preview_only('<aside class="todo" aria-label="Pendência da prévia"><strong>Depoimento real – a preencher</strong><p>Bloco visível só na prévia. Entra no site quando houver depoimento autorizado, com nome, cargo e cooperativa ou empresa.</p></aside>')

def crumbs(items):
    """items: [(url, label), ..., (None, página atual)]"""
    parts = []
    for url, label in items:
        parts.append(link(url, label, 'crumb') if url else '<span aria-current="page">'+E(label)+'</span>')
    return '<nav class="breadcrumb" aria-label="Você está em">'+' <span aria-hidden="true">›</span> '.join(parts)+'</nav>'

def faq(items):
    return '<div class="faq">'+''.join('<details><summary>'+E(q)+'</summary><p>'+E(a)+'</p></details>' for q,a in items)+'</div>'

CTA_LABEL = 'Fale conosco'
NAV = [('palestras','Palestras'),('mentoria','Mentoria'),('consultoria','Consultoria'),('conteudos','Conteúdos'),('sobre','Sobre')]
CONTEUDO_PATHS = ('artigos','posts','quem-voce-contrataria','decisor-por-um-dia','como-funciona-simulacao-entrevista','conteudos')

def current_section(path):
    top = path.split('/')[0] if path else ''
    if top in CONTEUDO_PATHS: return 'conteudos'
    return top

HEADER_ASSETS = '<meta name="theme-color" content="#001F42"><link rel="stylesheet" href="/assets/header.css"><script defer src="/assets/header.js"></script>'

def header_html(path=''):
    cur = current_section(path)
    menu = ''.join(f'<a href="/{slug}/"'+(' aria-current="page"' if cur==slug else '')+f'>{name}</a>' for slug,name in NAV)
    return (f'<a class="skip" href="#conteudo">Pular para o conteúdo</a><header class="site-header"><div class="wrap topbar">'
            f'<a class="brand" href="/" aria-label="Misson, página inicial"><img src="/MO-Misson-A2-Branco-Turquesa.svg" alt="Misson — Propósito em ação" width="208" height="48"></a>'
            f'<nav id="nav" aria-label="Principal">{menu}<a class="nav-cta" href="/contato/">{CTA_LABEL}</a></nav>'
            f'<a class="header-cta" href="/contato/">{CTA_LABEL}</a>'
            f'<button id="menu-button" type="button" aria-expanded="false" aria-controls="nav" aria-label="Menu"><span class="mtxt">Menu </span><span aria-hidden="true">☰</span></button></div></header>')

def footer_html():
    col = lambda title, items: '<div><strong>'+title+'</strong>'+''.join(f'<a href="{E(u)}"'+(' target="_blank" rel="noopener"' if u.startswith('http') and 'wa.me' not in u else '')+f'>{E(l)}</a>' for u,l in items)+'</div>'
    return ('<footer class="site-footer"><div class="wrap footer-grid"><div><a class="brand" href="/"><img src="/MO-Misson-A2-Branco-Turquesa.svg" alt="Misson — Propósito em ação" width="200" height="46" style="width:100%;max-width:200px;height:auto"></a><p>Palestras, mentoria e consultoria em liderança, comunicação, governança e cultura.</p><p>Para profissionais e empresas.</p></div>'
            + col('Serviços', [('/palestras/','Palestras'),('/mentoria/','Mentoria'),('/consultoria/','Consultoria'),('/treinamentos/','Treinamentos')])
            + col('Para quem contrata', [('/organizadores/','Para organizadores'),('/palestras/#fichas','Fichas das palestras'),('/contato/','Contato e propostas')])
            + col('Conteúdos', [('/conteudos/','Todos os conteúdos'),('/artigos/','O Lado B da Liderança'),('/posts/','Posts'),('/quem-voce-contrataria/','Quem você contrataria?'),('/decisor-por-um-dia/','Decisor por um Dia')])
            + col('Contato', [(wa('uma proposta'),'WhatsApp: +55 11 91088-0128'),('mailto:contato@sergiomissao.com.br','contato@sergiomissao.com.br'),('https://www.linkedin.com/in/missao','LinkedIn'),('https://www.instagram.com/sergio.missao','Instagram')])
            + '</div><p class="wrap copyright">© <span id="ano">2026</span> Sérgio Missão · Misson</p></footer>')

def page(path, title, desc, body, og='foto-palco.jpg', theme='', noindex=False, og_alt='', extra_head=''):
    url = BASE + ('/'+path+'/' if path else '/')
    schema = {'@context':'https://schema.org','@type':'WebPage','name':title,'description':desc,'url':url,'inLanguage':'pt-BR'}
    if not path:
        schema = {'@context':'https://schema.org','@type':'Person','name':'Sérgio Missão','jobTitle':'Estratégia e Desenvolvimento','url':BASE,'image':BASE+'/foto-palco.jpg','sameAs':['https://www.linkedin.com/in/missao','https://www.instagram.com/sergio.missao']}
    robots = '<meta name="robots" content="noindex">' if noindex else ''
    markup = (f'<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
              f'<title>{E(title)+' | ' if path else ''}Misson · Propósito em ação</title><meta name="description" content="{E(desc)}">{robots}<link rel="canonical" href="{url}"><link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png"><link rel="icon" type="image/png" sizes="512x512" href="/favicon-512.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">'
              f'<meta property="og:type" content="website"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="Misson · Propósito em ação">'
              f'<meta property="og:title" content="{E(title if path else 'Misson · Propósito em ação')}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">'
              f'<meta property="og:image" content="{BASE}/{og}"><meta property="og:image:alt" content="{E(og_alt or title)}"><meta name="twitter:card" content="summary_large_image">'
              f'<link rel="preload" href="/assets/fonts/missao-regular.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/assets/fonts/missao-bold.woff2" as="font" type="font/woff2" crossorigin>'
              f'<link rel="stylesheet" href="/assets/site.css">{HEADER_ASSETS}{extra_head}<script defer src="/assets/site.js"></script><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script></head>'
              f'<body{(" class=\"theme-"+theme+"\"") if theme else ""}>\n{header_html(path)}\n<main id="conteudo">{body}</main>{footer_html()}</body></html>')
    write((path+'/' if path else '')+'index.html', markup)
    if noindex: noindex_pages.add(path)
    else: pages[path] = title

# ---------------------------------------------------------------- formulários (Netlify Forms)
def field(name, label, required=False, kind='text', placeholder='', options=None, hint=''):
    req = ' required aria-required="true"' if required else ''
    mark = ' <span class="req" aria-hidden="true">*</span>' if required else ' <span class="opt">(opcional)</span>'
    fid = 'f-'+name
    hint_html = f'<small id="{fid}-dica">{E(hint)}</small>' if hint else ''
    desc = f' aria-describedby="{fid}-dica"' if hint else ''
    if kind == 'textarea':
        ctl = f'<textarea id="{fid}" name="{name}" rows="4"{req}{desc}></textarea>'
    elif kind == 'select':
        ctl = f'<select id="{fid}" name="{name}"{req}{desc}><option value="">Selecione</option>'+''.join(f'<option>{E(o)}</option>' for o in options)+'</select>'
    else:
        ctl = f'<input id="{fid}" name="{name}" type="{kind}"'+(f' placeholder="{E(placeholder)}"' if placeholder else '')+f'{req}{desc}>'
    return f'<div class="field"><label for="{fid}">{E(label)}{mark}</label>{ctl}{hint_html}</div>'

def form(name, fields, submit, purpose):
    return (f'<form class="form" name="{name}" method="POST" action="/obrigado/" data-netlify="true" netlify-honeypot="bot-field" data-form-version="2">'
            f'<input type="hidden" name="form-name" value="{name}">'
            '<p class="honeypot" hidden><label>Não preencha este campo: <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>'
            '<p class="form-note">Campos com <span class="req">*</span> são obrigatórios. '+E(purpose)+'</p>'
            + ''.join(fields) + f'<button class="button" type="submit">{E(submit)}</button></form>')

def contato_form():
    return form('contato', [
        field('nome','Nome',True),
        field('retorno','E-mail ou telefone para retorno',True,hint='Usado só para responder a esta mensagem.'),
        field('interesse','Assunto',kind='select',options=['Palestra','Mentoria','Consultoria','Treinamento','Livro BURNEI! E agora?','Ainda não sei qual serviço']),
        field('organizacao','Empresa ou organização'),
        field('mensagem','O que você precisa resolver?',True,'textarea',hint='Inclua público, data e cidade, se houver evento.'),
    ], 'Enviar mensagem', 'As informações servem para responder ao seu contato. Não são usadas para outra finalidade.')

# ---------------------------------------------------------------- palestras
talks = [
 {'slug':'burnout-sem-lados','title':'Burnout Sem Lados','tag':'Pessoas, pressão e responsabilidade','intro':'Empresa e empregado na mesma conversa sobre pressão, limites e responsabilidade.',
  'public':'Lideranças, RH, executivos e equipes que precisam conversar sobre as relações de trabalho e a pressão por resultados.',
  'short':'Lideranças, RH e equipes',
  'when':'SIPAT, encontros de liderança, eventos corporativos e ações de desenvolvimento que abordam cultura, limites e responsabilidade nas relações de trabalho.',
  'proposal':'Uma conversa sobre cultura, liderança, limites, protagonismo e produtividade sustentável. O ponto de partida é olhar o papel da organização e de quem trabalha nela, com espaço para discutir escolhas do dia a dia.',
  'discuss':'Como a pressão por resultado vira adoecimento, e o que cabe à empresa, à liderança e a cada pessoa.',
  'topics':['Pressão por desempenho e expectativas de trabalho','O papel da liderança e dos colaboradores','Limites e comunicação nas relações profissionais','Cultura e responsabilidade compartilhada','Bem-estar e continuidade dos resultados'],
  'learning':['Reconhecer situações que merecem uma conversa sobre pressão e limites','Distinguir responsabilidades da liderança e da equipe','Formular perguntas para discutir práticas de trabalho e expectativas'],
  'duration':'60 a 90 minutos, ajustável à programação do evento.',
  'formats':'Palestra para eventos corporativos, SIPAT, convenções e encontros de liderança.',
  'img':'img/palestras/burnout-sem-lados.jpg','alt':'Burnout Sem Lados: um palito de fósforo queimando nas duas pontas e a pergunta: quando os dois lados pressionam, o que sobra no meio?'},
 {'slug':'desaprenda-a-liderar','title':'Desaprenda a Liderar','tag':'Liderança além do cargo','intro':'O que trouxe você até a liderança pode estar dificultando o seu próximo passo como líder.',
  'public':'Diretores, gerentes, coordenadores, líderes recém-promovidos, futuros sucessores e profissionais de RH e educação corporativa.',
  'short':'Gestores e novos líderes',
  'when':'Encontros de gestores, programas de sucessão e momentos em que a organização precisa desenvolver autonomia e confiança nas equipes.',
  'proposal':'Uma pausa para rever hábitos de gestão. Quem chegou à liderança por executar bem precisa aprender a desenvolver outras pessoas, delegar e deixar espaço para respostas que não sejam apenas as suas.',
  'discuss':'Quais hábitos de quem executa bem atrapalham quem precisa formar equipe e sucessores.',
  'topics':['Das respostas prontas às perguntas certas','Feedback que desenvolve','Delegar sem abandonar','Vulnerabilidade e autoridade','Formação de sucessores'],
  'learning':['Identificar hábitos de controle que limitam a autonomia','Preparar perguntas e feedbacks com foco no desenvolvimento','Relacionar delegação, confiança e formação de sucessores'],
  'duration':'60 a 90 minutos, ajustável à programação do evento.',
  'formats':'Palestra para encontros de gestores, convenções e programas de desenvolvimento de lideranças.',
  'img':'ilus/desaprenda.svg','alt':'Ilustração da palestra Desaprenda a Liderar'},

]
REQUISITOS = 'Projetor ou tela com entrada HDMI e microfone sem fio. Som, palco e transmissão são combinados com a organização.'
COMBINADO = ['Data, horário e duração final dentro da programação','Cidade e local, ou modalidade online','Perfil e número estimado de participantes','Exemplos e situações do setor que devem entrar na conversa','Condições comerciais e logística de deslocamento']

def talkcards(compact=False):
    out = '<div class="grid three">'
    for t in talks:
        out += ('<article class="card talk-card">'+image(t['img'], t.get('alt',''), 'card-image')+'<p class="eyebrow">'+E(t['tag'])+'</p><h3>'+E(t['title'])+'</h3><p>'+E(t['intro'])+'</p>'
                +'<dl class="mini"><dt>Para quem</dt><dd>'+E(t['short'])+'</dd><dt>A plateia vai discutir</dt><dd>'+E(t['discuss'])+'</dd></dl>'
                +link('/palestras/'+t['slug']+'/', 'Abrir a ficha da palestra →')+'</article>')
    return out+'</div>'

def ficha(t):
    rows = [('Tema',t['intro']),('Para quem',t['public']),('Quando faz sentido',t['when']),('Duração',t['duration']),('Formatos',t['formats']),('Requisitos técnicos',REQUISITOS),('Contato','WhatsApp +55 11 91088-0128 · contato@sergiomissao.com.br')]
    return ('<div class="ficha" id="ficha"><p class="eyebrow">Ficha da palestra</p><h2>'+E(t['title'])+' — resumo para encaminhar</h2><dl>'
            + ''.join('<dt>'+E(a)+'</dt><dd>'+E(b)+'</dd>' for a,b in rows)
            + '</dl><div class="actions no-print"><button class="button secondary js-print" type="button" hidden>Imprimir ou salvar em PDF</button>'+link('/organizadores/','Biografia e fotos para divulgação →')+'</div></div>')

for t in talks:
    service = 'a palestra '+t['title']
    body = hero('Palestra', t['title'], t['intro'], talk_pair(service)+'<a class="button secondary" href="#ficha">Ver a ficha para encaminhar</a>', image(t['img'],t.get('alt',''),'hero-art',True), crumbs([('/palestras/','Palestras'),(None,t['title'])]))
    body += section('A proposta','<p class="reading">'+E(t['proposal'])+'</p><div class="grid two"><article><h3>Para quem</h3><p>'+E(t['public'])+'</p></article><article><h3>Quando faz sentido</h3><p>'+E(t['when'])+'</p></article></div>')
    body += section('O que a plateia vai discutir','<p class="reading">'+E(t['discuss'])+'</p><div class="grid two"><article class="card"><h3>Temas abordados</h3>'+ul(t['topics'])+'</article><article class="card"><h3>Aprendizagens esperadas</h3>'+ul(t['learning'])+'</article></div>')
    if t['slug']=='burnout-sem-lados':
        body += section('A conversa também está no livro','<div class="feature-grid"><div class="reading"><p>O livro '+livro_link()+' aborda o burnout na visão de um executivo que viveu os dois lados. O livro e a palestra compartilham essa perspectiva sobre trabalho, liderança e responsabilidade.</p><p>Lançamento, novidades e leituras sobre burnout estão no site do livro.</p><div class="actions">'+link(BURNEI,'Conhecer o livro em burnei.com.br','button secondary',True)+link(wa('informações sobre o livro '+LIVRO),'Perguntar sobre o livro pelo WhatsApp →')+'</div></div><a href="'+BURNEI+'" target="_blank" rel="noopener" aria-label="Site do livro '+E(LIVRO)+'">'+image('ilus/burnei-capa.jpg','Capa do livro BURNEI! E agora? O burnout na visão de um executivo que viveu os dois lados','book')+'</a></div>')
    body += section('Ficha para o comitê', ficha(t), cls='section-ficha')
    body += section('O que será combinado','<p class="reading">Algumas informações dependem do evento. Elas são definidas na conversa inicial e registradas na proposta:</p>'+ul(COMBINADO))
    body += section('Leve esta conversa ao seu evento','<p class="reading">Conte o objetivo do encontro, o perfil do público, a data prevista e a cidade ou modalidade.</p><div class="actions">'+talk_pair(service)+link('/organizadores/','Materiais para organizadores')+'</div>')
    page('palestras/'+t['slug'],t['title'],t['intro']+' Palestra de Sérgio Missão: público, duração, formatos e contato.',body,og=t['img'] if t['img'].endswith('.jpg') else 'foto-palco.jpg')

cmp_rows = ''.join('<tr><th scope="row">'+link('/palestras/'+t['slug']+'/',t['title'])+'</th><td>'+E(t['intro'])+'</td><td>'+E(t['short'])+'</td><td>'+E(t['discuss'])+'</td><td>'+E(t['duration'])+'</td></tr>' for t in talks)
body = hero('Palestras','Conversas que continuam depois do evento.','Liderança e relações de trabalho, conectadas às situações que o seu público vive. Compare os temas e abra a ficha para encaminhar ao comitê.',talk_pair('palestras para nosso evento'),image('foto-palco.jpg','Sérgio Missão falando ao microfone para uma plateia','hero-art photo face',True))
body += section('Escolha a conversa para o seu público',talkcards(),'escolher')
body += section('Compare lado a lado','<div class="table-wrap"><table class="compare"><caption class="sr-only">Comparação entre as palestras</caption><thead><tr><th scope="col">Palestra</th><th scope="col">Tema</th><th scope="col">Para quem</th><th scope="col">O que a plateia vai discutir</th><th scope="col">Duração</th></tr></thead><tbody>'+cmp_rows+'</tbody></table></div>')
body += section('Fichas para encaminhar','<p class="reading">Cada palestra tem uma ficha com tema, público, duração, formatos, requisitos técnicos e contato, pronta para imprimir ou salvar em PDF.</p><div class="actions">'+''.join(link('/palestras/'+t['slug']+'/#ficha','Ficha: '+t['title'],'button secondary') for t in talks)+'</div><p>Biografia e fotos para divulgação estão na '+link('/organizadores/','página para organizadores')+'.</p>','fichas')
body += section('Do contexto à proposta','<div class="grid three"><article><span class="number">01</span><h3>Seu evento</h3><p>Objetivo, público, data e local ajudam a definir o foco.</p></article><article><span class="number">02</span><h3>O conteúdo</h3><p>A palestra é alinhada ao momento da organização e às perguntas do público.</p></article><article><span class="number">03</span><h3>A contratação</h3><p>Escopo, formato, duração e condições são definidos na proposta.</p></article></div>')
body += section('Leve uma palestra ao seu evento','<p class="reading">Conte o objetivo, o público, a data e a cidade ou modalidade.</p><div class="actions">'+talk_pair('palestras para nosso evento')+'</div>')
page('palestras','Palestras para empresas','Compare Burnout Sem Lados e Desaprenda a Liderar: tema, público, duração e ficha para encaminhar.',body)


def serie_quem():
    return ('<div class="feature-grid serie"><div><p class="eyebrow">Série no LinkedIn</p><h2>Quem você contrataria?</h2>'
            '<p class="lead">Personagens famosos disputando uma vaga. Todos têm talento, todos têm riscos. Qual você escolheria?</p>'
            '<p>Do outro lado da mesa, alguém também vai pesar os seus talentos e os seus riscos.</p><div class="actions">'
            + link('/quem-voce-contrataria/','Ver os candidatos','button') + link('/mentoria/#entrevistas','Preparar minha entrevista','button secondary')
            + '</div></div>' + image('img/series/quem-voce-contrataria-mesa.jpg','Mesa de reunião vazia com o título Quem você contrataria?','serie-art') + '</div>')


# ---- treinamentos (texto preservado)
programs = [
 ('lideranca','Liderança e gestão de pessoas','Gestores, líderes recém-promovidos e profissionais que se preparam para assumir equipes.','Desenvolver uma atuação mais clara na orientação, delegação e acompanhamento de pessoas.',['Papel do líder e prioridades','Delegação e acompanhamento','Conversas de desenvolvimento','Autonomia, confiança e sucessão'],'Discussão de situações de gestão trazidas pela organização e preparação de ações para a rotina da equipe.'),
 ('comunicacao','Comunicação e feedback','Líderes e equipes que precisam alinhar expectativas ou conduzir conversas difíceis.','Organizar a mensagem, ouvir com atenção e tornar os acordos mais claros.',['Clareza e escuta','Expectativas entre áreas','Preparação de feedbacks','Conversas difíceis e acordos'],'O trabalho parte de conversas reais do contexto profissional, com organização da mensagem e discussão de formas de abordagem.'),
 ('negociacao','Negociação','Profissionais e gestores que negociam prioridades, recursos e acordos no trabalho.','Preparar conversas de negociação com objetivos, argumentos e limites claros.',['Compreensão do contexto','Interesses e prioridades','Argumentos e escuta','Construção de acordos'],'Análise de situações de negociação do dia a dia e preparação da abordagem para cada interlocutor.'),
 ('cultura','Cultura e engajamento','Lideranças e equipes que precisam fortalecer a responsabilidade pelo trabalho em conjunto.','Relacionar o discurso da organização às atitudes, decisões e relações cotidianas.',['Comportamentos e cultura','Responsabilidade individual e coletiva','Confiança e cooperação','Alinhamento de expectativas'],'Discussão de situações da organização, identificando comportamentos a manter e pontos que precisam de novos acordos.'),
]
body=hero('Treinamentos corporativos','Desenvolvimento com espaço para aplicar.','Programas para trabalhar liderança, comunicação, negociação e cooperação a partir da realidade da sua organização.',cta('treinamentos para nossa equipe'))
for slug,title,public,goal,topics,method in programs:
    body+=section(title,'<div class="grid two"><div><p class="eyebrow">Público</p><p>'+E(public)+'</p><h3>Objetivo</h3><p>'+E(goal)+'</p></div><div><h3>Conteúdo do programa</h3>'+ul(topics)+'</div></div><div class="method"><h3>Forma de aplicação</h3><p>'+E(method)+'</p>'+cta('o treinamento '+title)+'</div>',slug)
body+=section('Formato alinhado à necessidade','<div class="grid three"><article class="card"><h3>Intensivo</h3><p>1 a 2 dias para aprofundar um tema.</p></article><article class="card"><h3>Imersão</h3><p>5 dias dedicados ao desenvolvimento da equipe.</p></article><article class="card"><h3>Programa sob medida</h3><p>Encontros ao longo de semanas ou meses, conforme o escopo combinado.</p></article></div><p>Turmas fechadas para organizações. A composição do programa e as condições de realização são alinhadas antes da contratação.</p>')
page('treinamentos','Treinamentos corporativos', 'Programas de liderança, comunicação e feedback, negociação e cultura para desenvolver equipes.',body)

# Como funciona a simulação de entrevista (destino do botão AGENDAR ENTREVISTA da série)
def step(n, t, d):
    return '<article class="card"><p class="eyebrow">Passo '+n+'</p><h3>'+E(t)+'</h3><p>'+E(d)+'</p></article>'
body=hero('Simulação de entrevista','Como funciona a simulação de entrevista.','Você conta sua trajetória, responde em voz alta a quem está no papel de entrevistador e sai com feedback para chegar seguro à conversa de verdade.',pair('a simulação de entrevista','Dúvidas','Agendar'))
body+=section('Passo a passo','<div class="grid two">'+step('1','Agendamento','Você escolhe um horário disponível na agenda. As datas e horários oferecidos seguem as regras definidas previamente.')+step('2','Contexto','Você informa a vaga, a empresa e o momento da carreira para a simulação partir de uma situação real.')+step('3','Simulação','O mentor assume o papel de entrevistador e conduz a conversa com perguntas da vaga, inclusive as incômodas.')+step('4','Feedback e nova rodada','Você recebe retorno sobre clareza, exemplos e postura, e pratica de novo os pontos que pedem ajuste.')+'</div>','passos')
body+=section('Antes de agendar','<ul><li>Separe a descrição da vaga e o seu currículo.</li><li>Pense em duas ou três experiências que você quer destacar.</li><li>Anote as perguntas que mais o preocupam.</li></ul><p class="reading">A sessão tem 50 minutos, e o valor aparece na hora da reserva. Ficou com alguma dúvida? Envie uma mensagem.</p>')
body+=closing('Pronto para treinar?','Tire dúvidas por mensagem ou agende a sua simulação.','a simulação de entrevista')
body+=section('Conheça também','<div class="actions">'+link('/quem-voce-contrataria/','Série Quem você contrataria?','button secondary')+link('/decisor-por-um-dia/#entrevistas','O método Decisor por um Dia','button secondary')+link('/mentoria/#entrevistas','Preparação para entrevistas','button secondary')+'</div>')
page('como-funciona-simulacao-entrevista','Como funciona a simulação de entrevista','Veja como funciona a simulação de entrevista com o mentor no papel de entrevistador, tire dúvidas por WhatsApp e agende seu horário.',body)

def door(id_, title, who, criteria, questions, extra=''):
    return section(title,'<div class="grid two"><div><p class="eyebrow">Quem decide</p><p>'+E(who)+'</p><h3>Critérios que costumam pesar</h3>'+ul(criteria)+'</div><div><h3>Perguntas para praticar</h3>'+ul(questions)+'</div></div>'+extra,id_)

serie_door = ('<a class="card serie-card" href="/quem-voce-contrataria/">'+image('img/series/quem-voce-contrataria-mesa.jpg','Mesa de reunião vazia com o título Quem você contrataria?','serie-thumb')
              +'<div><p class="eyebrow">Para treinar o olhar</p><h3>Quem você contrataria?</h3><p>Na série, candidatos famosos disputam uma vaga. Escolha quem você contrataria e compare seus critérios com os de outras pessoas →</p></div></a>')

body=hero('Método · Entrevistas, avaliação de desempenho e negociação','Prepare-se pensando como quem decide.','O Decisor por um Dia coloca você na cadeira de quem avalia. Critérios, perguntas e respostas definidos antes da conversa que importa.',pair('o método Decisor por um Dia')+link('#metodo','Ver o método em 4 etapas','button secondary'))
body+=section('Por que inverter a cadeira','<p class="reading">Muita gente se prepara ensaiando respostas. Quem decide, do outro lado, compara evidências com critérios. Quando você sabe o que essa pessoa precisa ver para dizer sim, a preparação deixa de ser decorar frases e passa a ser escolher boas provas.</p><p class="reading">É o mesmo raciocínio em uma entrevista, em uma avaliação de desempenho ou em uma negociação: alguém vai pesar o que você entrega, o que você pede e o risco de dizer sim.</p>')
body+=section('O método em 4 etapas','<div class="grid two"><article class="card"><p class="eyebrow">Etapa 1</p><h3>Critérios</h3><p>Se você fosse decidir, o que precisaria ver para dizer sim? Liste de 3 a 5 critérios para aquela conversa.</p></article><article class="card"><p class="eyebrow">Etapa 2</p><h3>Perguntas</h3><p>Que perguntas você faria para checar cada critério? Inclua a mais incômoda, aquela que você preferiria não ouvir.</p></article><article class="card"><p class="eyebrow">Etapa 3</p><h3>Respostas</h3><p>Para cada pergunta, escolha uma evidência real sua. Separe a resposta que convence da que apenas soa bem.</p></article><article class="card"><p class="eyebrow">Etapa 4</p><h3>Veredito</h3><p>Avalie suas respostas como decisor: sim, sim com ressalvas ou não. Onde ficou ressalva, volte à etapa 3.</p></article></div>','metodo')
body+=section('Três conversas, um mesmo raciocínio','<p class="reading">As etapas são as mesmas. Mudam quem decide e os critérios que pesam.</p><div class="actions">'+link('#entrevistas','Entrevistas','button secondary')+link('#avaliacao','Avaliação de desempenho','button secondary')+link('#negociacao','Negociação','button secondary')+'</div>')
body+=door('entrevistas','Entrevistas','Recrutador, gestor da vaga ou comitê de seleção.',['Entregas comparáveis ao que a vaga exige','Exemplos concretos, e não apenas intenção','Como você lida com erro, pressão e conflito','Encaixe com a equipe e com o momento da empresa'],['Qual resultado pode ser confirmado por uma referência?','O que mudou na equipe depois que você passou por ela?','Conte uma decisão que você tomaria diferente hoje.'],serie_door+link('/mentoria/#entrevistas','Conhecer a preparação para entrevistas →'))
body+=door('avaliacao','Avaliação de desempenho','Seu gestor e, em muitas empresas, um comitê de calibração.',['Resultados do período, com números ou fatos','Evidências de como o resultado foi alcançado','Impacto além da própria tarefa','Plano de desenvolvimento e próximos passos'],['O que você entregou que ninguém precisou cobrar?','Qual feedback você recebeu e o que fez com ele?','Que responsabilidade você está pronto para assumir?'],link('/mentoria/#avaliacao','Conhecer a preparação para avaliação de desempenho →'))
body+=door('negociacao','Negociação','A outra parte: gestor, cliente, fornecedor ou área parceira.',['Interesse real por trás do pedido','Valor que a proposta gera para quem decide','Risco percebido de aceitar','Alternativas de cada lado'],['O que a outra parte ganha se disser sim?','Qual objeção virá primeiro e qual é a resposta preparada?','Até onde é possível ir e o que pode ser oferecido em troca?'],link('/mentoria/#negociacao','Conhecer a preparação para negociação →'))
body+=section('Exercício para começar hoje','<p class="reading">Escolha uma conversa que você terá nos próximos dias e responda por escrito:</p>'+ul(['Quem vai decidir e o que essa pessoa teme errar?','Quais seriam os 3 critérios no lugar dessa pessoa?','Que pergunta testaria cada critério?','Que evidência responde a cada pergunta?','Com base no que foi escrito, a decisão seria sim, sim com ressalvas ou não?']))
body+=section('Treinar com acompanhamento','<p class="reading">Na mentoria, o método é aplicado à situação real de cada profissional. A simulação coloca o mentor no papel de quem decide, com feedback e nova rodada de prática. A decisão final continua sendo de quem avalia; o objetivo é chegar à conversa com mais clareza e evidências.</p><p>Cada sessão tem 50 minutos, e o valor aparece na hora da reserva. A frequência é combinada na primeira sessão. Se depois da primeira sessão você decidir seguir com o acompanhamento, o valor dessa primeira sessão é abatido nas sessões seguintes.</p>'+cta('o método Decisor por um Dia na mentoria','Consultar disponibilidade e valores')+link('/mentoria/','Conhecer a mentoria →'))
body+=closing('Quer treinar com acompanhamento?','Tire dúvidas por mensagem ou agende uma simulação em um horário disponível.','o método Decisor por um Dia')
page('decisor-por-um-dia','Decisor por um Dia: prepare entrevistas, avaliações e negociações','Método para se preparar para entrevistas, avaliação de desempenho e negociação pensando como quem decide: critérios, perguntas, respostas e veredito.',body)

def rich(text):
    out=[]
    for paragraph in re.split(r'\n\s*\n',text.strip()):
        if paragraph.startswith('## '): out.append('<h2>'+E(paragraph[3:])+'</h2>')
        elif paragraph.startswith('> '): out.append('<blockquote>'+E(paragraph[2:])+'</blockquote>')
        elif paragraph.startswith('- '): out.append(ul([x[2:] for x in paragraph.splitlines() if x.startswith('- ')]))
        else: out.append('<p>'+E(paragraph).replace('\n','<br>')+'</p>')
    # **texto** vira negrito (marcação herdada do LinkedIn; as palavras não mudam)
    return re.sub(r'\*\*(\S(?:.*?\S)?)\*\*', r'<strong>\1</strong>', ''.join(out))

# ---------------------------------------------------------------- mentoria

body = hero('Mentoria','Clareza para as decisões e conversas da sua carreira.','Mentoria executiva e preparação para entrevistas, avaliação de desempenho e negociação, a partir da situação real de cada pessoa.',pair('disponibilidade e valores da mentoria executiva'),'<img class="portrait" style="aspect-ratio:2/1;max-height:none;object-position:center" src="/img/destaques/mentoria-conversa.jpg" alt="Duas pessoas conversam à mesa de um café" width="1671" height="790" loading="eager" decoding="async" fetchpriority="high">')
body += section('Escolha pelo objetivo','<div class="grid three goal-grid">'+''.join('<a class="card goal" href="#'+i+'"><h3>'+E(t)+'</h3><p>'+E(d)+'</p><span class="text-link">Ver detalhes →</span></a>' for i,t,d in [
    ('mentoria','Mentoria executiva','Para quem assumiu mais responsabilidade ou precisa decidir os próximos passos.'),
    ('entrevistas','Preparação para entrevistas','Para chegar à entrevista com trajetória clara e prática com simulação.'),
    ('avaliacao','Avaliação de desempenho','Para apresentar entregas e discutir desenvolvimento com o gestor.'),
    ('negociacao','Negociação','Para preparar salário, promoção, escopo ou acordos com clientes e áreas.')])+'</div>','objetivos')
body += section('Quem costuma procurar','<div class="grid two"><div><p class="reading">Profissionais que assumiram uma equipe, foram promovidos, mudaram de empresa, estão diante de uma decisão de carreira ou têm uma conversa importante marcada.</p></div><div><p class="reading">As sessões são on-line, com 50 minutos, e partem da situação real de cada pessoa. A experiência do mentor entra como referência para as perguntas, não como receita pronta.</p></div></div>')
body+=section('Mentoria executiva','<div class="grid two"><div><h3>Para quem faz sentido</h3><p>Profissionais que assumiram uma equipe, ganharam novas responsabilidades, estão diante de uma decisão de carreira ou precisam organizar os próximos passos.</p><p>O acompanhamento trabalha desafios ao longo do tempo. Cada sessão tem 50 minutos, e o valor aparece na hora da reserva. A frequência é combinada na primeira sessão. Se depois da primeira sessão você decidir seguir com o acompanhamento, o valor dessa primeira sessão é abatido nas sessões seguintes.</p></div><div><h3>O que podemos trabalhar</h3>'+ul(['Liderança e gestão de pessoas','Comunicação e relacionamento profissional','Decisões e desafios da carreira','Preparação para novas responsabilidades','Prioridades e próximos passos'])+'</div></div><div class="actions">'+pair('disponibilidade e valores da mentoria executiva')+'</div>','mentoria')
body+=section('Preparação para entrevistas','<p class="reading">Organização da trajetória para entrevistas de emprego, processos internos e posições de liderança. Inclui simulação de entrevista, com o mentor no papel de entrevistador, feedback e nova rodada de prática.</p><div class="grid two"><div><h3>Antes da conversa</h3>'+ul(['Compreender a vaga e suas exigências','Escolher experiências relevantes','Estruturar respostas com exemplos reais'])+'</div><div><h3>Durante a preparação</h3>'+ul(['Responder em voz alta e receber feedback','Trabalhar clareza, objetividade e postura','Preparar perguntas para o entrevistador'])+'</div></div><div class="actions">'+cta('disponibilidade e valores da preparação para entrevistas','Consultar disponibilidade e valores')+link('/como-funciona-simulacao-entrevista/','Como funciona a simulação de entrevista →')+'</div><a class="card serie-card" href="/quem-voce-contrataria/">'+image('img/series/quem-voce-contrataria-mesa.jpg','Mesa de reunião vazia com o título Quem você contrataria?','serie-thumb')+'<div><p class="eyebrow">Do outro lado da mesa</p><h3>Quem você contrataria?</h3><p>Candidatos famosos, uma vaga só. Teste seu olhar de recrutador →</p></div></a>','entrevistas')
body+=section('Vá preparado para a sua avaliação de desempenho','<div class="grid two"><div><p class="reading">A avaliação de desempenho é o momento de mostrar o que você entregou e de combinar os próximos passos. Quem chega com as ideias organizadas apresenta resultados com segurança, recebe feedback sem se defender e sai com expectativas claras. A avaliação continua sendo conduzida pela empresa e pelo gestor.</p></div><div><h3>Como funciona</h3>'+ol([('Pontos importantes','Identificar o que a empresa e o gestor vão observar e o que mais pesa no seu caso.'),('Entregas e evidências','Organizar resultados, projetos e exemplos concretos do período.'),('Autoavaliação','Preparar o que dizer sobre pontos fortes e pontos de desenvolvimento.'),('Simulação','Ensaiar a conversa, incluindo como receber feedback e fazer perguntas sobre os próximos passos.')])+'</div></div><div class="actions"><a class="button" href="'+AGENDA+'">Agende um horário</a>'+msg_choice('disponibilidade e valores da preparação para avaliação de desempenho', cls='button secondary', opt_cls=('button','button secondary'))+link('/decisor-por-um-dia/#avaliacao','Ver o método aplicado à avaliação →')+'</div>','avaliacao')
body+=section('Preparação para negociação','<p class="reading">Sessões para preparar negociações de salário, promoção, escopo e condições de trabalho, além de acordos com clientes e áreas parceiras. O trabalho organiza objetivos, argumentos, limites e alternativas, e inclui simulação da conversa com feedback.</p>'+ul(['Objetivos, limites e alternativas de cada lado','Interesses da outra parte e valor da proposta','Argumentos apoiados em evidências','Respostas às objeções mais prováveis','Próximos passos após a conversa'])+'<div class="actions">'+cta('disponibilidade e valores da preparação para negociação','Consultar disponibilidade e valores')+link('/decisor-por-um-dia/#negociacao','Ver o método aplicado à negociação →')+'</div>','negociacao')
body+=section('Como começa e como se define o trabalho',ol([('Primeiro contato','Mensagem pelo WhatsApp ou horário na agenda. Basta contar o objetivo em poucas linhas.'),('Primeira sessão','50 minutos para entender a situação, o prazo e o que precisa estar diferente ao final.'),('Definição','Formato, número de sessões e frequência são combinados na primeira sessão. Se depois da primeira sessão você decidir seguir com o acompanhamento, o valor dessa primeira sessão é abatido nas sessões seguintes.'),('Sessões','Encontros com preparação, prática e feedback. Na preparação pontual, o trabalho termina com a conversa real.')]))
body+=section('Mentoria ou consultoria?','<div class="grid two"><div class="card"><h3>Mentoria</h3><p>O foco é uma pessoa: suas decisões, conversas e próximos passos.</p></div><div class="card"><h3>Consultoria</h3><p>O foco é a organização ou a equipe: um problema que se repete entre pessoas e áreas.</p>'+link('/consultoria/','Conhecer a consultoria →')+'</div></div>')
body+=section('Perguntas frequentes',faq([('Mentoria, coaching ou terapia: qual é a diferença?', 'A mentoria trabalha decisões e conversas do trabalho, com uma experiência de mercado servindo de referência para as perguntas. Não substitui acompanhamento de saúde: se surgir algo nesse campo, a orientação é procurar um profissional da área.'), ('O que vale levar para a primeira sessão?', 'A situação que motivou a procura, o prazo, se houver, e o que já estiver à mão: a descrição da vaga, o currículo, a última avaliação ou os números da negociação.'), ('E entre uma sessão e outra?', 'Cada encontro termina com um próximo passo combinado: uma conversa para testar, uma evidência para reunir ou uma resposta para ensaiar. A sessão seguinte começa pelo que aconteceu.'), ('Como saber se está funcionando?', 'O objetivo definido na primeira sessão é o ponto de comparação. De tempos em tempos, vocês revisam juntos o que mudou e decidem se continuam, ajustam ou encerram.'), ('O que é conversado fica entre nós?', 'Sim. O que você compartilha nas sessões fica entre você e o seu mentor. Nomes, empresas, números e situações não são repassados a ninguém, nem à empresa onde você trabalha.'), ('Como funciona o desconto da primeira sessão?', 'Se depois da primeira sessão você decidir seguir com o acompanhamento, o valor dessa primeira sessão é abatido nas sessões seguintes.'), ('Posso remarcar um horário?', 'É permitida uma remarcação, com pelo menos 2 horas de antecedência do horário agendado.'), ('Como agendo e pago? As sessões são on-line?', 'Você escolhe o horário na agenda e paga com Pix ou cartão; o horário é confirmado quando o pagamento entra. As sessões são on-line. Para atendimento presencial, consulte as condições pelo contato.')]),'duvidas')
body+=closing('Vamos conversar?','Tire dúvidas por mensagem ou agende direto um horário disponível na agenda.','mentoria executiva e preparação individual')
page('mentoria','Mentoria executiva e preparação individual','Mentoria executiva, preparação para entrevistas, avaliação de desempenho e negociação.',body)

# ---------------------------------------------------------------- consultoria
body = hero('Consultoria','Entender o contexto. Definir o foco. Agir.','Apoio a diretorias, RH, conselhos e gestores quando um problema de liderança, comunicação ou cultura se repete na equipe ou entre áreas.',cta('consultoria para nossa organização','Conversar sobre o desafio'))
body += section('Quem costuma procurar','<p class="reading">Diretorias, áreas de RH e conselhos de empresas que já tentaram resolver uma situação com conversas isoladas e perceberam que ela volta. A consultoria parte da experiência de gestão em multinacional e de governança.</p>')
body += section('Situações em que a consultoria apoia','<div class="grid three"><article class="card"><h3>Relações entre áreas</h3><p>Expectativas pouco claras, conversas que não avançam e dificuldades de cooperação.</p></article><article class="card"><h3>Desafios da liderança</h3><p>Necessidade de rever práticas de gestão e desenvolver quem assume mais responsabilidade.</p></article><article class="card"><h3>Cultura no cotidiano</h3><p>Distância entre o que a organização diz e o que as pessoas vivem no trabalho.</p></article></div>')
body += section('Três formatos de trabalho','<div class="grid three">'
    '<article class="card" id="diagnostico"><p class="eyebrow">Formato 1</p><h3>Diagnóstico</h3><p>Escuta das pessoas envolvidas e leitura do contexto para separar o problema dos sintomas.</p><p><strong>A organização recebe:</strong> uma devolutiva com a leitura da situação e as prioridades sugeridas.</p></article>'
    '<article class="card" id="acompanhamento"><p class="eyebrow">Formato 2</p><h3>Acompanhamento</h3><p>Encontros periódicos com a liderança para apoiar a aplicação das prioridades combinadas e ajustar o rumo.</p><p><strong>A organização recebe:</strong> apoio na condução das mudanças ao longo do período definido.</p></article>'
    '<article class="card" id="treinamento"><p class="eyebrow">Formato 3</p><h3>Treinamento</h3><p>Programas para grupos quando a necessidade é desenvolver uma habilidade em conjunto: liderança, comunicação, negociação, cultura ou cooperação.</p>'+link('/treinamentos/','Ver os programas de treinamento →')+'</article></div>'
    '<p class="reading">Os formatos podem ser contratados separados ou em sequência. O diagnóstico costuma indicar se o caminho é acompanhamento, treinamento ou os dois.</p>')
body += section('Como começa a conversa',ol([('Contato','Mensagem ou formulário com a situação em poucas linhas.'),('Conversa inicial','Entendimento do contexto, das áreas envolvidas e do que precisa mudar.'),('Proposta','Formato, participantes, entregas, prazos e condições definidos por escrito.'),('Execução','Trabalho conforme o formato escolhido, com pontos de revisão combinados.')]))
body += section('Mentoria ou consultoria?','<p class="reading">Se a questão é de uma pessoa, como uma decisão de carreira ou uma conversa difícil, a '+link('/mentoria/','mentoria')+' costuma ser o caminho. Se o problema se repete entre pessoas ou áreas, a consultoria é mais indicada. Na dúvida, a conversa inicial ajuda a definir.</p>')
body += section('Conte o desafio da sua organização','<p class="reading">Descreva a situação, as áreas envolvidas e o que precisa mudar. Essa conversa orienta o escopo.</p><div class="actions">'+cta('consultoria para nossa organização')+link('/contato/#formulario','Prefiro escrever pelo formulário →')+'</div>')
page('consultoria','Consultoria para empresas','Diagnóstico, acompanhamento e treinamento para desafios de liderança, comunicação e cultura em empresas.',body)

# ---------------------------------------------------------------- sobre
bio='Sérgio Missão é executivo, conselheiro, consultor e palestrante, com mais de duas décadas de atuação executiva. Tem trajetória em multinacionais e no cooperativismo de crédito, onde atuou, além de associado, como coordenador de núcleo, conselheiro e presidente de cooperativa. Trabalha com liderança, comunicação, governança e cultura para profissionais, empresas.'
body = hero('Sobre','Experiência para conversar sobre o trabalho real.',bio,link('/contato/',CTA_LABEL,'button'),image('foto-retrato.jpg','Sérgio Missão, de blazer bege e camisa branca','portrait',True))
body += '<section class="section" id="marca"><div class="wrap"><h2>Por que Misson?</h2><div class="reading"><p><strong>Você sabe que algo precisa mudar, mas por onde começar?</strong></p><p>Às vezes, o que mais importa para você é justamente o que vive ficando para depois. Pense em quem quer estar mais presente em casa, mas termina quase todos os dias respondendo a mensagens de trabalho durante o jantar.</p><h3>Do propósito à missão</h3><p>O <strong>propósito</strong> é o motivo que dá sentido à mudança. A <strong>missão</strong> é o compromisso que você assume para tornar esse propósito parte da sua vida. Se o que importa é estar presente com a família, sua missão pode ser proteger o tempo que vocês têm juntos.</p><h3>O que significa On?</h3><p>Em inglês, <strong>on</strong> significa “ligado”, “em funcionamento”. É o momento em que o compromisso vira atitude. Hoje, na hora do jantar, o celular fica em outro cômodo.</p><h3>Miss + On = Misson</h3><p>De <em>missão</em>, tiramos as quatro primeiras letras. Com <em>On</em>, formamos <strong>Misson</strong>. É um jogo de palavras com <em>Missão On</em> e <em>Mission On</em>.</p><p><strong>Misson. Propósito em ação.</strong> É quando aquilo que importa para você ganha espaço na agenda, nas conversas e nas decisões de cada dia.</p><p>O que você vem deixando para depois? Conte um pouco do seu desafio. Vamos pensar juntos em um primeiro passo que caiba na sua realidade.</p><a class="button" href="/contato/">Quero conversar sobre meu desafio</a></div></div></section>'
body += section('Trajetória','<div class="grid two"><div><h3>Na gestão</h3><p>Carreira construída em multinacionais da indústria, como diretor e líder de equipes e projetos em logística, compras, suporte e serviços, programas, treinamento e relacionamento com clientes.</p></div><div><h3>No cooperativismo de crédito</h3><p>Percurso completo no cooperativismo de crédito: associado, coordenador e delegado de núcleo, presidente e conselheiro de cooperativa. Essa vivência conecta as perspectivas de quem é dono, de quem representa e de quem decide.</p>'+'</div></div>')
body += section('Onde essa experiência faz diferença','<div class="grid three"><article class="card"><h3>Em eventos</h3><p>Palestras construídas a partir de situações vividas na gestão.</p>'+link('/palestras/','Palestras →')+'</article><article class="card"><h3>Na carreira de quem lidera</h3><p>A experiência de direção ajuda a preparar decisões, entrevistas e negociações.</p>'+link('/mentoria/','Mentoria →')+'</article><article class="card"><h3>Nas organizações</h3><p>Gestão em multinacional e governança em cooperativa como referência para diagnóstico e acompanhamento.</p>'+link('/consultoria/','Consultoria →')+'</article></div>')
body += section('O Lado B da Liderança','<p class="reading">Na newsletter, Sérgio escreve sobre decisões, relações de trabalho e situações de liderança que nem sempre aparecem nas apresentações. Também é autor do livro '+livro_link()+'.</p>'+link('/artigos/','Ler artigos e edições da newsletter →'))
body += preview_only(section('Casos (modelo — só na prévia)','<aside class="todo"><strong>A preencher</strong><p>Cada caso precisa de autorização de uso, contexto, participação de Sérgio e resultado documentado. Modelo: <em>Organização (ou setor, se anônimo) · Situação · O que foi feito · O que mudou · Autorização em [data]</em>.</p></aside>','casos'))
body += preview_only(section('Na mídia (modelo — só na prévia)','<aside class="todo"><strong>A preencher</strong><p>Cada item precisa de veículo, título, data e link. Modelo: <em>Veículo · “Título” · dd/mm/aaaa · link</em>.</p></aside>','midia'))
page('sobre','Sobre','Trajetória de Sérgio Missão: diretor em multinacionais e, no cooperativismo de crédito, de associado a presidente de cooperativa.',body)

# ---------------------------------------------------------------- organizadores
body=hero('Para organizadores, empresas e agências','O necessário para avaliar a contratação.','Biografias, fotos, fichas das palestras e contato comercial reunidos para encaminhar ao comitê.',cta('uma proposta para nosso evento'))
body+=section('O que está disponível','<div class="table-wrap"><table class="compare status"><thead><tr><th scope="col">Material</th><th scope="col">Situação</th><th scope="col">Onde</th></tr></thead><tbody>'
    '<tr><td>Biografia curta e completa</td><td><span class="badge ok">Disponível</span></td><td>'+link('#biografia','Nesta página')+'</td></tr>'
    '<tr><td>Fotos para divulgação</td><td><span class="badge ok">Para baixar</span></td><td>'+link('#fotos','Nesta página')+'</td></tr>'
    '<tr><td>Fichas das palestras</td><td><span class="badge ok">Para imprimir ou salvar em PDF</span></td><td>'+link('#fichas','Nesta página')+'</td></tr>'
    '<tr><td>Apresentação comercial</td><td><span class="badge wait">Sob pedido</span></td><td>'+link(wa('a apresentação comercial das palestras'),'Pedir pelo WhatsApp')+'</td></tr>'
    '<tr><td>Valores e disponibilidade de agenda</td><td><span class="badge wait">Sob consulta</span></td><td>'+link('/contato/','Contato')+'</td></tr>'
    '</tbody></table></div>')
body+=section('Biografia curta','<div class="reading"><p>Sérgio Missão é executivo, consultor e palestrante, com trajetória em multinacionais da indústria e no cooperativismo de crédito. Atua com liderança, comunicação, governança e cultura para profissionais, empresas.</p></div>','biografia')
body+=section('Biografia completa','<div class="reading"><p>'+bio+'</p><p>Seu portfólio inclui as palestras Burnout Sem Lados, Desaprenda a Liderar, treinamentos corporativos, consultoria, mentoria executiva e preparação para entrevistas, avaliação de desempenho e negociação. É autor da newsletter O Lado B da Liderança e do livro '+livro_link()+'.</p></div>')
body+=section('Fichas das palestras','<div class="grid three">'+''.join('<article class="card"><h3>'+E(t['title'])+'</h3><p>'+E(t['duration'])+'</p>'+link('/palestras/'+t['slug']+'/#ficha','Abrir a ficha →')+'</article>' for t in talks)+'</div>','fichas')
body+=section('Fotos para divulgação','<p>Fotos já utilizadas neste site, disponíveis para materiais de divulgação da participação de Sérgio Missão.</p><div class="grid two photo-downloads"><figure>'+image('foto-retrato.jpg','Retrato de Sérgio Missão')+'<figcaption><a download href="/foto-retrato.jpg">Baixar retrato (JPG)</a></figcaption></figure><figure>'+image('foto-palco.jpg','Sérgio Missão falando ao microfone para uma plateia')+'<figcaption><a download href="/foto-palco.jpg">Baixar foto em evento (JPG)</a></figcaption></figure></div>','fotos')
body+=section('Informações para a proposta',ul(['Nome da organização e objetivo do evento','Palestra ou serviço de interesse','Perfil e estimativa de público','Data prevista e cidade ou modalidade','Contato da pessoa responsável'])+'<div class="actions">'+cta('uma proposta para nosso evento')+link('/contato/#formulario','Enviar pelo formulário →')+'</div>')
page('organizadores','Materiais para organizadores','Biografias, fotos, fichas das palestras e contato para contratação de Sérgio Missão.',body)

# ---------------------------------------------------------------- contato e confirmação
offers=[('Palestra Burnout Sem Lados','a palestra Burnout Sem Lados','Solicitar proposta'),('Palestra Desaprenda a Liderar','a palestra Desaprenda a Liderar','Solicitar proposta'),('Mentoria','disponibilidade e valores da mentoria','Consultar disponibilidade e valores'),('Consultoria','consultoria para nossa organização','Solicitar proposta'),('Treinamentos','treinamentos para nossa equipe','Solicitar proposta'),('Entrevistas, avaliação e negociação','a preparação para entrevistas, avaliação de desempenho ou negociação','Consultar disponibilidade e valores')]
body=hero('Contato comercial','Vamos conversar sobre o que você precisa.','Escolha o assunto para abrir o WhatsApp com a mensagem já identificada, ou escreva pelo formulário.')
body+=section('Escolha o assunto da conversa','<div class="grid three">'+''.join('<article class="card"><h3>'+E(t)+'</h3>'+cta(s,l)+'</article>' for t,s,l in offers)+'<article class="card"><h3>Livro '+E(LIVRO)+'</h3><p>Lançamento e novidades em '+livro_link('burnei.com.br')+'.</p>'+cta('o livro '+LIVRO,'Perguntar sobre o livro')+'</article></div>')
body+=section('Prefere escrever?','<div class="form-grid"><div><p class="reading">Se ainda não sabe qual serviço pedir, descreva a situação. A resposta indica o caminho e os próximos passos.</p></div>'+contato_form()+'</div>','formulario')
body+=section('Contato direto','<div class="grid two"><div><h3>WhatsApp e e-mail</h3><p>'+link(wa('uma necessidade profissional'),'+55 11 91088-0128')+'</p><p>'+link('mailto:contato@sergiomissao.com.br','contato@sergiomissao.com.br')+'</p></div><div><h3>Agendamento</h3><p>Use a agenda para consultar os horários oferecidos.</p>'+link(AGENDA,'Consultar agenda →')+'</div></div>')
body+=section('Dúvidas frequentes',faq([('Como são definidos os valores?','Serviços corporativos recebem proposta conforme objetivo, público e escopo. Mentoria e preparação individual: sessões de 50 minutos. O valor aparece na hora da reserva. Se depois da primeira sessão você decidir seguir com o acompanhamento, o valor dessa primeira sessão é abatido nas sessões seguintes.'),('Como escolher a palestra?','Conte o objetivo do evento e o perfil do público. A conversa inicial ajuda a relacionar a necessidade ao portfólio. As fichas das palestras trazem tema, público e duração.'),('Qual a diferença entre mentoria e consultoria?','A mentoria trabalha com uma pessoa e suas decisões. A consultoria trabalha com a organização quando um problema se repete entre pessoas ou áreas.'),('Qual a diferença entre mentoria e preparação individual?','A mentoria acompanha desafios ao longo do tempo. A preparação se concentra em uma situação específica, como entrevista ou avaliação de desempenho.')]),'duvidas')
page('contato','Contato e propostas','Solicite uma proposta de palestra, mentoria, consultoria, ou treinamento.',body)
def pagamento_50():
    return ('<a class="button" href="/reservar/?origem=sm">Escolher horário</a>'
            '<p class="pag-nota">Você escolhe o horário e paga com Pix ou cartão. O horário é confirmado assim que o pagamento entra.</p>')

def bloco_espera():
    f = form('lista-de-espera', [
        field('nome','Nome',True),
        field('retorno','E-mail ou WhatsApp',True,hint='Usado só para avisar quando abrir um horário.'),
        field('interesse','Você procura',kind='select',options=['Primeira sessão (50 minutos)','Continuidade do acompanhamento']),
        field('preferencia','Dias e horários que funcionam para você',hint='Ex.: terças e quintas depois das 18h.'),
    ], 'Quero ser avisado', 'Seus dados servem só para este aviso.')
    return ('<section class="section" id="lista-de-espera"><div class="wrap"><div class="form-grid"><div>'
            '<h2>Não encontrou um horário?</h2>'
            '<p class="reading">Se o dia que você queria está sem vaga, ou se a agenda estiver toda reservada, deixe seu contato. '
            'Você recebe um aviso assim que surgir uma desistência ou abrir um novo horário.</p></div>'+f+'</div></div></section>')

def bloco_pix():
    return ''  # o Pix agora é feito em /reservar/

# Agendamento: página de escolha; o horário é marcado na página do Google, em nova aba (dez/2026)
def sessao_card(eyebrow, nome, preco, txt, acao, destaque=False, pix=False):
    pix_html = ('<p class="pix">Pagamento por Pix antes da sessão. Chave aleatória: <code>'+E(PIX)+'</code></p>') if pix else ''
    return ('<article class="card'+(' card-destaque' if destaque else '')+'"><p class="eyebrow">'+E(eyebrow)+'</p><h2 class="h3">'+E(nome)+'</h2>'+
            (('<p class="preco"><strong>'+E(preco)+'</strong></p>') if preco else '')+'<p>'+E(txt)+'</p>'+pix_html+'<div class="actions">'+acao+'</div></article>')
acao15 = (link(AGENDA_15,'Ver horários','button',ext=True) if AGENDA_15 else msg_choice('uma conversa inicial de 15 minutos','Combinar a conversa'))
body=hero('Agendamento','Agende a sua sessão.','Sessões on-line de 50 minutos, a partir da sua situação real.',crumb=crumbs([('/','Início'),(None,'Agendar')]))
body+=('<section class="section"><div class="wrap"><div class="grid two">'
       + sessao_card('50 minutos','Sessão de mentoria ou preparação','','Mentoria executiva, preparação para entrevista, avaliação de desempenho ou negociação, a partir da sua situação real. ',pagamento_50())
       + sessao_card('Continuidade','A primeira sessão vira desconto','','Se depois da primeira sessão você decidir seguir com o acompanhamento, o valor dessa primeira sessão é abatido nas sessões seguintes. É permitida uma remarcação, com pelo menos 2 horas de antecedência do horário agendado.',link('/mentoria/','Conhecer a mentoria →'))
       + '</div><p class="reading espera-link">Sem horário no dia que você queria? '+link('#lista-de-espera','Entre na lista de espera e seja avisado quando abrir vaga →')+'</p><p class="reading">Ficou com alguma dúvida antes de agendar?</p><div class="actions">'+msg_choice('um agendamento')+'</div></div></section>' + bloco_espera() + bloco_pix())
page('agendar','Agendar um horário','Agende uma sessão de 50 minutos de mentoria executiva ou de preparação para entrevista, avaliação de desempenho ou negociação.',body)

page('obrigado','Mensagem enviada','Confirmação de envio de mensagem pelo site.',hero('Mensagem enviada','Obrigado. Sua mensagem chegou.','A resposta vai para o e-mail ou telefone informado. Se for urgente, use o WhatsApp.',cta('a mensagem que acabei de enviar pelo site','Falar pelo WhatsApp')+link('/','Voltar ao início','button secondary')),noindex=True)


# ---------------------------------------------------------------- artigos, posts e conteúdos
editorial = json.loads((OUT / 'data/editorial.json').read_text())
articles = editorial['artigos']
posts = editorial['posts']
assert articles and posts, 'Conteúdo editorial ausente'
TEMAS = ['Liderança e gestão','Pessoas e trabalho','Cultura e relacionamento','Cooperativismo e governança','Carreira e decisões']
TEMA_PADRAO = 'Liderança e gestão'
SERVICO_TEMA = {
 'Liderança e gestão':('/palestras/desaprenda-a-liderar/','Palestra Desaprenda a Liderar','/mentoria/#mentoria','Mentoria executiva'),
 'Pessoas e trabalho':('/palestras/burnout-sem-lados/','Palestra Burnout Sem Lados','/consultoria/','Consultoria'),
 'Cultura e relacionamento':('/consultoria/','Consultoria','/palestras/desaprenda-a-liderar/','Palestra Desaprenda a Liderar'),
 'Cooperativismo e governança':('/consultoria/','Consultoria','/mentoria/','Mentoria'),
 'Carreira e decisões':('/mentoria/','Mentoria','/decisor-por-um-dia/','Decisor por um Dia'),
}
def tema(x): return x.get('tema') if x.get('tema') in TEMAS else TEMA_PADRAO
def slugify(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def datebr(d):
    y,m,dd = d.split('-'); return f'{dd}/{m}/{y}'
for p in posts: p['_id'] = 'post-'+slugify(p['titulo'])

def related(a):
    same = [x for x in articles if x is not a and tema(x)==tema(a)]
    other = [x for x in articles if x is not a and x not in same]
    return (same+other)[:2]

for a in articles:
    s1u,s1n,s2u,s2n = SERVICO_TEMA[tema(a)]
    rel = ''.join('<li>'+link('/artigos/'+r['slug']+'/',r['titulo'])+'</li>' for r in related(a))
    nxt = ('<div class="grid two next"><div><h3>Leia também</h3><ul>'+rel+'</ul>'+link('/conteudos/','Todos os conteúdos →')+'</div>'
           '<div><h3>Quando o tema é com a sua equipe</h3><p>Este texto fala de '+E(tema(a).lower())+'. Conheça o trabalho relacionado:</p><ul><li>'+link(s1u,s1n)+'</li><li>'+link(s2u,s2n)+'</li></ul></div></div>')
    page('artigos/'+a['slug'],a['titulo'],a['resumo'],hero(a['tipo'],a['titulo'],a['resumo'],'',image(a['imagem'],a.get('imagemAlt',''),'hero-art',True) if a.get('imagem') else '',crumbs([('/conteudos/','Conteúdos'),('/artigos/','Artigos'),(None,a['titulo'])]))
         +'<article class="wrap reading prose"><p class="meta">Sérgio Missão · <time datetime="'+a['data']+'">'+datebr(a['data'])+'</time> · '+E(tema(a))+'</p>'+rich(a['texto'])+'<p>'+link(a['original'],'Ver publicação original no LinkedIn →',ext=True)+'</p></article>'
         +section('Continue a leitura',nxt), og=a['imagem'] if a.get('imagem','').endswith('.jpg') else 'foto-palco.jpg')

def articlecards(items):
    return '<div class="grid three">'+''.join('<article class="card card-light">'+(image(a['imagem'],a.get('imagemAlt',''),'cover-image') if a.get('imagem') else '')+'<p class="eyebrow">'+E(a['tipo'])+'</p><h3>'+link('/artigos/'+a['slug']+'/',a['titulo'])+'</h3><p>'+E(a['resumo'])+'</p><time datetime="'+a['data']+'">'+datebr(a['data'])+'</time></article>' for a in items)+'</div>'
page('artigos','Artigos e O Lado B da Liderança','Artigos e edições da newsletter de Sérgio Missão, preservados na íntegra.',hero('Artigos e newsletter','O Lado B da Liderança','Decisões, relações e aprendizados sobre o trabalho e a liderança.',link('https://www.linkedin.com/newsletters/o-lado-b-da-lideran%C3%A7a-7498454209936203776/','Assinar no LinkedIn','button',True),image('img/series/o-lado-b-da-lideranca.jpg','O Lado B da Liderança: autoridade se recebe no primeiro dia, legitimidade se renova todo dia','hero-art',True),crumbs([('/conteudos/','Conteúdos'),(None,'Artigos')]))+section('Todos os artigos',articlecards(articles))+section('Mais reflexões',link('/posts/','Ler os posts →')+' · '+link('/conteudos/','Buscar por tema →')),og='img/series/o-lado-b-da-lideranca.jpg')
page('posts','Posts','Textos publicados por Sérgio Missão sobre liderança, cultura e relacionamento.',hero('Redes sociais','Reflexões do dia a dia.','Posts de Sérgio Missão, com acesso à publicação original.','','',crumbs([('/conteudos/','Conteúdos'),(None,'Posts')]))+'<div class="wrap reading prose">'+''.join('<article id="'+p['_id']+'"><h2>'+E(p['titulo'])+'</h2><p class="meta">'+datebr(p['data'])+' · '+E(tema(p))+'</p>'+(image(p['imagem'],p.get('imagemAlt',''),'post-image') if p.get('imagem','').startswith('img/linkedin/') else '')+'<details><summary>Ler o texto completo</summary>'+rich(p['texto'])+'</details>'+link(p['link'],'Ver no LinkedIn →',ext=True)+'</article>' for p in posts)+'</div>')

# ---------------------------------------------------------------- série Quem você contrataria?
# Fonte: data/quem-voce-contrataria.html (o Site Upd acrescenta um <article class="round"> por rodada).
# O gerador monta a galeria /quem-voce-contrataria/ e uma página por rodada.
QVC_SRC = (OUT/'data/quem-voce-contrataria.html').read_text(encoding='utf-8')
QVC_HEAD = QVC_SRC.split('</head>')[0]
QVC_CSS_EXTRA = '''
.msg-choice{display:inline-flex;flex-wrap:wrap;gap:.8rem 1rem}.msg-choice>summary{list-style:none;cursor:pointer}.msg-choice>summary::-webkit-details-marker{display:none}.msg-choice[open]>summary{display:none}.msg-options{display:flex;flex-wrap:wrap;gap:.8rem 1rem}
html{scroll-padding-top:96px}
@media (prefers-color-scheme:light){:root:not([data-theme="dark"]){--paper:#F4F6F9;--ink:#001F42;--muted:#4F5B73;--brand:#001F42;--btn-bg:#001F42;--panel:#001F42;--amber:#00A99D;--amber-ink:#00756D;--focus:#00857C}}
.qvc-crumb{display:block!important;font-size:.85rem;margin-top:8px}.qvc-crumb>*{display:inline}.qvc-crumb a{color:inherit}.qvc-foot{display:flex;flex-wrap:wrap;gap:8px 20px}
.qvc-section{padding-top:40px;padding-bottom:8px}
.qvc-sub{color:var(--muted,#4F5B73);max-width:46rem;margin:.4rem 0 0}
.qvc-paths{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px;margin-top:22px}
.qvc-path{background:var(--surface,#fff);border:1px solid var(--line,#DCE1EA);border-top:4px solid var(--amber,#C98A1B);border-radius:14px;padding:22px;display:flex;flex-direction:column}
.qvc-path h3{font-size:1.3rem;margin:.2rem 0 .6rem}.qvc-path p{margin:0 0 1rem}
.qvc-path-act{margin-top:auto;display:flex;flex-direction:column;align-items:flex-start;gap:.7rem}
.qvc-path .btn-primary{background:var(--btn-bg);color:var(--btn-fg)}
.intro .actions{display:flex;flex-wrap:wrap;gap:.8rem 1rem;margin-top:1.6rem}
.qvc-feature-t{font-size:clamp(1.5rem,3vw,2.1rem);margin:.3rem 0 .6rem}.qvc-h3{font-size:1.35rem;margin-top:10px}
#rodadas{scroll-margin-top:90px}
@media(max-width:900px){.qvc-paths{grid-template-columns:1fr}}
.qvc-feature{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:32px;align-items:center;text-decoration:none;color:inherit;border-radius:18px;padding:18px;border:2px solid transparent}
.qvc-feature:hover,.qvc-feature:focus-visible{border-color:currentColor}
.qvc-feature img{width:100%;max-width:460px;height:auto;aspect-ratio:1/1;object-fit:cover;border-radius:14px}
.qvc-feature h2{margin:.3rem 0 .6rem}
.qvc-novo{display:inline-block;background:#61E0D3;color:#001F42;font-weight:700;font-size:.78rem;letter-spacing:.08em;text-transform:uppercase;border-radius:20px;padding:4px 12px;margin-right:8px}
.qvc-more{font-weight:700;text-decoration:underline}
.qvc-grid{list-style:none;padding:0;margin:18px 0 0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.qvc-grid li{margin:0}.qvc-grid a{display:block;border-radius:12px;overflow:hidden;border:2px solid transparent}
.qvc-grid a:hover,.qvc-grid a:focus-visible{border-color:currentColor}
.qvc-grid img{width:100%;height:auto;aspect-ratio:1/1;object-fit:cover;display:block;transition:transform .25s}
.qvc-grid a:hover img{transform:scale(1.03)}
.qvc-steps{margin:18px 0 0;padding-left:1.3rem}.qvc-steps li{margin-bottom:.5rem}
.qvc-pager{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;padding:8px 0 32px}
.qvc-pager a{font-weight:600}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media(max-width:700px){.qvc-feature{grid-template-columns:1fr;gap:16px;padding:8px}.qvc-grid{gap:10px}}
@media(prefers-reduced-motion:reduce){.qvc-grid img{transition:none}}
'''
qvc_intro_text = re.search(r'<div class="intro-text">(.*?)</div>', QVC_SRC, re.S).group(1).strip()
qvc_rounds = []
for art, slug in re.findall(r'(<article class="round" id="([a-z0-9-]+)".*?</article>)', QVC_SRC, re.S):
    num = int(re.search(r'Rodada (\d+)', art).group(1))
    cargo = re.sub(r'<[^>]+>', '', re.sub(r'<span>Vaga:</span>', '', re.search(r'<h2[^>]*>(.*?)</h2>', art, re.S).group(1))).strip()
    im = re.search(r'<img src="(img/[^"]+)" alt="([^"]*)"', art)
    hook = re.search(r'<p class="round-hook">(.*?)</p>', art, re.S)
    art_abs = art.replace('src="img/', 'src="/quem-voce-contrataria/img/').replace('href="img/', 'href="/quem-voce-contrataria/img/').replace(' · a mais recente', '')
    qvc_rounds.append({'slug': slug, 'num': num, 'cargo': cargo, 'img': '/quem-voce-contrataria/' + im.group(1), 'alt': html.unescape(im.group(2)),
                       'hook': html.unescape(re.sub(r'<[^>]+>', '', hook.group(1))) if hook else '', 'html': art_abs})
qvc_rounds.sort(key=lambda r: r['num'])
assert qvc_rounds, 'Nenhuma rodada encontrada'
QVC_WA = wa_text('Olá! Vi a série Quem você contrataria? e gostaria de me preparar e simular uma entrevista com você.')

def qvc_header(crumbs_html):
    return (header_html('quem-voce-contrataria').split('</a>', 1)[1]  # o link "Pular para o conteúdo" já está no documento
            + '<nav class="wrap qvc-crumb" aria-label="Você está em">' + crumbs_html + '</nav>')

QVC_FOOTER = ('<footer class="footer"><div class="wrap"><p class="qvc-foot"><a href="/palestras/">Palestras</a><a href="/mentoria/">Mentoria</a><a href="/consultoria/">Consultoria</a><a href="/treinamentos/">Treinamentos</a><a href="/organizadores/">Para organizadores</a><a href="/contato/">Contato</a></p>'
              '<p><a href="' + E(wa('uma proposta')) + '">WhatsApp: +55 11 91088-0128</a> · <a href="mailto:contato@sergiomissao.com.br">contato@sergiomissao.com.br</a> · <a href="https://www.linkedin.com/in/missao" target="_blank" rel="noopener">LinkedIn</a> · <a href="https://www.instagram.com/sergio.missao" target="_blank" rel="noopener">Instagram</a></p>'
              '<p>© <span id="ano">2026</span> Sérgio Missão · Misson</p></div></footer>')

def qvc_prepare(heading_tag='h2'):
    return ('<section class="bridge" aria-labelledby="ponte-t"><div class="wrap"><div class="bridge-box"><div>'
            '<p class="eyebrow">E quando o candidato for você?</p>'
            f'<{heading_tag} id="ponte-t">Prepare-se para a sua entrevista.</{heading_tag}>'
            '<p>Do outro lado da mesa, alguém também vai pesar seus talentos e seus riscos. A preparação ajuda você a apresentar suas melhores características, os projetos que conduziu e os resultados que entregou, com exemplos claros e no tempo certo.</p>'
            '<p><b>Como funciona</b></p><ol class="qvc-steps">'
            '<li><b>Análise da vaga:</b> identificar o que a empresa procura e os pontos que mais pesam na decisão.</li>'
            '<li><b>Sua trajetória:</b> escolher as experiências, os projetos e os resultados que respondem a esses pontos.</li>'
            '<li><b>Simulação:</b> entrevista com o mentor no papel de entrevistador.</li>'
            '<li><b>Feedback e nova rodada:</b> ajustar respostas, postura e perguntas, e praticar de novo.</li></ol></div>'
            '<div class="actions"><a class="btn btn-light" href="' + AGENDA + '">Agende um horário</a>'
            '<a class="btn btn-outline-light" href="/como-funciona-simulacao-entrevista/">Como funciona a simulação</a>'
            + msg_choice('a preparação para entrevista', cls='btn btn-outline-light', opt_cls=('btn btn-light', 'btn btn-outline-light'), wa_url=QVC_WA).replace('<details class="msg-choice"', '<details class="msg-choice" id="wa-sim"', 1) + '</div>'
            '</div></div></section>')

def qvc_doc(path, title, desc, og, main_html, crumbs_html, script=''):
    url = BASE + '/' + path + '/'
    head = QVC_HEAD
    head = re.sub(r'<title>.*?</title>', '<title>' + E(title) + ' | Misson · Propósito em ação</title>', head)
    head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + E(desc), head)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, head)
    head = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + E(title), head)
    head = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m.group(1) + E(desc), head)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, head)
    head = re.sub(r'(<meta property="og:image" content=")[^"]*', lambda m: m.group(1) + BASE + og, head)
    head = head.replace('href="../', 'href="/')
    doc = (head + '<style>' + QVC_CSS_EXTRA + '</style>' + HEADER_ASSETS + '</head><body><a class="skip" href="#conteudo">Pular para o conteúdo</a>\n'
           + qvc_header(crumbs_html) + '\n<main id="conteudo">' + main_html + '</main>\n' + QVC_FOOTER
           + '<script>document.getElementById("ano").textContent=new Date().getFullYear();' + script + '</script></body></html>')
    write(path + '/index.html', doc)
    pages[path] = title

newest = qvc_rounds[-1]
others = list(reversed(qvc_rounds[:-1]))
QVC_WA_ENTREVISTADOR = wa_text('Olá! Vi a série Quem você contrataria? e quero me preparar para entrevistar e escolher candidatos.')
QVC_WA_AVALIACAO = wa_text('Olá! Vi a série Quem você contrataria? e quero me preparar para uma avaliação de desempenho.')
qvc_paths = [
    ('Vai ser entrevistado?', 'Para candidatos',
     'Analisar a vaga como quem decide, escolher os projetos e resultados que respondem ao que a empresa procura e falar das suas fortalezas e dos seus pontos de melhoria com clareza. Termina com simulação e feedback.',
     [(AGENDA, 'Agendar a preparação', True), ('/como-funciona-simulacao-entrevista/', 'Como funciona a simulação', False)]),
    ('Vai entrevistar alguém?', 'Para gestores e recrutadores',
     'Definir o que a vaga realmente exige, preparar as perguntas e comparar candidatos pelos critérios certos, sem se deixar levar pela primeira impressão. É o exercício da série aplicado à sua vaga.',
     [(QVC_WA_ENTREVISTADOR, 'Conversar sobre a minha vaga', True), ('/decisor-por-um-dia/', 'Conhecer o método Decisor por um Dia', False)]),
    ('Tem avaliação de desempenho?', 'Para avaliador e avaliado',
     'Chegar com entregas e evidências organizadas, receber e dar feedback sem defensiva e sair da conversa com próximos passos combinados.',
     [(QVC_WA_AVALIACAO, 'Preparar a minha avaliação', True), ('/mentoria/#avaliacao', 'Ver como funciona', False)]),
]
def qvc_path_card(t, who, txt, links):
    acts = ''.join('<a class="' + ('btn btn-primary' if prim else 'qvc-more') + '" href="' + E(u) + '"' + (' target="_blank" rel="noopener"' if u.startswith('http') else '') + '>' + E(l) + '</a>' for u, l, prim in links)
    return '<article class="qvc-path"><p class="eyebrow">' + E(who) + '</p><h3>' + E(t) + '</h3><p>' + E(txt) + '</p><div class="qvc-path-act">' + acts + '</div></article>'
gallery = ('<section class="intro" aria-labelledby="titulo"><div class="wrap"><div class="intro-box"><p class="eyebrow">Série no LinkedIn · Preparação para entrevistas</p><h1 id="titulo">Quem você contrataria?</h1>'
           '<div class="intro-text">' + qvc_intro_text + '<p><b>Na sua próxima entrevista, quem vai ser analisado é você.</b> O mesmo olhar que pesa talentos e riscos dos personagens vai pesar os seus. Com preparação, você mostra a sua melhor versão: o que você entrega, onde ainda está crescendo e por que é a escolha certa para a vaga.</p></div>'
           '<div class="actions"><a class="btn btn-light" href="' + AGENDA + '">Agendar uma preparação</a><a class="btn btn-outline-light" href="#rodadas">Ver as rodadas da série</a></div></div></div></section>'
           '<section class="wrap qvc-section" aria-labelledby="lados-t"><h2 id="lados-t">Prepare-se dos dois lados da mesa</h2><p class="qvc-sub">Entrevista de emprego, processo interno, seleção para a sua equipe ou avaliação de desempenho: em todas, alguém decide a partir do que vê e ouve.</p>'
           '<div class="qvc-paths">' + ''.join(qvc_path_card(*c) for c in qvc_paths) + '</div></section>'
           '<section class="wrap qvc-section" id="rodadas" aria-labelledby="novo-t"><h2 class="qvc-h2">As rodadas da série</h2><p class="qvc-sub">Escolha uma rodada, analise os candidatos e decida quem fica com a vaga.</p><a class="qvc-feature" href="/quem-voce-contrataria/' + newest['slug'] + '/">'
           '<img src="' + newest['img'] + '" alt="' + E(newest['alt']) + '" width="900" height="900">'
           '<div><p><span class="qvc-novo">Novo</span><span class="eyebrow">Rodada ' + f"{newest['num']:02d}" + '</span></p><h3 id="novo-t" class="qvc-feature-t">Vaga: ' + E(newest['cargo']) + '</h3>'
           + ('<p>' + E(newest['hook']) + '</p>' if newest['hook'] else '')
           + '<p>Analise os candidatos e decida qual é o melhor perfil para a vaga. Todos têm talento, todos têm riscos: o que pesa mais para esta posição?</p><p class="qvc-more">Ver a rodada e escolher o candidato →</p></div></a></section>'
           '<section class="wrap qvc-section" aria-labelledby="todas-t"><h3 id="todas-t" class="qvc-h3">Rodadas anteriores</h3><ul class="qvc-grid">'
           + ''.join('<li><a href="/quem-voce-contrataria/' + r['slug'] + '/" aria-label="Rodada ' + f"{r['num']:02d}" + ': ' + E(r['cargo']) + '"><img src="' + r['img'] + '" alt="" width="300" height="300" loading="lazy"></a></li>' for r in others)
           + '</ul></section>' + qvc_prepare())
slugs_js = json.dumps([r['slug'] for r in qvc_rounds])
qvc_doc('quem-voce-contrataria', 'Quem você contrataria?', 'Série de Sérgio Missão no LinkedIn: personagens famosos disputam uma vaga. Analise os perfis, escolha o candidato e prepare-se para a sua própria entrevista.',
        newest['img'], gallery, '<a href="/conteudos/">Conteúdos</a> › <span aria-current="page">Quem você contrataria?</span>',
        # links antigos com âncora (/quem-voce-contrataria/#cargo) abrem a página da rodada
        'var s=' + slugs_js + ',h=location.hash.slice(1);if(s.indexOf(h)>-1)location.replace("/quem-voce-contrataria/"+h+"/");')
for i, r in enumerate(qvc_rounds):
    prev_r = qvc_rounds[i - 1] if i > 0 else None
    next_r = qvc_rounds[i + 1] if i + 1 < len(qvc_rounds) else None
    pager = ('<nav class="wrap qvc-pager" aria-label="Outras rodadas">'
             + ('<a href="/quem-voce-contrataria/' + prev_r['slug'] + '/">← Rodada ' + f"{prev_r['num']:02d}" + ': ' + E(prev_r['cargo']) + '</a>' if prev_r else '<span></span>')
             + '<a href="/quem-voce-contrataria/">Ver todas as rodadas</a>'
             + ('<a href="/quem-voce-contrataria/' + next_r['slug'] + '/">Rodada ' + f"{next_r['num']:02d}" + ': ' + E(next_r['cargo']) + ' →</a>' if next_r else '<span></span>')
             + '</nav>')
    art = r['html'].replace('<h2 ', '<h1 ', 1).replace('</h2>', '</h1>', 1)
    if r is newest:
        art = art.replace('<p class="eyebrow">', '<p class="eyebrow"><span class="qvc-novo">Novo</span>', 1)
    main_html = '<div class="wrap rounds qvc-section">' + art + '</div>' + pager + qvc_prepare()
    qvc_doc('quem-voce-contrataria/' + r['slug'], 'Quem você contrataria? Rodada ' + f"{r['num']:02d}" + ': ' + r['cargo'],
            (r['hook'] + ' ' if r['hook'] else '') + 'Personagens famosos disputam a vaga de ' + r['cargo'] + '. Quem você contrataria e por quê?',
            r['img'], main_html,
            '<a href="/conteudos/">Conteúdos</a> › <a href="/quem-voce-contrataria/">Quem você contrataria?</a> › <span aria-current="page">Rodada ' + f"{r['num']:02d}" + '</span>')

items = []
for a in articles: items.append((a['data'],'Artigo',tema(a),a['titulo'],a['resumo'],'/artigos/'+a['slug']+'/'))
for p in posts:
    resumo = re.sub(r'\s+',' ',p['texto']).strip()[:150].rsplit(' ',1)[0]+'…'
    items.append((p['data'],'Post',tema(p),p['titulo'],resumo,'/posts/#'+p['_id']))
for r in reversed(qvc_rounds):
    items.append(('','Série','Carreira e decisões','Quem você contrataria? — Rodada '+f"{r['num']:02d}"+': '+r['cargo'],r['hook'] or 'Personagens famosos disputam a vaga. Quem você contrataria e por quê?','/quem-voce-contrataria/'+r['slug']+'/'))
items.append(('','Série','Liderança e gestão','O Lado B da Liderança (newsletter)','Todas as edições da newsletter, preservadas na íntegra.','/artigos/'))
items.append(('','Experiência','Carreira e decisões','Decisor por um Dia','Método para preparar entrevistas, avaliações e negociações pensando como quem decide.','/decisor-por-um-dia/'))
items.append(('','Experiência','Carreira e decisões','Como funciona a simulação de entrevista','Passo a passo e agenda da simulação, com o mentor no papel de entrevistador.','/como-funciona-simulacao-entrevista/'))
dated = sorted([i for i in items if i[0]], key=lambda i:i[0], reverse=True)
undated = [i for i in items if not i[0]]
FORMATOS = ['Artigo','Post','Série','Experiência']
def item_html(i):
    d,f,t,ti,re_,u = i
    return ('<li class="c-item" data-formato="'+E(f)+'" data-tema="'+E(t)+'"><p class="c-meta"><span class="badge">'+E(f)+'</span> '+E(t)+((' · <time datetime="'+d+'">'+datebr(d)+'</time>') if d else '')+'</p>'
            '<h3>'+link(u,ti)+'</h3><p>'+E(re_)+'</p></li>')
filters = ('<form class="filters" role="search" aria-label="Filtrar conteúdos" hidden><div class="field"><label for="busca">Buscar por título ou tema</label><input id="busca" type="search" autocomplete="off" placeholder="Ex.: assembleia, burnout, entrevista"></div>'
           '<div class="field"><label for="f-formato">Formato</label><select id="f-formato"><option value="">Todos</option>'+''.join('<option>'+f+'</option>' for f in FORMATOS)+'</select></div>'
           '<div class="field"><label for="f-tema">Tema</label><select id="f-tema"><option value="">Todos</option>'+''.join('<option>'+E(t)+'</option>' for t in TEMAS)+'</select></div>'
           '<button class="button secondary" type="reset">Limpar</button></form><p class="c-count" role="status" aria-live="polite"></p>'
           '<p class="c-empty" hidden>Nenhum conteúdo encontrado. Tente outra palavra ou '+link('/conteudos/','veja todos os conteúdos')+'.</p>')
quick = ('<div class="grid four">'+''.join('<a class="card program" href="'+u+'"><h3>'+E(n)+'</h3><p>'+E(d)+'</p></a>' for n,u,d in [
    ('O Lado B da Liderança','/artigos/',str(len(articles))+' artigos e edições da newsletter'),('Posts','/posts/',str(len(posts))+' reflexões do dia a dia'),
    ('Quem você contrataria?','/quem-voce-contrataria/',str(len(qvc_rounds))+' rodadas da série'),('Decisor por um Dia','/decisor-por-um-dia/','Método e simulação de entrevista')])+'</div>')
body = hero('Conteúdos','Textos, séries e experiências.','Artigos da newsletter O Lado B da Liderança, posts, a série Quem você contrataria? e o método Decisor por um Dia. Filtre por tema e formato.','')
body += section('Por onde começar',quick,'formatos')
body += section('Todos os conteúdos',filters+'<ul class="c-list" id="lista">'+''.join(item_html(i) for i in dated+undated)+'</ul>','todos')
page('conteudos','Conteúdos','Artigos, posts, a série Quem você contrataria? e o método Decisor por um Dia, com busca por tema e formato.',body,og='img/series/o-lado-b-da-lideranca.jpg')

# ---------------------------------------------------------------- destaque e carrosséis da home (jan/2027)
# Destaque institucional fixo (2/3) + dois carrosséis independentes (1/3). Fonte: sergiomissao-site/data/destaques.json.
DESTAQUES = json.loads((OUT / 'data/destaques.json').read_text())
SITE_NOME = {'sergiomissao':'misson.com.br','burnei':'burnei.com.br','missaocoop':'missaocoop.com.br'}
UTM = 'utm_source=misson.com.br&utm_medium=carrossel-home&utm_campaign=destaques'

def slide_url(u):
    if u.startswith('http') and 'misson.com.br' not in u:
        base, _, frag = u.partition('#')
        return base + ('&' if '?' in base else '?') + UTM + ('#' + frag if frag else '')
    return u

def slide_img(d):
    src = d.get('imagem') or ''
    if not src: return ''
    if not src.startswith('http'): src = '/' + src.lstrip('/')
    return src

def slide_data(d):
    return {'site': d['site'], 'rotulo': d['rotulo'], 'titulo': d['titulo'], 'texto': d['texto'], 'cta': d['cta'],
            'link': slide_url(d['link']), 'ext': d['link'].startswith('http') and 'misson.com.br' not in d['link'],
            'imagem': slide_img(d), 'imagemAlt': d.get('imagemAlt', ''), 'ajuste': d.get('ajuste', 'cover'), 'rodape': d.get('rodape', '')}

def car_slide(d, on=False, pool_site='', eager=False):
    """Cartão inteiro clicável: imagem, categoria e título curto."""
    cls = 'car-slide' + (' on' if on else '') + ('' if d['imagem'] else ' car-mark') + (' car-contain' if d['imagem'] and d['ajuste'] == 'contain' else '')
    ext = ' target="_blank" rel="noopener"' if d['ext'] else ''
    media = ('<span class="car-media"><img src="'+E(d['imagem'])+'" alt="'+E(d['imagemAlt'])+'" loading="'+('eager' if eager else 'lazy')+'" decoding="async"></span>'
             if d['imagem'] else '<span class="car-media" aria-hidden="true">'+E(SITE_NOME[d['site']])+'</span>')
    logo = '<img class="car-logo" src="/img/logos/'+E(d['site'])+'.png" alt="" width="40" height="40" loading="lazy">' if d['site'] != 'sergiomissao' else ''
    return ('<div class="'+cls+'" data-site="'+E(d['site'])+'"'+(' data-pool="'+pool_site+'"' if pool_site else '')+'>'
            '<a class="car-link" href="'+E(d['link'])+'"'+ext+'>'+logo+media
            +'<span class="car-cap"><span class="car-cat">'+E(d['rotulo'])+'</span><span class="car-title">'+E(d['titulo'])+'</span>'
            '<span class="sr-only">'+(' (abre em nova aba)' if d['ext'] else '')+'</span></span></a></div>')

def carousel(id_, name, label, ms, slides):
    """slides: [(item, site do sorteio ou '')]"""
    return ('<section class="car" id="'+id_+'" data-ms="'+str(ms)+'" aria-roledescription="carrossel" aria-label="'+E(label)+'">'
            '<h2 class="car-name">'+E(name)+'</h2>'
            + ''.join(car_slide(d, on=i == 0, pool_site=p) for i, (d, p) in enumerate(slides)) +
            '<div class="car-controls" hidden><div class="car-dots" role="group" aria-label="Escolher item: '+E(label)+'">'
            + ''.join('<button type="button" class="car-dot" aria-label="Item '+str(i)+' de '+str(len(slides))+'"'+(' aria-current="true"' if i == 1 else '')+'></button>' for i in range(1, len(slides)+1)) +
            '</div><button type="button" class="car-pause" aria-label="Pausar a troca automática">❚❚</button></div></section>')

def feature_html(p):
    titulo = ''.join('<span>'+E(x)+'</span> ' for x in p['titulo']).strip()
    return ('<article class="feature"><div class="feature-photo"><img src="/'+E(p['imagem'])+'" alt="'+E(p['imagemAlt'])+'" width="1536" height="1024" style="--pos:'+E(p.get('posicao','50% 18%'))+'" loading="eager" decoding="async" fetchpriority="high"></div>'
            '<div class="feature-body"><p class="feature-id">'+E(p['identificacao'])+'</p><h1>'+titulo+'</h1><p class="feature-desc">'+E(p['texto'])+'</p>'
            +link(p['link'], p['cta']+' →', 'button')+'</div></article>')

ladob = sorted([a for a in articles if a.get('tipo') == 'O Lado B da Liderança'], key=lambda a: a['data'], reverse=True)[0]
slide1 = {'site':'sergiomissao','rotulo':'O Lado B da Liderança · Nova edição · '+datebr(ladob['data']),'titulo':ladob['titulo'],'texto':ladob['resumo'],
          'cta':'Ler a edição completa','link':'/artigos/'+ladob['slug']+'/','imagem':ladob.get('imagem') or 'img/series/o-lado-b-da-lideranca.jpg',
          'imagemAlt':ladob.get('imagemAlt') or 'O Lado B da Liderança','ajuste':'contain'}
pool = list(DESTAQUES['aleatorio'])
ultimo_post = sorted(posts, key=lambda p: p['data'], reverse=True)[0]
pool.append({'site':'sergiomissao','rotulo':'Post · '+datebr(ultimo_post['data']),'titulo':ultimo_post['titulo'],
             'texto':re.split(r'\n\s*\n', ultimo_post['texto'].strip())[0][:220],'cta':'Ler o post','link':'/posts/#'+ultimo_post['_id'],
             'imagem':ultimo_post.get('imagem',''),'imagemAlt':ultimo_post.get('imagemAlt',''),'ajuste':'cover'})
r = qvc_rounds[-1]
pool.append({'site':'sergiomissao','rotulo':'Série Quem você contrataria? · Rodada '+f"{r['num']:02d}",'titulo':'Vaga: '+r['cargo'],
             'texto':(r['hook']+' ' if r['hook'] else '')+'Escolha o seu candidato e defenda a escolha.','cta':'Ver os candidatos',
             'link':'/quem-voce-contrataria/'+r['slug']+'/','imagem':r['img'].lstrip('/'),'imagemAlt':r['alt'],'ajuste':'contain'})
mc_principal = dict(DESTAQUES['missaocoop'])
pool = [slide_data(p) for p in pool if p['site'] in ('burnei', 'missaocoop')]  # o destaque principal já tem cartão fixo
from datetime import date as _date
def _sem_js(site):                                             # sem JavaScript: alterna o item a cada publicação do site
    itens = [p for p in pool if p['site'] == site]
    return itens[_date.today().toordinal() % len(itens)]

# Carrossel 1 (5 s): conteúdos. Newsletter e artigos saem do editorial.json; a série, da última rodada.
slide1['rotulo'] = 'Newsletter O Lado B da Liderança · ' + datebr(ladob['data'])
conteudos = [(slide_data(slide1), '')]
for a in sorted([a for a in articles if a is not ladob], key=lambda a: a['data'], reverse=True)[:2]:
    conteudos.append((slide_data({'site':'sergiomissao','rotulo':'Artigo recente · '+datebr(a['data']),'titulo':a['titulo'],'texto':a['resumo'],'cta':'Ler',
        'link':'/artigos/'+a['slug']+'/','imagem':a.get('imagem') or 'img/series/o-lado-b-da-lideranca.jpg','imagemAlt':a.get('imagemAlt',''),'ajuste':'contain'}), ''))
conteudos.append((slide_data({'site':'sergiomissao','rotulo':'Quem você contrataria? · Rodada '+f"{r['num']:02d}",'titulo':'Vaga: '+r['cargo'],'texto':'','cta':'Ver os candidatos',
    'link':'/quem-voce-contrataria/'+r['slug']+'/','imagem':r['img'].lstrip('/'),'imagemAlt':r['alt'],'ajuste':'contain'}), ''))
conteudos.append((_sem_js('burnei'), 'burnei'))
conteudos.append((slide_data({'site':'sergiomissao','rotulo':'Post · '+datebr(ultimo_post['data']),'titulo':ultimo_post['titulo'],'texto':'','cta':'Ler o post',
    'link':'/posts/#'+ultimo_post['_id'],'imagem':ultimo_post.get('imagem') or 'img/series/o-lado-b-da-lideranca.jpg','imagemAlt':ultimo_post.get('imagemAlt',''),'ajuste':'contain'}), ''))

# Carrossel 2 (7 s): soluções e projetos. Textos e links em data/destaques.json.
def fixo(chave): return (slide_data(DESTAQUES[chave]), '')
solucoes = [fixo('palestra'), fixo('mentoria'), fixo('produto'),
    (slide_data({'site':'sergiomissao','rotulo':'Quem você contrataria? · Preparação','titulo':'Vai entrevistar ou ser entrevistado?','texto':'','cta':'Agendar um horário',
        'link':'/agendar/','imagem':r['img'].lstrip('/'),'imagemAlt':r['alt'],'ajuste':'contain'}), ''),
    fixo('consultoria')]
legado = DESTAQUES.get('legado')
if legado and _date.today().isoformat() <= legado.get('ate', '9999-12-31'):
    solucoes.append(fixo('legado'))
solucoes.append((slide_data(mc_principal), ''))
solucoes.append((_sem_js('missaocoop'), 'missaocoop'))

mosaic = ('<section class="mosaic" aria-label="Destaques"><div class="wrap">' + feature_html(DESTAQUES['principal'])
          + '<div class="side-col">' + carousel('car-conteudos','Conteúdos','Conteúdos',5000,conteudos)
          + carousel('car-solucoes','Soluções e projetos','Soluções e projetos',7000,solucoes) + '</div></div>'
          '<script type="application/json" id="hs-pool">'+json.dumps(pool, ensure_ascii=False).replace('</','<\\/')+'</script></section>')

# ---------------------------------------------------------------- publicidade e parcerias (jan/2027)
# Fonte: sergiomissao-site/data/publicidade.json. Fica logo abaixo dos carrosséis, separada do conteúdo editorial.
PUBLICIDADE = json.loads((OUT / 'data/publicidade.json').read_text())

def _externo(u):
    return ' target="_blank" rel="noopener"' if u.startswith('http') and 'misson.com.br' not in u else ''

def ad_card(a):
    sl = a['slides'][:3]
    itens = ''
    for i, d in enumerate(sl):
        foto = ('<img src="/'+E(d['imagem'])+'" alt="'+E(d['imagemAlt'])+'" style="object-position:'+E(d.get('posicao', '50% 50%'))+'" loading="lazy" decoding="async">') if d['imagem'] else ''
        aviso = '<span class="sr-only"> (abre em nova aba)</span>' if _externo(d['link']) else ''
        itens += ('<a class="ad-slide'+(' on' if not i else '')+('' if d['imagem'] else ' ad-solid')+'" href="'+E(d['link'])+'"'+_externo(d['link'])+'>'+foto
                  +'<span class="ad-cap"><span class="ad-brand">'+E(d.get('marca', a['marca']))+'</span><span class="ad-text">'+E(d['texto'])+'</span>'
                  '<span class="ad-cta">'+E(d['cta'])+' →</span>'+aviso+'</span></a>')
    pontos = ('<div class="ad-dots" hidden>'+''.join('<button type="button" aria-label="'+E(a['marca'])+': imagem '+str(i)+' de '+str(len(sl))+'"></button>' for i in range(1, len(sl)+1))+'</div>') if len(sl) > 1 else ''
    return '<li class="ad-tile" id="ad-'+E(a['id'])+'" data-ms="'+str(int(a.get('segundos', 5)*1000))+'">'+itens+pontos+'</li>'

def publicidade_html():
    ativos = [a for a in PUBLICIDADE['anuncios'] if a.get('ativo', True)]
    if not ativos: return ''
    contatos = ''.join('<a href="'+E(x['link'])+'"'+_externo(x['link'])+'>'+E(x['rotulo'])+'</a>' for a in ativos for x in a.get('contatos', []))
    return ('<section class="ads" id="publicidade" aria-labelledby="publicidade-titulo"><div class="wrap ads-wrap"><h2 id="publicidade-titulo">'
            +E(PUBLICIDADE['titulo'])+'</h2><ul class="ads-grid">'+''.join(ad_card(a) for a in ativos)+'</ul>'
            +('<p class="ads-contact"><span>Anuncie aqui:</span> '+contatos+'</p>' if contatos else '')+'</div></section>')

# ---------------------------------------------------------------- home
body = mosaic + publicidade_html() + ('<div class="intro-strip"><div class="wrap">'
        '<p class="lead">De uma convenção de vendas a uma reunião de conselho, o trabalho começa pela conversa que precisa acontecer. Conheça as palestras, a mentoria executiva e os projetos de consultoria.</p>'
        '<div class="actions">'+link('/palestras/','Escolher uma palestra','button')+link('/contato/','Conversar sobre minha demanda','button secondary')+'</div>'
        '<p class="quick">'+link('/mentoria/','Mentoria →')+link('/consultoria/','Consultoria →')+'<a class="text-link" href="/sobre/#marca">Por que Misson? →</a></p></div></div>')
sits = [('Estou montando a programação de um evento','Compare as palestras, abra a ficha e encaminhe ao comitê. Biografia e fotos estão prontas para divulgação.',[('/palestras/','Ver as palestras'),('/organizadores/','Material para organizadores')]),
        ('Preciso discutir uma decisão como líder','Mentoria executiva para quem assumiu mais responsabilidade, mudou de cargo ou tem uma conversa decisiva pela frente.',[('/mentoria/','Conhecer a mentoria'),('/mentoria/#entrevistas','Entrevistas, avaliação e negociação')]),
        ('Minha equipe enfrenta um problema que se repete','Consultoria com diagnóstico e acompanhamento quando a questão está entre pessoas e áreas, não em uma pessoa só.',[('/consultoria/','Conhecer a consultoria'),('/consultoria/#diagnostico','Como funciona o diagnóstico')])]
body += section('Por onde começar','<div class="grid three situations">'+''.join('<article class="card situation reveal"><p class="eyebrow">Situação '+str(i)+'</p><h3>“'+E(t)+'”</h3><p>'+E(d)+'</p><div class="card-actions">'+link(l[0][0],l[0][1],'button')+link(l[1][0],l[1][1]+' →')+'</div></article>' for i,(t,d,l) in enumerate(sits,1))+'</div>'
        '<p class="also">Quando a necessidade é desenvolver uma habilidade em grupo, como liderança, comunicação ou negociação, os '+link('/treinamentos/','treinamentos')+' são o formato indicado.</p>','servicos')
body += section('Palestras para o seu próximo encontro',talkcards()+'<p>'+link('/palestras/#fichas','Fichas para encaminhar ao comitê →')+'</p>','palestras')
body += section('Mentoria e consultoria','<div class="grid two"><article class="card"><p class="eyebrow">Para uma pessoa</p><h3>Mentoria</h3><p>Mentoria executiva e preparação para entrevistas, avaliação de desempenho e negociação. Parte da experiência como diretor em multinacional.</p>'+link('/mentoria/','Conhecer a mentoria →')+'</article>'
        '<article class="card"><p class="eyebrow">Para a organização</p><h3>Consultoria</h3><p>Diagnóstico, acompanhamento e treinamento para desafios de liderança, comunicação e cultura em empresas.</p>'+link('/consultoria/','Conhecer a consultoria →')+'</article></div>','mentoria-consultoria')
body += section('Organizando um evento?','<p class="reading">Biografias, fotos, fichas das palestras e contato comercial reunidos para encaminhar ao comitê.</p>'+link('/organizadores/','Acessar materiais para organizadores →'),'organizadores')
body += section('O Lado B da Liderança',articlecards(articles[:3])+'<p>'+link('/artigos/','Todos os artigos →')+' · '+link('/conteudos/','Todos os conteúdos →')+'</p>','lado-b')
body += section('Prepare-se para a conversa que decide','<p class="reading">Entrevistas, avaliação de desempenho e negociação têm algo em comum: alguém vai pesar o que você entrega. O método Decisor por um Dia ajuda a se preparar pensando como quem decide.</p><div class="actions">'+link('/decisor-por-um-dia/','Conhecer o método','button')+link('/decisor-por-um-dia/#entrevistas','Entrevistas','button secondary')+link('/decisor-por-um-dia/#avaliacao','Avaliação de desempenho','button secondary')+link('/decisor-por-um-dia/#negociacao','Negociação','button secondary')+'</div>','preparacao')
body += '<section class="section" id="quem-voce-contrataria"><div class="wrap">'+serie_quem()+'</div></section>'
body += section('Qual conversa sua organização precisa ter?','<p class="reading">Conte o objetivo, o público e o momento da equipe. A partir disso, o trabalho é alinhado.</p><div class="actions">'+cta('uma proposta para nossa organização','Conversar pelo WhatsApp')+link('/contato/#formulario','Escrever pelo formulário','button secondary')+'</div>','fale')
page('','Estratégia e Desenvolvimento','Sérgio Missão: palestras, mentoria executiva e consultoria em liderança, comunicação, governança e cultura, para empresas.',body,extra_head='<script>document.documentElement.classList.add("js")</script><link rel="stylesheet" href="/assets/home.css"><link rel="stylesheet" href="/assets/publicidade.css"><script defer src="/assets/home.js"></script><script defer src="/assets/publicidade.js"></script>')

# ---------------------------------------------------------------- /trackia
# Textos dos materiais oficiais da Trackia, conforme a prévia R02 aprovada como referência (02/01/2027).
TK_WA = wa_text('Olá! Gostaria de agendar uma apresentação da Trackia.')
TK_MAIL = ('mailto:contato@misson.com.br?subject=' + quote('Trackia | Agendamento de apresentação', safe='')
           + '&body=' + quote('Olá! Gostaria de agendar uma apresentação da Trackia.\r\n\r\nEmpresa:\r\nCidade/UF:\r\nTamanho aproximado da frota:\r\nTelefone:', safe=''))

def tk_btns(rotulo='Fale conosco, conheça a solução'):
    return ('<div class="tk-btns"><a class="button" href="'+E(TK_WA)+'" target="_blank" rel="noopener">'+E(rotulo)+'</a>'
            '<a class="button secondary" href="'+E(TK_MAIL)+'">Fale conosco por e-mail</a></div>')

def tk_card(t, corpo):
    return '<article class="card"><h3>'+E(t)+'</h3>'+corpo+'</article>'

def tk_img(nome, alt, eager=False):
    return '<img src="/img/publicidade/'+nome+'.webp" alt="'+E(alt)+'" loading="'+('eager' if eager else 'lazy')+'" decoding="async">'

def tk_pilar(nome, alt, t, texto):
    return '<article class="card tk-pilar">'+tk_img(nome, alt)+'<div><h3>'+E(t)+'</h3><p>'+E(texto)+'</p></div></article>'

def tk_fig(nome, legenda):
    return '<figure>'+tk_img(nome, legenda)+'<figcaption>'+E(legenda)+'</figcaption></figure>'

body = ('<section class="tk-hero"><div class="wrap">'+crumbs([('/','Início'),(None,'Trackia')])+'<div class="tk-grid"><div>'
        '<img class="tk-logo" src="/img/publicidade/trackia-logo.webp" alt="Trackia. Safe travel, welcome home!">'
        '<h1>Melhore a gestão da sua <span>frota</span></h1>'
        '<p class="lead tk-sub">Inteligência Artificial que transforma a gestão de frotas: uma solução completa de vídeo telemetria que eleva a segurança, maximiza a eficiência operacional e reduz custos.</p>'
        +tk_btns()+'</div><div class="tk-photo">'+tk_img('tk-camera','Câmera Trackia de vídeo telemetria',True)+'</div></div></div></section>')
body += ('<section class="tk-numbers" aria-label="Números divulgados pela Trackia"><div class="wrap"><ul>'
         + ''.join('<li><strong>'+n+'</strong><span>'+E(t)+'</span></li>' for n, t in [('60%','redução de sinistros'),('45%','aumento de eficiência'),('15%','economia em combustível'),('2,5 mi+','veículos monitorados no mundo')])
         + '</ul><p>Números divulgados pela Trackia em trackia.com.br.</p></div></section>')
body += section('Três pilares que protegem sua operação','<div class="grid three">'
        + tk_pilar('tk-cabine','Câmera na cabine identificando o motorista','Segurança','Identifica riscos em tempo real: fadiga, distração, uso de celular e falta de cinto. Ajuda na prevenção de roubos.')
        + tk_pilar('tk-jornada','Painel de jornada e quilometragem','Eficiência','Controle da jornada, paradas, rotas e cercas virtuais. Menos ociosidade e melhor aproveitamento da frota.')
        + tk_pilar('tk-consumo','Painel de eficiência por veículo','Consumo','Condução econômica: menos desperdício e desgaste, com análise por motorista e por veículo.')+'</div>','pilares')
body += ('<section class="tk-band" id="logistica"><div class="wrap"><h2>Tenha uma logística diferenciada</h2><p>Sua operação na tela: onde está cada veículo, o que aconteceu na rota e onde agir.</p><div class="tk-gallery">'
         + tk_fig('tk-rastreamento','Rastreamento da frota') + tk_fig('tk-mapa','Monitoramento em tempo real')
         + tk_fig('tk-painel','Painel de inteligência e segurança') + tk_fig('tk-acidente','Investigação de acidentes')
         + '</div>'+tk_btns('Agende uma apresentação')+'</div></section>')
body += section('Tudo em um dispositivo','<div class="tk-split">'+tk_img('tk-tudo-em-um','Vários equipamentos separados comparados à câmera única da Trackia')
        + '<div><p class="lead">Câmera All-in-One com inteligência artificial embarcada, no lugar de vários equipamentos.</p>'
        + ul(['GPS/GPRS 4G','Wi-Fi integrado','G-Sensor integrado','MDVR integrado','Instalação em 30 minutos'])+'</div></div>','hardware')
body += section('Prova de conceito','<p class="reading">Veja a tecnologia funcionando na sua operação antes de decidir. Consulte as condições com a equipe comercial.</p>'+tk_btns('Solicitar prova de conceito'),'prova-de-conceito')
body += section('Fale conosco, conheça a solução','<p>Atendimento comercial pelo MISSON: WhatsApp (11) 91088-0128 · contato@misson.com.br</p>'+tk_btns('Falar pelo WhatsApp'),'contato-trackia','tk-dark')
body += section('Materiais oficiais e canais da Trackia','<div class="grid two">'
        + tk_card('Materiais oficiais Trackia','<p>'+link('https://canva.link/trackiasolucoes','Apresentação completa ↗',ext=True)+'</p><p>'+link('https://canva.link/trackia-2026-folder','Folder 2026 ↗',ext=True)+'</p>')
        + tk_card('Canais oficiais da Trackia','<p>'+link('https://www.trackia.com.br/','www.trackia.com.br ↗',ext=True)+'</p><p>'+link('mailto:contato@trackia.com.br','contato@trackia.com.br')+'</p><p><a class="text-link" href="https://wa.me/5543988173218" target="_blank" rel="noopener">WhatsApp (43) 98817-3218</a></p>')+'</div>','materiais')
page('trackia','Trackia','Melhore a gestão da sua frota: vídeo telemetria com inteligência artificial da Trackia. Fale conosco e conheça a solução.',body,
     og='img/publicidade/trackia-arte.webp',og_alt='Inteligência Artificial que transforma a gestão de frotas',
     extra_head='<link rel="stylesheet" href="/assets/publicidade.css">')

# ---------------------------------------------------------------- arquivos de apoio
# /reservar/ é editada à mão: o gerador só regrava o cabeçalho.
reserva = (OUT/'reservar/index.html').read_text(encoding='utf-8')
reserva = re.sub(r'<header class="site-header">.*?</header>', lambda m: header_html('reservar').split('</a>',1)[1], reserva, flags=re.S)
if '/assets/header.css' not in reserva:
    reserva = reserva.replace('<link rel="stylesheet" href="/reservar/reservar.css">', '<link rel="stylesheet" href="/reservar/reservar.css">'+HEADER_ASSETS)
write('reservar/index.html', reserva)
old = OUT/'cooperativas/index.html'
if old.exists(): old.unlink()
write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+BASE+('/'+p+'/' if p else '/')+'</loc></url>' for p in pages)+'</urlset>\n')
write('robots.txt','User-agent: *\nAllow: /\nDisallow: /data/\nSitemap: '+BASE+'/sitemap.xml\n')
write('404.html','<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Página não encontrada | Misson · Propósito em ação</title><meta name="robots" content="noindex"><link rel="stylesheet" href="/assets/site.css">'+HEADER_ASSETS+'</head><body>'+header_html('404')+'<main id="conteudo" class="wrap prose"><h1>Página não encontrada</h1><p>O endereço pode ter mudado. Continue pelos caminhos abaixo ou entre em contato.</p><p><a class="button" href="/">Página inicial</a> <a class="button secondary" href="/palestras/">Palestras</a> <a class="button secondary" href="/conteudos/">Conteúdos</a> <a class="text-link" href="/contato/">Contato</a></p></main></body></html>')
MC_COOP = 'https://www.missaocoop.com.br/experiencias/do-associado-ao-conselho/'
write('_redirects','https://sergiomissao.com.br/* https://misson.com.br/:splat 301!\nhttps://www.sergiomissao.com.br/* https://misson.com.br/:splat 301!\nhttp://sergiomissao.com.br/* https://misson.com.br/:splat 301!\nhttp://www.sergiomissao.com.br/* https://misson.com.br/:splat 301!\n'+'/index.html / 301\n'+''.join(f'{o} {MC_COOP} 301\n' for o in ['/cooperativas','/cooperativas/*','/cooperativismo','/cooperativismo/*','/palestras/a-experiencia-do-dono/','/palestra-dono'])+'/entrevistas /mentoria/#entrevistas 301\n/avaliacao /mentoria/#avaliacao 301\n/negociacao /mentoria/#negociacao 301\n/apresentacoes / 301\n/preparacao-entrevistas /mentoria/#entrevistas 301\n/palestra-burnout /palestras/burnout-sem-lados/ 301\n/palestra-desaprenda /palestras/desaprenda-a-liderar/ 301\n')
for p in posts: p.pop('_id', None)
write('data/editorial.json',json.dumps({'artigos':articles,'posts':posts},ensure_ascii=False,indent=2))
print(json.dumps({'preview':PREVIEW,'pages':len(pages),'noindex':sorted(noindex_pages),'articles':len(articles),'posts':len(posts),'rounds':len(qvc_rounds)},ensure_ascii=False))
