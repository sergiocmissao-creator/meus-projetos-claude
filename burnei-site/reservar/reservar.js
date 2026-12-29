(function () {
  var API = 'https://script.google.com/macros/s/AKfycbyl91CeaCQSFNslbFGfC8GrGxleBGKiq8WCzXdTkp0lydz__vYN6iOS531ZMEPDEeObPg/exec'; // app da web
  var $ = function (id) { return document.getElementById(id); };
  var dados, stripe, elements, reserva, relogio, consulta;
  function aviso(t) { $('aviso').textContent = t; }
  function chamar(corpo) { return fetch(API, corpo ? { method: 'POST', body: JSON.stringify(corpo) } : {}).then(function (r) { return r.json(); }); }
  function quando(iso) { return new Date(iso).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo', weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }); }
  function scriptStripe() {
    return new Promise(function (ok, erro) {
      var s = document.createElement('script'); s.src = 'https://js.stripe.com/v3/'; s.onload = ok; s.onerror = erro; document.head.appendChild(s);
    });
  }
  // agenda por semana: o <select> continua guardando o horário escolhido, mas fica escondido
  var semanas = [], semana = 0, agenda;
  var HORAS = ['08:00', '12:00', '17:00', '18:00', '19:00', '20:00'], SEMANAS = 4; // iguais a HORARIOS e SEMANAS_A_FRENTE do app
  function hoje() { return diaSP(new Date().toISOString()); }
  function diaSP(iso) { return new Date(new Date(iso).getTime() - 3 * 3600000).toISOString().slice(0, 10); } // Brasília, sem horário de verão
  function mais(dia, n) { return new Date(Date.parse(dia + 'T12:00:00Z') + n * 86400000).toISOString().slice(0, 10); }
  function segunda(dia) { return mais(dia, -((new Date(dia + 'T12:00:00Z').getUTCDay() + 6) % 7)); }
  function primeira() { return segunda(mais(hoje(), 2)); } // no fim de semana já é a semana seguinte
  function curto(dia) { return dia.slice(8) + '/' + dia.slice(5, 7); }
  function el(tag, classe, texto) { var e = document.createElement(tag); if (classe) e.className = classe; if (texto) e.textContent = texto; return e; }
  function botao(texto, classe, acao) { var b = el('button', classe, texto); b.type = 'button'; b.addEventListener('click', acao); return b; }
  function desenhar() {
    if (!agenda) {
      var lista = $('f-inicio').parentNode;
      lista.setAttribute('data-lista', '');
      agenda = el('div', 'agenda'); lista.parentNode.insertBefore(agenda, lista);
    }
    agenda.textContent = '';
    $('reserva').classList.toggle('sem-horario', !$('f-inicio').value);
    if (!semanas.length) return;
    var seg = semanas[semana], nav = el('div', 'agenda-nav');
    var antes = botao('‹', '', function () { semana--; desenhar(); }), depois = botao('›', '', function () { semana++; desenhar(); });
    antes.disabled = semana === 0; depois.disabled = semana === semanas.length - 1;
    antes.setAttribute('aria-label', 'Semana anterior'); depois.setAttribute('aria-label', 'Próxima semana');
    nav.appendChild(antes); nav.appendChild(el('strong', '', 'Semana de ' + curto(seg) + ' a ' + curto(mais(seg, 4)))); nav.appendChild(depois);
    var grade = el('div', 'agenda-grade');
    ['Seg', 'Ter', 'Qua', 'Qui', 'Sex'].forEach(function (nome, i) {
      var dia = mais(seg, i), coluna = el('div', 'agenda-dia');
      coluna.appendChild(el('strong', '', nome)); coluna.appendChild(el('span', '', curto(dia)));
      var aberto = dia >= hoje(); // fora disso a agenda ainda não abriu
      if (!aberto) coluna.appendChild(el('span', 'agenda-vazio', '–'));
      else HORAS.forEach(function (hora) {
        var h = new Date(dia + 'T' + hora + ':00-03:00').toISOString(), livre = dados.horarios.indexOf(h) >= 0;
        var b = botao(hora, 'agenda-hora ' + (livre ? 'livre' : 'ocupado'), function () { $('f-inicio').value = h; desenhar(); mostrarValor(); });
        b.disabled = !livre;
        b.setAttribute('aria-pressed', String($('f-inicio').value === h));
        b.setAttribute('aria-label', quando(h) + (livre ? ', disponível' : ', indisponível'));
        coluna.appendChild(b);
      });
      grade.appendChild(coluna);
    });
    agenda.appendChild(nav); agenda.appendChild(grade);
    var legenda = el('p', 'agenda-legenda');
    legenda.appendChild(el('span', 'livre', 'Disponível')); legenda.appendChild(el('span', 'ocupado', 'Indisponível'));
    agenda.appendChild(legenda);
    agenda.appendChild(el('p', 'agenda-nota', $('f-inicio').value ? 'Horário de Brasília.' : 'Horário de Brasília. Clique em um horário para continuar.'));
  }
  function listar() {
    if (!API) return aviso('A reserva online ainda não está ligada.');
    aviso('Carregando horários…');
    return chamar().then(function (r) {
      dados = r;
      $('f-inicio').innerHTML = '<option value="">Selecione</option>';
      r.horarios.forEach(function (h) { $('f-inicio').add(new Option(quando(h), h)); });
      semanas = [];
      for (var n = 0; n <= SEMANAS; n++) semanas.push(mais(primeira(), 7 * n));
      semana = Math.min(semana, Math.max(0, semanas.length - 1));
      desenhar(); mostrarValor();
      aviso(r.horarios.length ? '' : 'Não há horários livres no momento.');
    }).catch(function () { aviso('Não foi possível carregar os horários.'); });
  }
  // o valor só aparece depois que a pessoa escolhe o horário
  var comCupom = null; // valor com desconto, conferido pelo servidor
  function reais(c) { return (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }); }
  function mostrarValor() {
    var gratis = comCupom === 0;
    $('metodos').hidden = gratis;
    $('reserva').querySelector('[type=submit]').textContent = gratis ? 'Reservar' : 'Reservar e pagar';
    $('valor').textContent = !$('f-inicio').value ? '' : 'Sessão de 50 minutos, ' + quando($('f-inicio').value) + ': ' +
      (comCupom === null ? reais(dados.valor) : reais(comCupom) + ' (com cupom; sem cupom, ' + reais(dados.valor) + ')') + '.' +
      (gratis ? '' : ' O horário fica reservado por ' + dados.prazoMin + ' minutos enquanto você paga.');
  }
  $('f-inicio').addEventListener('change', mostrarValor);
  ['f-cupom', 'f-cupom-email', 'f-cupom-doc'].forEach(function (i) {
    $(i).addEventListener('input', function () { comCupom = null; $('cupom-aviso').textContent = ''; if (dados) mostrarValor(); });
  });
  $('aplicar-cupom').addEventListener('click', function () {
    var codigo = $('f-cupom').value.trim(), email = $('f-cupom-email').value.trim(), doc = $('f-cupom-doc').value.trim();
    if (!dados) return;
    if (!codigo || !(email || doc)) { $('cupom-aviso').textContent = 'Informe o código e o e-mail ou o CPF/CNPJ do cupom.'; return; }
    $('cupom-aviso').textContent = 'Conferindo o cupom…';
    chamar({ acao: 'cupom', cupom: codigo, donoEmail: email, donoDoc: doc }).then(function (r) {
      comCupom = r.ok ? r.valor : null;
      $('cupom-aviso').textContent = r.ok ? 'Cupom aplicado.' + ($('f-inicio').value ? '' : ' Escolha o horário para ver o valor.') : r.erro;
      mostrarValor();
    }).catch(function () { $('cupom-aviso').textContent = 'Não foi possível conferir o cupom.'; });
  });
  $('reserva').addEventListener('submit', function (e) {
    e.preventDefault();
    var botao = this.querySelector('[type=submit]'); botao.disabled = true; aviso('Reservando…');
    chamar({ acao: 'reservar', inicio: $('f-inicio').value, nome: $('f-nome').value, email: $('f-email').value,
      origem: $('reserva').dataset.origem || new URLSearchParams(location.search).get('origem'), cupom: $('f-cupom').value, donoEmail: $('f-cupom-email').value, donoDoc: $('f-cupom-doc').value, metodo: this.querySelector('[name=metodo]:checked').value }).then(function (r) {
      if (!r.ok) { botao.disabled = false; aviso(r.erro); return listar().then(function () { aviso(r.erro); }); }
      if (r.gratis) return fim('Reserva confirmada. O convite com o link do Meet vai para o seu e-mail.');
      reserva = r;
      return scriptStripe().then(function () {
        stripe = Stripe(dados.chave);
        elements = stripe.elements({ clientSecret: r.segredo, locale: 'pt-BR' });
        elements.create('payment', { defaultValues: { billingDetails: { name: $('f-nome').value, email: $('f-email').value } } }).mount('#pagamento');
        $('reserva').hidden = true; $('pagar').hidden = false; aviso('');
        acompanhar(r.id, r.expira);
      });
    }).catch(function () { botao.disabled = false; aviso('Algo deu errado. Tente de novo.'); });
  });
  $('pagar-botao').addEventListener('click', function () {
    aviso('Processando…');
    stripe.confirmPayment({ elements: elements, redirect: 'if_required',
      confirmParams: { return_url: location.origin + location.pathname + '?id=' + encodeURIComponent(reserva.id) } })
      .then(function (r) { aviso(r.error ? r.error.message : 'Conferindo o pagamento…'); conferir(reserva.id); });
  });
  function fim(t) { clearInterval(relogio); clearInterval(consulta); $('pagar').hidden = true; $('reserva').hidden = true; $('prazo').textContent = ''; aviso(t); }
  function conferir(id) {
    chamar({ acao: 'status', id: id }).then(function (r) {
      if (r.estado === 'pago') fim('Pagamento confirmado. O horário é seu; o convite com o link do Meet vai para o seu e-mail.');
      if (r.estado === 'liberado') fim('O prazo acabou sem pagamento e o horário foi liberado. Recarregue a página para escolher de novo.');
    });
  }
  function acompanhar(id, expira) {
    consulta = setInterval(function () { conferir(id); }, 8000);
    if (expira) relogio = setInterval(function () {
      var s = Math.max(0, Math.round((new Date(expira) - Date.now()) / 1000));
      $('prazo').textContent = 'Tempo para pagar: ' + Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2);
    }, 1000);
  }
  var volta = new URLSearchParams(location.search).get('id');
  if (volta && API) { $('reserva').hidden = true; aviso('Conferindo o pagamento…'); conferir(volta); acompanhar(volta); } else listar();
})();
