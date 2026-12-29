/* Reserva paga (Pix ou cartão) para a sessão de 50 minutos.
   Roda como app da web do Apps Script na conta dona da agenda.
   Segredos ficam em Propriedades do script: STRIPE_SECRET e STRIPE_PUBLICAVEL. */
var CONFIG = {
  VALOR_CENTAVOS: 44500,
  PRODUTO: 'Mentoria',                    // o que esta página vende
  SIGLAS: { 'Mentoria': 'MEN', 'Treinamento': 'TRE', 'Palestra': 'PAL', 'Consultoria': 'CON' },
  PRAZO_MIN: 10,
  DURACAO_MIN: 50,
  DIAS: [1, 2, 3, 4, 5],                  // segunda a sexta (conferir)
  HORARIOS: ['08:00', '12:00', '17:00', '18:00', '19:00', '20:00'], // horário de Brasília
  SEMANA_MINIMA: { '08:00': 2, '12:00': 3, '20:00': 4 }, // 0 = semana atual; 8h a partir da 2ª à frente, 12h da 3ª, 20h só na 4ª
  BLOQUEADOS: ['12-24', '12-25', '12-31', '01-01'],
  ANTECEDENCIA_H: 48,                     // nada nas próximas 48h
  SORTEIO: ['17:00', '18:00', '19:00'],   // até 72h antes, um destes (sorteado por dia) aparece indisponível
  SORTEIO_H: 72,
  SEMANAS_A_FRENTE: 4,                    // semana atual e mais quatro, sempre inteiras; no sábado abre a próxima
  MAX_PENDENTES: 3,                       // limita quem tentar travar a agenda sem pagar
  AGENDA: 'primary',
  ORIGENS: { sm: 'sergiomissao.com.br', burnei: 'burnei.com.br', missaocoop: 'missaocoop.com.br' },
  SITE: 'https://sergiomissao.com.br/reservar/'
};

function doGet() {
  return json_({ ok: true, horarios: horariosLivres_(new Date()), prazoMin: CONFIG.PRAZO_MIN,
    valor: CONFIG.VALOR_CENTAVOS, chave: prop_('STRIPE_PUBLICAVEL') });
}

function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents);
    if (d.acao === 'cupom') return json_(comTrava_(function () { return consultarCupom_(d.cupom, [d.donoEmail, d.donoDoc, d.dono], new Date()); }));
    if (d.acao === 'reservar') return json_(comTrava_(function () { return reservar_(d, new Date()); }));
    if (d.acao === 'status') return json_(comTrava_(function () { return status_(d.id, new Date()); }));
    return json_({ ok: false, erro: 'Pedido inválido.' });
  } catch (err) {
    console.error(err);
    return json_({ ok: false, erro: 'Não foi possível concluir. Tente de novo em instantes.' });
  }
}

/* Gatilho de 1 em 1 minuto: confirma o que foi pago e libera o que venceu. */
function expirar() {
  comTrava_(function () {
    gerarCodigos_();
    pendentes_().forEach(function (ev) {
      try { verificar_(ev, new Date()); } catch (err) { console.error(ev.id + ': ' + err); }
    });
  });
}

/* Rodar uma vez, pelo editor, para criar o gatilho. */
function instalar() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('expirar').timeBased().everyMinutes(1).create();
  criarPlanilha_();
}

/* Cupons: uma linha por cupom na planilha. Preencher Produto, Desconto, Validade e o dono
   (e-mail, CPF ou CNPJ); o código (SIGLA-8 caracteres) aparece sozinho em até 1 minuto.
   Colunas G a I são do sistema. */
var COL = { CODIGO: 0, PRODUTO: 1, DESCONTO: 2, VALIDADE: 3, EMAIL: 4, DOC: 5, OBS: 6, USADO_EM: 7, USADO_POR: 8, EVENTO: 9 };

/* Planilha antiga tinha uma só coluna de dono: abre a coluna de CPF/CNPJ sem perder as linhas. */
function separarDono_(aba) {
  if (aba.getRange(1, COL.DOC + 1).getDisplayValue() === 'CPF/CNPJ do dono') return;
  aba.insertColumnAfter(COL.EMAIL + 1);
  aba.getRange(1, COL.EMAIL + 1).setValue('E-mail do dono');
  aba.getRange(1, COL.DOC + 1).setValue('CPF/CNPJ do dono');
  aba.getRange('F:F').setNumberFormat('@');
}

function criarPlanilha_() {
  var id = prop_('CUPONS_ID');
  var p = id ? SpreadsheetApp.openById(id) : SpreadsheetApp.create('Cupons de desconto (reserva do site)');
  if (!id) PropertiesService.getScriptProperties().setProperty('CUPONS_ID', p.getId());
  var aba = p.getSheets()[0];
  if (id) separarDono_(aba);
  aba.getRange(1, 1, 1, 10).setValues([['Código', 'Produto', 'Desconto (ex.: 20% ou 100)', 'Válido até (dd/mm/aaaa)', 'E-mail do dono', 'CPF/CNPJ do dono',
    'Observação', 'Usado em', 'Usado por', 'Reserva']]);
  aba.getRange('C:F').setNumberFormat('@'); // texto puro: não perde zeros do CPF
  aba.getRange('B2:B500').setDataValidation(SpreadsheetApp.newDataValidation()
    .requireValueInList(Object.keys(CONFIG.SIGLAS), true).setAllowInvalid(false).build());
  aba.setFrozenRows(1);
}

function aba_() {
  var id = prop_('CUPONS_ID');
  if (!id) return null;
  var aba = SpreadsheetApp.openById(id).getSheets()[0];
  separarDono_(aba); // sempre chamado dentro da trava
  return aba;
}

function gerarCodigos_() {
  var aba = aba_();
  if (!aba) return;
  aba.getDataRange().getDisplayValues().forEach(function (l, i) {
    var sigla = CONFIG.SIGLAS[l[COL.PRODUTO]];
    if (i && !l[COL.CODIGO] && sigla && l[COL.DESCONTO] && l[COL.VALIDADE] && (l[COL.EMAIL] || l[COL.DOC]))
      aba.getRange(i + 1, COL.CODIGO + 1).setValue(sigla + '-' + Utilities.getUuid().replace(/-/g, '').slice(0, 8).toUpperCase());
  });
}

function acharCupom_(codigo) {
  var aba = aba_(), alvo = String(codigo || '').trim().toUpperCase();
  if (!aba || !alvo) return null;
  var linhas = aba.getDataRange().getDisplayValues();
  for (var i = 1; i < linhas.length; i++)
    if (linhas[i][COL.CODIGO].trim().toUpperCase() === alvo) return { aba: aba, linha: i + 1, c: linhas[i] };
  return null;
}

/* E-mail em minúsculas; CPF/CNPJ sem pontuação (o CNPJ novo pode ter letras). */
function identificacao_(v) {
  var t = String(v || '').trim();
  if (t.indexOf('@') >= 0) return t.toLowerCase();
  t = t.replace(/[.\-\/\s]/g, '').toUpperCase();
  return /^(\d{11}|[0-9A-Z]{12}\d{2})$/.test(t) ? t : '';
}

/* Devolve o valor com desconto, ou o motivo da recusa. */
function avaliarCupom_(codigo, quem, agora) {
  var a = acharCupom_(codigo), invalido = { ok: false, erro: 'Cupom inválido.' };
  // vale se o e-mail OU o CPF/CNPJ informado bater com o da linha
  var informados = [].concat(quem).map(identificacao_).filter(Boolean);
  // mesma resposta para código errado ou dono errado: não revela qual dos dois falhou
  var donos = a ? [a.c[COL.EMAIL], a.c[COL.DOC]].map(identificacao_).filter(Boolean) : [];
  if (!informados.some(function (x) { return donos.indexOf(x) >= 0; }))
    return { ok: false, erro: 'Cupom ou identificação não conferem.' };
  var produto = a.c[COL.PRODUTO];
  if (produto !== CONFIG.PRODUTO || a.c[COL.CODIGO].toUpperCase().indexOf(CONFIG.SIGLAS[produto] + '-') !== 0)
    return { ok: false, erro: 'Este cupom não vale para este serviço.' };
  if (a.c[COL.USADO_EM]) return { ok: false, erro: 'Este cupom já foi usado.' };
  if (a.c[COL.EVENTO] && reservaExiste_(a.c[COL.EVENTO]))
    return { ok: false, erro: 'Este cupom está em uma reserva aguardando pagamento.' };
  var data = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(a.c[COL.VALIDADE].trim());
  if (!data) return invalido; // sem validade legível o cupom não vale
  var fimDoDia = new Date(data[3] + '-' + ('0' + data[2]).slice(-2) + '-' + ('0' + data[1]).slice(-2) + 'T23:59:59-03:00');
  if (!(agora <= fimDoDia)) return { ok: false, erro: 'Este cupom venceu.' };
  var t = a.c[COL.DESCONTO].replace(/R\$|\s/g, ''), pct = /%$/.test(t);
  var n = Number(t.replace('%', '').replace(/\./g, '').replace(',', '.'));
  if (!(n > 0) || (pct && n > 100)) return invalido;
  var valor = CONFIG.VALOR_CENTAVOS - Math.round(pct ? CONFIG.VALOR_CENTAVOS * n / 100 : n * 100);
  if (valor < 50) valor = 0; // a Stripe não cobra menos de R$ 0,50
  return { ok: true, valor: valor, cupom: a };
}

function consultarCupom_(codigo, quem, agora) {
  var r = avaliarCupom_(codigo, quem, agora);
  return r.ok ? { ok: true, valor: r.valor } : r;
}

function reservaExiste_(id) {
  try { return Calendar.Events.get(CONFIG.AGENDA, id).status !== 'cancelled'; }
  catch (err) { if (/404|not found/i.test(String(err))) return false; throw err; }
}

function marcar_(a, coluna, texto) {
  // apóstrofo: o texto digitado pela pessoa nunca vira fórmula
  a.aba.getRange(a.linha, coluna + 1).setValue(texto ? "'" + texto : '');
}

function horariosLivres_(agora) {
  var min = agora.getTime() + CONFIG.ANTECEDENCIA_H * 3600000, lista = [];
  var local = new Date(agora.getTime() - 3 * 3600000); // Brasília, sem horário de verão
  // segunda-feira da semana atual; no sábado e no domingo já conta a que vai começar
  var ref = new Date(Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate() + 2));
  var base = ref.getTime() - ((ref.getUTCDay() + 6) % 7) * 86400000;
  for (var i = 0; i < (CONFIG.SEMANAS_A_FRENTE + 1) * 7 + 2; i++) {
    var dia = new Date(Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate() + i));
    var iso = dia.toISOString().slice(0, 10);
    var semana = Math.floor((dia.getTime() - base) / (7 * 86400000));
    if (semana < 0 || semana > CONFIG.SEMANAS_A_FRENTE) continue;
    if (CONFIG.DIAS.indexOf(dia.getUTCDay()) < 0 || CONFIG.BLOQUEADOS.indexOf(iso.slice(5)) >= 0) continue;
    CONFIG.HORARIOS.forEach(function (h) {
      var ini = new Date(iso + 'T' + h + ':00-03:00');
      if (ini.getTime() >= min && semana >= (CONFIG.SEMANA_MINIMA[h] || 0)) lista.push(ini);
    });
  }
  if (!lista.length) return [];
  var ocupado = Calendar.Freebusy.query({
    timeMin: lista[0].toISOString(), timeMax: fim_(lista[lista.length - 1]).toISOString(),
    items: [{ id: CONFIG.AGENDA }]
  }).calendars[CONFIG.AGENDA].busy || [];
  var livres = lista.filter(function (ini) {
    return !ocupado.some(function (o) { return ini < new Date(o.end) && fim_(ini) > new Date(o.start); });
  }).map(function (ini) { return ini.toISOString(); });
  return esconderSorteado_(livres, agora);
}

// com os três livres e a menos de 72h, o sorteado sai da lista; se um já está ocupado, não esconde outro
function esconderSorteado_(livres, agora) {
  var escondidos = {};
  livres.forEach(function (iso) {
    var dia = iso.slice(0, 10); // 17h a 19h de Brasília caem no mesmo dia em UTC
    var trio = CONFIG.SORTEIO.map(function (h) { return new Date(dia + 'T' + h + ':00-03:00').toISOString(); });
    if (!trio.every(function (t) { return livres.indexOf(t) >= 0; })) return;
    var sorteado = trio[sorteio_(dia, trio.length)];
    if (new Date(sorteado).getTime() < agora.getTime() + CONFIG.SORTEIO_H * 3600000) escondidos[sorteado] = true;
  });
  return livres.filter(function (iso) { return !escondidos[iso]; });
}
// sempre o mesmo resultado para o mesmo dia: atualizar a página não muda o horário escondido
function sorteio_(texto, n) {
  var x = 0;
  for (var i = 0; i < texto.length; i++) x = (x * 31 + texto.charCodeAt(i)) % 9973;
  return x % n;
}

function reservar_(d, agora) {
  var nome = String(d.nome || '').trim().slice(0, 80);
  var email = String(d.email || '').trim().toLowerCase();
  if (!nome || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return { ok: false, erro: 'Informe nome e e-mail válidos.' };
  if (d.metodo !== 'pix' && d.metodo !== 'card') return { ok: false, erro: 'Escolha Pix ou cartão.' };

  var abertas = pendentes_();
  abertas.forEach(function (ev) { if (vencida_(ev, agora)) verificar_(ev, agora); });
  abertas = pendentes_();
  if (abertas.some(function (ev) { return ev.extendedProperties.private.email === email; }))
    return { ok: false, erro: 'Você já tem uma reserva aguardando pagamento. Aguarde o prazo acabar para escolher outra.' };
  if (abertas.length >= CONFIG.MAX_PENDENTES) return { ok: false, erro: 'Muitas reservas em andamento. Tente em alguns minutos.' };
  if (horariosLivres_(agora).indexOf(d.inicio) < 0) return { ok: false, erro: 'Esse horário acabou de ser ocupado. Escolha outro.' };

  var valor = CONFIG.VALOR_CENTAVOS, cupom = null;
  if (String(d.cupom || '').trim()) {
    var c = avaliarCupom_(d.cupom, [d.donoEmail, d.donoDoc, d.dono], agora);
    if (!c.ok) return c;
    valor = c.valor; cupom = c.cupom;
  }

  var ini = new Date(d.inicio), expira = new Date(agora.getTime() + CONFIG.PRAZO_MIN * 60000);
  var props = { estado: 'pendente', expira: expira.toISOString(), email: email, nome: nome, valor: String(valor) };
  if (cupom) props.cupom = cupom.c[COL.CODIGO];
  if (CONFIG.ORIGENS.hasOwnProperty(d.origem)) props.origem = CONFIG.ORIGENS[d.origem];
  var ev = Calendar.Events.insert({
    summary: 'Aguardando pagamento: ' + nome,
    start: { dateTime: ini.toISOString() }, end: { dateTime: fim_(ini).toISOString() },
    extendedProperties: { private: props }
  }, CONFIG.AGENDA);

  var pi;
  try {
    if (cupom) marcar_(cupom, COL.EVENTO, ev.id);
    if (!valor) {
      confirmar_(ev, null);
      return { ok: true, id: ev.id, gratis: true };
    }
    var dados = { amount: String(valor), currency: 'brl', 'allowed_payment_method_types[0]': d.metodo,
      description: 'Sessão de 50 minutos', receipt_email: email, 'metadata[evento]': ev.id };
    if (d.metodo === 'pix') dados['payment_method_options[pix][expires_after_seconds]'] = String(CONFIG.PRAZO_MIN * 60);
    pi = stripe_('post', 'payment_intents', dados);
    props.pi = pi.id;
    Calendar.Events.patch({ extendedProperties: { private: props } }, CONFIG.AGENDA, ev.id);
  } catch (err) {
    Calendar.Events.remove(CONFIG.AGENDA, ev.id);
    throw err;
  }
  return { ok: true, id: ev.id, segredo: pi.client_secret, expira: props.expira, valor: valor };
}

function status_(id, agora) {
  var ev;
  try { ev = Calendar.Events.get(CONFIG.AGENDA, String(id)); } catch (err) { return { ok: true, estado: 'liberado' }; }
  var p = ev.extendedProperties && ev.extendedProperties.private;
  if (!p || ev.status === 'cancelled') return { ok: true, estado: 'liberado' };
  if (p.estado === 'pago') return { ok: true, estado: 'pago' };
  return { ok: true, estado: verificar_(ev, agora) };
}

/* Só o que a Stripe responde vale como pagamento; o navegador nunca é a fonte. */
function verificar_(ev, agora) {
  var p = ev.extendedProperties.private;
  if (!p.pi) return vencida_(ev, agora) ? liberar_(ev) : 'pendente';
  var pi = stripe_('get', 'payment_intents/' + p.pi);
  if (pi.status === 'succeeded') return confirmar_(ev, pi);
  if (pi.status === 'canceled') return liberar_(ev);
  if (pi.status === 'processing' || !vencida_(ev, agora)) return 'pendente';
  stripe_('post', 'payment_intents/' + p.pi + '/cancel'); // se falhar (pagou agora), o horário fica
  return liberar_(ev);
}

function confirmar_(ev, pi) {
  var p = ev.extendedProperties.private;
  var valor = p.valor === undefined ? CONFIG.VALOR_CENTAVOS : Number(p.valor);
  if (pi && pi.amount_received < valor) throw new Error('Valor recebido menor que o da sessão: ' + pi.id);
  var a = p.cupom ? acharCupom_(p.cupom) : null;
  if (a) {
    marcar_(a, COL.USADO_EM, new Date().toLocaleString('pt-BR'));
    marcar_(a, COL.USADO_POR, p.email);
  }
  p.estado = 'pago';
  Calendar.Events.patch({
    summary: 'Sessão de 50 minutos: ' + p.nome,
    description: (pi ? 'Pagamento confirmado pela Stripe (' + pi.id + ').' : 'Sem cobrança.') + (p.cupom ? ' Cupom: ' + p.cupom : '') + (p.origem ? ' Veio de: ' + p.origem : ''),
    attendees: [{ email: p.email }],
    conferenceData: { createRequest: { requestId: ev.id, conferenceSolutionKey: { type: 'hangoutsMeet' } } },
    extendedProperties: { private: p }
  }, CONFIG.AGENDA, ev.id, { conferenceDataVersion: 1, sendUpdates: 'all' });
  return 'pago';
}

function liberar_(ev) { Calendar.Events.remove(CONFIG.AGENDA, ev.id); return 'liberado'; }
function vencida_(ev, agora) { return agora >= new Date(ev.extendedProperties.private.expira); }
function fim_(ini) { return new Date(ini.getTime() + CONFIG.DURACAO_MIN * 60000); }
function pendentes_() {
  return Calendar.Events.list(CONFIG.AGENDA, { privateExtendedProperty: 'estado=pendente', singleEvents: true, maxResults: 50 }).items || [];
}
function stripe_(metodo, caminho, dados) {
  var r = UrlFetchApp.fetch('https://api.stripe.com/v1/' + caminho, {
    method: metodo, payload: dados, muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + prop_('STRIPE_SECRET') }
  });
  var corpo = JSON.parse(r.getContentText());
  if (r.getResponseCode() >= 300) throw new Error('Stripe: ' + (corpo.error && corpo.error.message));
  return corpo;
}
function prop_(n) { return PropertiesService.getScriptProperties().getProperty(n); }
function comTrava_(f) {
  var trava = LockService.getScriptLock();
  trava.waitLock(20000);
  try { return f(); } finally { trava.releaseLock(); }
}
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
