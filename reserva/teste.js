// Simulação sem rede: jsc reserva/teste.js (a partir da raiz do repositório)
var eventos = {}, intents = {}, seq = 0, ocupados = [];
var console = { error: function () {}, log: print };
var Calendar = {
  Freebusy: { query: function () {
    var b = ocupados.concat(Object.keys(eventos).map(function (k) { return { start: eventos[k].start.dateTime, end: eventos[k].end.dateTime }; }));
    return { calendars: { primary: { busy: b } } }; } },
  Events: {
    insert: function (e) { e = JSON.parse(JSON.stringify(e)); e.id = 'ev' + (++seq); eventos[e.id] = e; return e; },
    patch: function (m, c, id) { for (var k in m) eventos[id][k] = JSON.parse(JSON.stringify(m[k])); return eventos[id]; },
    remove: function (c, id) { delete eventos[id]; },
    get: function (c, id) { if (!eventos[id]) throw new Error('404'); return JSON.parse(JSON.stringify(eventos[id])); },
    list: function () { return { items: Object.keys(eventos).map(function (k) { return JSON.parse(JSON.stringify(eventos[k])); })
      .filter(function (e) { return e.extendedProperties.private.estado === 'pendente'; }) }; }
  }
};
var falharStripe = false;
var UrlFetchApp = { fetch: function (url, o) {
  var c = url.split('/v1/')[1].split('/'), code = 200, body;
  if (falharStripe) { code = 500; body = { error: { message: 'fora do ar' } }; }
  else if (c.length === 1) { var id = 'pi' + (++seq); intents[id] = { id: id, client_secret: id + '_s', status: 'requires_payment_method', dados: o.payload }; body = intents[id]; }
  else if (c[2] === 'cancel') { if (intents[c[1]].status === 'succeeded') { code = 400; body = { error: { message: 'já pago' } }; } else { intents[c[1]].status = 'canceled'; body = intents[c[1]]; } }
  else body = intents[c[1]];
  return { getResponseCode: function () { return code; }, getContentText: function () { return JSON.stringify(body); } };
} };
var LockService = { getScriptLock: function () { return { waitLock: function () {}, releaseLock: function () {} }; } };
var PropertiesService = { getScriptProperties: function () { return { getProperty: function () { return 'x'; } }; } };
var cupons = [['Código','Produto','Desconto','Validade','Dono','Obs','Usado em','Usado por','Reserva']];
var folha = {
  getDataRange: function () { return { getDisplayValues: function () { return cupons.map(function (l) { return l.slice(); }); } }; },
  getRange: function (l, c) { return { setValue: function (v) { cupons[l - 1][c - 1] = String(v).replace(/^'/, ''); },
    getDisplayValue: function () { return cupons[l - 1][c - 1]; }, setNumberFormat: function () {} }; },
  insertColumnAfter: function (c) { cupons.forEach(function (x) { x.splice(c, 0, ''); }); }
};
var SpreadsheetApp = { openById: function () { return { getSheets: function () { return [folha]; } }; } };
var Utilities = { getUuid: function () { return 'abcd1234-0000-0000-0000-000000000000'; } };
load('reserva/apps-script/Codigo.gs');

var falhas = 0;
function ok(cond, nome) { print((cond ? 'ok    ' : 'FALHOU ') + nome); if (!cond) falhas++; }
var agora = new Date('2026-12-28T15:00:00-03:00'), depois = new Date(agora.getTime() + 11 * 60000);
var livres = horariosLivres_(agora);
ok(livres.length > 0 && !livres.some(function (h) { return /-12-31T|2027-01-01T/.test(h); }), 'não oferece feriados');
ok(livres.indexOf('2026-12-28T20:00:00.000Z') < 0, 'respeita a antecedência mínima');
var diaria = function (l, d) { return l.filter(function (h) { return h.indexOf(d) === 0; }).length; };
ok(diaria(livres, '2026-12-29') === 0 && livres[0].indexOf('2026-12-30') === 0, 'nada nas próximas 48h');
ok(diaria(livres, '2026-12-30') === 2, 'de 48h a 72h, só 2 de 17h, 18h e 19h');
ok(horariosLivres_(agora).join() === livres.join(), 'o sorteio não muda ao recarregar');
ok(['20', '21', '22'].every(function (u) { return livres.indexOf('2027-01-04T' + u + ':00:00.000Z') >= 0; }), 'depois de 72h, os três');
ocupados = [{ start: livres[0], end: new Date(new Date(livres[0]).getTime() + 3000000).toISOString() }];
ok(diaria(horariosLivres_(agora), '2026-12-30') === 2, 'com um já ocupado, os outros dois ficam disponíveis');
ocupados = [];
var tem = function (l, x) { return l.indexOf(x) >= 0; };
ok(livres[livres.length - 1].indexOf('2027-01-29') === 0 && diaria(livres, '2027-01-25') === 6 && diaria(livres, '2027-01-29') === 6, 'quarta semana inteira, com seis horários');
ok(!tem(livres, '2027-01-08T11:00:00.000Z') && tem(livres, '2027-01-11T11:00:00.000Z'), '8h a partir da segunda semana à frente');
ok(!tem(livres, '2027-01-15T15:00:00.000Z') && tem(livres, '2027-01-18T15:00:00.000Z'), '12h a partir da terceira semana');
ok(!tem(livres, '2027-01-22T23:00:00.000Z') && tem(livres, '2027-01-25T23:00:00.000Z'), '20h só na quarta semana');
var ultimo = function (quando) { var l = horariosLivres_(new Date(quando)); return l[l.length - 1].slice(0, 10); };
ok(ultimo('2027-01-08T23:00:00-03:00') === '2027-02-05', 'até sexta vale a mesma semana');
ok(ultimo('2027-01-09T09:00:00-03:00') === '2027-02-12' && ultimo('2027-01-10T23:00:00-03:00') === '2027-02-12', 'no sábado abre a semana nova inteira');
function pedir(i, email, metodo) { return reservar_({ inicio: livres[i], nome: 'Teste', email: email, metodo: metodo || 'pix' }, agora); }

var a = pedir(0, 'a@ex.com');
ok(a.ok && Object.keys(eventos).length === 1, 'reserva bloqueia o horário');
ok(intents[eventos[a.id].extendedProperties.private.pi].dados['payment_method_options[pix][expires_after_seconds]'] === '600', 'Pix vence em 10 min');
ok(!pedir(0, 'b@ex.com').ok, 'mesmo horário não é vendido duas vezes');
ok(!pedir(1, 'a@ex.com').ok, 'um pendente por e-mail');
ok(status_(a.id, agora).estado === 'pendente', 'sem pagamento segue pendente');
ok(status_(a.id, depois).estado === 'liberado' && !eventos[a.id], 'vencido é liberado');
ok(horariosLivres_(agora).indexOf(livres[0]) >= 0, 'horário volta a ficar livre');

var c = pedir(0, 'c@ex.com', 'card');
intents[eventos[c.id].extendedProperties.private.pi].status = 'succeeded';
intents[eventos[c.id].extendedProperties.private.pi].amount_received = 44500;
ok(status_(c.id, depois).estado === 'pago' && eventos[c.id].attendees.length === 1, 'pago no último instante é confirmado');
expirar();
ok(eventos[c.id] !== undefined, 'pago nunca é liberado');

var d = pedir(1, 'd@ex.com');
falharStripe = true; expirar(); falharStripe = false;
ok(eventos[d.id] !== undefined, 'Stripe fora do ar não apaga reserva');
falharStripe = true; var n = Object.keys(eventos).length;
try { pedir(2, 'e@ex.com'); } catch (x) {}
falharStripe = false;
ok(Object.keys(eventos).length === n, 'erro ao criar cobrança não deixa horário preso');
pedir(2, 'e@ex.com'); pedir(3, 'f@ex.com');
ok(!pedir(4, 'g@ex.com').ok, 'limite de reservas pendentes');
// cupons
eventos = {}; ocupados = [];
function linha(cod, desc, val, para) { var dono = para === undefined ? 'dono@ex.com' : para, mail = dono.indexOf('@') >= 0; separarDono_(folha); cupons.push([cod ? 'MEN-' + cod : '', 'Mentoria', desc, val, mail ? dono : '', mail ? '' : dono, '', '', '', '']); return cupons[cupons.length - 1]; }
var vinte = linha('VINTE', '20%', '31/01/2027'), cem = linha('TUDO', '100%', '31/01/2027');
linha('VELHO', '20%', '27/12/2026'); linha('SEMDATA', '20%', ''); linha('HOJE', 'R$ 100,00', '28/12/2026'); linha('DELA', '10%', '31/01/2027', 'ana@ex.com');
var novo = linha('', '10%', '31/01/2027'); expirar();
ok(novo[0] === 'MEN-ABCD1234', 'código é gerado sozinho');
function comCupom(i, email, cupom, quando) { return reservar_({ inicio: livres[i], nome: 'Teste', email: email, metodo: 'pix', cupom: cupom, dono: 'dono@ex.com' }, quando || agora); }
ok(consultarCupom_('men-vinte', 'dono@ex.com', agora).valor === 35600, '20% de desconto, sem diferenciar maiúsculas');
ok(consultarCupom_('MEN-HOJE', 'dono@ex.com', agora).valor === 34500, 'desconto em reais, vale no último dia');
ok(!consultarCupom_('MEN-VELHO', 'dono@ex.com', agora).ok, 'vencido é recusado');
ok(!consultarCupom_('MEN-SEMDATA', 'dono@ex.com', agora).ok, 'sem validade é recusado');
ok(!consultarCupom_('MEN-NADA', 'dono@ex.com', agora).ok, 'inexistente é recusado');
ok(!comCupom(0, 'b@ex.com', 'MEN-DELA').ok && Object.keys(eventos).length === 0, 'cupom de outro dono não reserva');
ok(consultarCupom_('MEN-DELA', ' Ana@Ex.com ', agora).ok, 'dono por e-mail');
linha('CPF', '10%', '31/01/2027', '012.345.678-90'); linha('CNPJ', '10%', '31/01/2027', '12.ABC.345/0001-90'); linha('SEMDONO', '10%', '31/01/2027', '');
ok(consultarCupom_('MEN-CPF', '01234567890', agora).ok, 'dono por CPF, com ou sem pontuação');
ok(consultarCupom_('MEN-CNPJ', '12abc345000190', agora).ok, 'dono por CNPJ, inclusive com letras');
ok(!consultarCupom_('MEN-CPF', '11111111111', agora).ok && !consultarCupom_('MEN-CPF', '', agora).ok, 'CPF errado ou vazio é recusado');
ok(!consultarCupom_('MEN-SEMDONO', '', agora).ok, 'cupom sem dono não vale');
var ambos = linha('AMBOS', '10%', '31/01/2027', 'bia@ex.com'); ambos[5] = '012.345.678-90';
ok(consultarCupom_('MEN-AMBOS', ['bia@ex.com', ''], agora).ok && consultarCupom_('MEN-AMBOS', ['', '01234567890'], agora).ok, 'basta o e-mail ou o CPF');
ok(consultarCupom_('MEN-AMBOS', ['errado@ex.com', '01234567890'], agora).ok, 'um certo é suficiente');
ok(!consultarCupom_('MEN-AMBOS', ['errado@ex.com', '11111111111'], agora).ok, 'os dois errados são recusados');
var h = comCupom(0, 'h@ex.com', 'MEN-VINTE');
ok(h.ok && intents[eventos[h.id].extendedProperties.private.pi].dados.amount === '35600', 'cobra o valor com desconto');
ok(!comCupom(1, 'i@ex.com', 'MEN-VINTE').ok, 'cupom preso não serve para outra pessoa');
status_(h.id, depois);
ok(consultarCupom_('MEN-VINTE', 'dono@ex.com', depois).ok, 'sem pagamento, o cupom volta a valer');
var k = comCupom(1, 'k@ex.com', 'MEN-VINTE'), pik = intents[eventos[k.id].extendedProperties.private.pi];
pik.status = 'succeeded'; pik.amount_received = 35600;
ok(status_(k.id, agora).estado === 'pago' && vinte[7] !== '' && vinte[8] === 'k@ex.com', 'pago baixa o cupom');
delete eventos[k.id];
ok(!consultarCupom_('MEN-VINTE', 'dono@ex.com', agora).ok, 'usado continua usado mesmo se o evento for apagado');
var z = comCupom(2, 'z@ex.com', 'MEN-TUDO');
ok(z.gratis && eventos[z.id].extendedProperties.private.estado === 'pago' && cem[7] !== '', '100% confirma sem cobrar');
ok(!comCupom(3, 'y@ex.com', 'MEN-TUDO').ok, 'cupom de 100% não serve duas vezes');
var outro = linha('TREINO', '10%', '31/01/2027'); outro[0] = 'TRE-TREINO'; outro[1] = 'Treinamento';
ok(!consultarCupom_('TRE-TREINO', 'dono@ex.com', agora).ok, 'cupom de outro produto é recusado');
var troca = linha('TROCA', '10%', '31/01/2027'); troca[0] = 'PAL-TROCA';
ok(!consultarCupom_('PAL-TROCA', 'dono@ex.com', agora).ok, 'sigla diferente do produto é recusada');
eventos = {}; ocupados = [];
var o = reservar_({ inicio: livres[5], nome: 'Teste', email: 'o@ex.com', metodo: 'pix', origem: 'missaocoop' }, agora);
var x = reservar_({ inicio: livres[6], nome: 'Teste', email: 'x@ex.com', metodo: 'pix', origem: 'constructor' }, agora);
ok(eventos[o.id].extendedProperties.private.origem === 'missaocoop.com.br', 'registra o site de origem');
ok(x.ok && !eventos[x.id].extendedProperties.private.origem, 'origem desconhecida é ignorada');
print(falhas ? falhas + ' falha(s)' : 'todos passaram');
