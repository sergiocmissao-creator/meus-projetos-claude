/* Reserva paga (Pix ou cartão) para a sessão de 50 minutos.
   Roda como app da web do Apps Script na conta dona da agenda.
   Segredos ficam em Propriedades do script: STRIPE_SECRET e STRIPE_PUBLICAVEL. */
var CONFIG = {
  VALOR_CENTAVOS: 44500,
  PRAZO_MIN: 10,
  DURACAO_MIN: 50,
  DIAS: [1, 2, 3, 4, 5],                  // segunda a sexta (conferir)
  HORARIOS: ['17:00', '18:00', '19:00'],  // horário de Brasília (conferir)
  BLOQUEADOS: ['12-24', '12-25', '12-31', '01-01'],
  ANTECEDENCIA_H: 24,
  JANELA_DIAS: 21,
  MAX_PENDENTES: 3,                       // limita quem tentar travar a agenda sem pagar
  AGENDA: 'primary',
  SITE: 'https://sergiomissao.com.br/reservar/'
};

function doGet() {
  return json_({ ok: true, horarios: horariosLivres_(new Date()), prazoMin: CONFIG.PRAZO_MIN,
    valor: CONFIG.VALOR_CENTAVOS, chave: prop_('STRIPE_PUBLICAVEL') });
}

function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents);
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
    pendentes_().forEach(function (ev) {
      try { verificar_(ev, new Date()); } catch (err) { console.error(ev.id + ': ' + err); }
    });
  });
}

/* Rodar uma vez, pelo editor, para criar o gatilho. */
function instalar() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('expirar').timeBased().everyMinutes(1).create();
}

function horariosLivres_(agora) {
  var min = agora.getTime() + CONFIG.ANTECEDENCIA_H * 3600000, lista = [];
  var local = new Date(agora.getTime() - 3 * 3600000); // Brasília, sem horário de verão
  for (var i = 0; i <= CONFIG.JANELA_DIAS; i++) {
    var dia = new Date(Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate() + i));
    var iso = dia.toISOString().slice(0, 10);
    if (CONFIG.DIAS.indexOf(dia.getUTCDay()) < 0 || CONFIG.BLOQUEADOS.indexOf(iso.slice(5)) >= 0) continue;
    CONFIG.HORARIOS.forEach(function (h) {
      var ini = new Date(iso + 'T' + h + ':00-03:00');
      if (ini.getTime() >= min) lista.push(ini);
    });
  }
  if (!lista.length) return [];
  var ocupado = Calendar.Freebusy.query({
    timeMin: lista[0].toISOString(), timeMax: fim_(lista[lista.length - 1]).toISOString(),
    items: [{ id: CONFIG.AGENDA }]
  }).calendars[CONFIG.AGENDA].busy || [];
  return lista.filter(function (ini) {
    return !ocupado.some(function (o) { return ini < new Date(o.end) && fim_(ini) > new Date(o.start); });
  }).map(function (ini) { return ini.toISOString(); });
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

  var ini = new Date(d.inicio), expira = new Date(agora.getTime() + CONFIG.PRAZO_MIN * 60000);
  var props = { estado: 'pendente', expira: expira.toISOString(), email: email, nome: nome };
  var ev = Calendar.Events.insert({
    summary: 'Aguardando pagamento: ' + nome,
    start: { dateTime: ini.toISOString() }, end: { dateTime: fim_(ini).toISOString() },
    extendedProperties: { private: props }
  }, CONFIG.AGENDA);

  var pi;
  try {
    var dados = { amount: CONFIG.VALOR_CENTAVOS, currency: 'brl', 'payment_method_types[0]': d.metodo,
      description: 'Sessão de 50 minutos', receipt_email: email, 'metadata[evento]': ev.id };
    if (d.metodo === 'pix') dados['payment_method_options[pix][expires_after_seconds]'] = CONFIG.PRAZO_MIN * 60;
    pi = stripe_('post', 'payment_intents', dados);
    props.pi = pi.id;
    Calendar.Events.patch({ extendedProperties: { private: props } }, CONFIG.AGENDA, ev.id);
  } catch (err) {
    Calendar.Events.remove(CONFIG.AGENDA, ev.id);
    throw err;
  }
  return { ok: true, id: ev.id, segredo: pi.client_secret, expira: props.expira };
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
  if (pi.amount_received < CONFIG.VALOR_CENTAVOS) throw new Error('Valor recebido menor que o da sessão: ' + pi.id);
  var p = ev.extendedProperties.private;
  p.estado = 'pago';
  Calendar.Events.patch({
    summary: 'Sessão de 50 minutos: ' + p.nome,
    description: 'Pagamento confirmado pela Stripe (' + pi.id + ').',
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
