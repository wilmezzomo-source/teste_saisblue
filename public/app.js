let contacts = [],
  trashContacts = [],
  stages = [],
  view = "pipeline",
  query = "",
  simulate = false,
  currentUser = null,
  csrf = "",
  teamUsers = [],
  systemStatus = {};
const colors = [
  "#5d91f6",
  "#a68ae9",
  "#edb65d",
  "#ef9177",
  "#48b49b",
  "#a0a9b7",
];
let cities = [],
  profileFilter = "",
  stageFilter = "",
  ownerFilter = "",
  callDateFilter = "all",
  dateFrom = "",
  dateTo = "",
  states = [],
  leadMap = null,
  pinLayer = null,
  mapState = "",
  boundaryData = null,
  mapSignature = "",
  currentDetailId = null;
const titles = {
  map: [
    "Mapa de leads",
    "Veja onde estão seus clientes e encontre novas oportunidades por região.",
  ],
  team: [
    "Nossa equipe",
    "Cada atendente acompanha suas oportunidades. O administrador acompanha toda a equipe.",
  ],
  pipeline: [
    "Funil de vendas",
    "Cada conversa é o começo de uma nova oportunidade.",
  ],
  inbox: [
    "Atendimento",
    "O histórico dos seus relacionamentos, em um só lugar.",
  ],
  followups: ["Retornos e lembretes", "A próxima ação de cada relacionamento, na data certa."],
  contacts: ["Contatos", "Conheça as pessoas por trás de cada oportunidade."],
  reports: ["Visão geral", "Um olhar sobre o movimento do seu comercial."],
  trash: ["Lixeira", "Recupere oportunidades excluídas por engano."],
  settings: ["Integrações", "Conecte os canais que aproximam seus clientes."],
};
const $ = (s) => document.querySelector(s);
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const money = (v) =>
  new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
    maximumFractionDigits: 0,
  }).format(v);
const initials = (n) =>
  n
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((x) => x[0] || "")
    .join("")
    .toUpperCase();
const date = (t) =>
  new Date(t * 1000).toLocaleString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
function toast(s) {
  $("#toast").textContent = s;
  $("#toast").style.display = "block";
  clearTimeout(window.toastTimer);
  window.toastTimer = setTimeout(
    () => ($("#toast").style.display = "none"),
    4000,
  );
}
async function api(path, data) {
  const r = await fetch(
    path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
          body: JSON.stringify(data),
        }
      : {},
  );
  const json = await r.json();
  if (!r.ok) {
    if (r.status === 401) {
      location.replace("/login?next="+encodeURIComponent(location.pathname+location.search));
      throw Error("Entre novamente.");
    }
    const error = Error(json.error || "Não foi possível carregar os dados.");
    error.status = r.status;
    throw error;
  }
  return json;
}
async function load() {return workspaceLoad();}
async function bootstrap() {
  try {
    const me = await api("/api/me");
    currentUser = me.user;
    csrf = me.csrf;
    const [team, status, catalog] = await Promise.all([
      api("/api/team"),
      api("/api/status"),
      api("/api/cities"),
    ]);
    cities = catalog.cities;
    states = catalog.states;
    teamUsers = team.users;
    systemStatus = status;
    $("#release-version").textContent="Sais Blue CRM · "+(status.version||"versão anterior");
    $("#profile-name").textContent = currentUser.name;
    $("#profile-role").textContent =
      currentUser.role === "admin" ? "Administrador" : "Membro da equipe";
    $("#simulate").hidden = !status.simulation;
    $("#new-contact").hidden = !status.manual_contacts_enabled;
    $("#trash-nav").hidden = currentUser.role!=="admin";
    await load();
    await initNotifications();
    document.body.dataset.auth = "ready";
  } catch (e) {
    toast(e.message);
  }
}
function matchesProfile(c) {
  return !profileFilter || (profileFilter === "__pending__" ? !c.lead_profile : c.lead_profile === profileFilter);
}
function syncOwnerFilter() {
  const select=$("#owner-filter");
  select.hidden=currentUser.role!=="admin" || ["team","settings","trash"].includes(view);
  if(currentUser.role!=="admin") {
    ownerFilter="";
    return;
  }
  const people=new Map(teamUsers.map(u=>[u.id,u.name+(u.active?"":" (inativo)")]));
  for(const c of contacts) if(c.owner_id && !people.has(c.owner_id)) people.set(c.owner_id,c.owner);
  if(ownerFilter && ownerFilter!=="__unassigned__" && !people.has(ownerFilter)) ownerFilter="";
  select.innerHTML='<option value="">Todos os responsáveis</option><option value="__unassigned__">Sem responsável</option>'+[...people].sort((a,b)=>a[1].localeCompare(b[1],"pt-BR")).map(([id,name])=>`<option value="${esc(id)}">${esc(name)}</option>`).join("");
  select.value=ownerFilter;
}
function syncStageFilter() {
  const select=$('#stage-filter');
  select.hidden=!['contacts','map'].includes(view);
  const choices=view==='map'?stages.filter(stage=>stage!=='Perdido'):stages;
  const signature=JSON.stringify(choices);
  if(select.dataset.stages!==signature){
    select.innerHTML='<option value="">Todas as etapas</option>'+choices.map(stage=>`<option value="${esc(stage)}">${esc(stage)}</option>`).join('');
    select.dataset.stages=signature;
  }
  if(stageFilter&&!choices.includes(stageFilter))stageFilter='';
  select.value=stageFilter;
}
function matchesSelection(c, includeDate=true) {
  const ownerMatches=currentUser.role!=="admin" || !ownerFilter || (ownerFilter==="__unassigned__" ? !c.owner_id : (c.owner_id===ownerFilter || (c.grasi_origin && systemStatus.team_transition?.access_revoked && ownerFilter===systemStatus.team_transition.source_id)));
  return ownerMatches && matchesProfile(c) && (!includeDate || matchesDate(c));
}
function matchesDate(c) {
  const f=c.followup||{},value=f.due_on;
  if(callDateFilter==='all')return true;
  if(callDateFilter==='none')return !value&&!['blocked','closed','decision'].includes(f.queue);
  if(callDateFilter==='overdue')return f.queue==='active'&&f.overdue;
  if(callDateFilter==='today')return f.queue==='active'&&value===followupToday();
  if(callDateFilter==='tomorrow')return f.queue==='active'&&value===callDatePlus(1);
  if(callDateFilter==='week')return f.queue==='active'&&value>=followupToday()&&value<=callDatePlus(7);
  return Boolean(value&&(!dateFrom||value>=dateFrom)&&(!dateTo||value<=dateTo));
}
function callDatePlus(days) {const d=new Date(followupToday()+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+days);return d.toISOString().slice(0,10);}
function profileTag(profile) {
  const kind=({Lojista:"lojista",Revenda:"revenda","Consumidor Final":"consumidor","Marca própria (PL/WL)":"label"})[profile] || "pending";
  return `<span class="profile-tag ${kind}">${esc(profile || "Perfil pendente")}</span>`;
}
function grasiOriginTag(c) {
  return c.grasi_origin ? '<span class="grasi-origin" title="Transferido da carteira da Grasi" aria-label="Origem: carteira da Grasi">G</span>' : "";
}
function ownerTag(c) {
  let tone="pending";
  if(c.owner_id) {
    const owners=systemStatus.automation?.regional_owners || {};
    let hash=0;
    for(const ch of c.owner_id) hash=(hash*31+ch.charCodeAt(0))>>>0;
    tone=c.owner_id===owners.chai ? "blue" : c.owner_id===owners.grasi ? "rose" : c.owner_id===owners.maria ? "teal" : ["blue","rose","teal","amber","lavender"][hash%5];
  }
  return `<span class="owner-tag owner-${tone}" title="Responsável: ${esc(c.owner)}" aria-label="Responsável: ${esc(c.owner)}">${esc(c.owner)}</span>`;
}
function matches(c) {
  return matchesSelection(c) && [
    c.name,
    c.phone,
    c.source,
    c.owner,
    c.city || "",
    c.state || "",
    c.instagram || "",
    c.lead_profile || "",
  ].some((x) => x.toLowerCase().includes(query.toLowerCase()));
}
function stats() {
  const totals=workspaceState.stats;
  const selected={length:totals.total},open={length:totals.open},won={length:totals.won},withMessages={length:totals.inbox};
  $("#stats").innerHTML = [
    ["Contatos no CRM", selected.length, ownerFilter && profileFilter ? "Responsável e perfil selecionados" : ownerFilter ? "Responsável selecionado" : profileFilter ? "Perfil selecionado" : "Todos os perfis", "♧"],
    ["Oportunidades abertas", open.length, "Em acompanhamento no funil", "▥"],
    [
      "Valor em negociação",
      money(totals.open_value),
      "Total das oportunidades abertas",
      "↑",
    ],
    [
      "Vendas · "+totals.sales.label,
      money(totals.sales.value),
      `${totals.sales.count} venda(s) no período`+(totals.sales.undated_count?` · ${totals.sales.undated_count} sem data para conferir`:""),
      "✓",
    ],
  ]
    .map(
      ([label, value, note, icon]) =>
        `<div class="stat"><div class="stat-label">${label}<span class="stat-icon">${icon}</span></div><div class="stat-number">${value}</div><div class="stat-note">${note}</div></div>`,
    )
    .join("");
  $("#inbox-count").textContent = withMessages.length;
  const due=totals.due;
  $("#followup-count").textContent=due;$("#followup-count").hidden=!due;
}
function toolbar(title, subtitle = "") {
  return `<div class="toolbar"><div class="toolbar-title">${title}<span>${subtitle}</span></div><input id="search" class="search" aria-label="Buscar contatos" placeholder="⌕  Buscar nome, telefone ou origem" value="${esc(query)}"></div>`;
}
function card(c) {
  return `<article class="card ${c.followup?.queue==='active'&&c.followup.overdue?'card-overdue':''}" data-contact="${c.id}" draggable="true" tabindex="0" aria-label="Oportunidade de ${esc(c.name)}"><div class="card-top"><span class="avatar">${esc(initials(c.name))}</span>${esc(c.name)}</div><div class="card-phone">+${esc(c.phone)}</div><div class="card-location ${c.location_pending ? "missing-location" : ""}">${c.location_pending ? "⚑ Cidade/UF pendentes" : "⌖ " + esc(c.city) + " / " + esc(c.state)}</div><div class="card-tags">${profileTag(c.lead_profile)}${ownerTag(c)}${grasiOriginTag(c)}</div>${followupCard(c)}<div class="card-bottom"><strong>${money(c.value)}</strong><span>${c.incoming_count??0} conversa(s)</span></div></article>`;
}
function banner() {
  if (!systemStatus.simulation)
    return `<div class="info-banner"><span>✓</span><div><strong>Entrada automática somente por anúncios.</strong><p>A origem é identificada pela Meta. Para outros clientes, use Nova oportunidade. As próximas mensagens dos contatos admitidos continuam no histórico. Cada atendente vê e edita somente suas oportunidades. O administrador vê todas, inclusive as sem responsável.</p></div></div>`;
  return `<div class="info-banner"><span>↓</span><div><strong>Seu próximo cliente pode chegar de um anúncio.</strong><p>Simule uma mensagem do WhatsApp e veja o contato entrar automaticamente no funil. Nenhuma mensagem real será enviada.</p></div></div>`;
}
function render(incremental=false) {
  syncOwnerFilter();
  syncStageFilter();
  $('#profile-filter').hidden=['team','settings','trash'].includes(view);
  $('#date-filters').hidden=['team','settings','trash','reports'].includes(view);
  $('#sales-filters').hidden=['team','settings','trash'].includes(view);
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.view===view));
  if(!workspaceReady())return;
  if (leadMap) {
    leadMap.remove();
    leadMap = null;
    pinLayer = null;
  }
  syncOwnerFilter();
  stats();
  $("#stats").hidden = view==="trash";
  $("#page-title").textContent = titles[view][0];
  $("#profile-filter").hidden = ["team", "settings", "trash"].includes(view);
  $("#date-filters").hidden = ["team", "settings", "trash", "reports"].includes(view);
  $("#breadcrumb-current").textContent = titles[view][0];
  $("#page-subtitle").textContent = titles[view][1];
  document
    .querySelectorAll("nav button")
    .forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  const list = contacts.filter(matches);
  let html = "";
  if (view === "pipeline") {
    html =
      toolbar("Pipeline comercial", "Uma visão clara de cada próxima etapa") +
      `<div class="board" style="--board-columns:${stages.length}">${stages
        .map((stage, i) => {
          const rows = list.filter((c) => boardStage(c) === stage);
          return `<section class="column" data-stage="${esc(stage)}" style="--stage:${colors[i]}"><div class="column-head"><span>${esc(stage)}</span><b>${workspaceState.pages[stage]?.total||0}</b></div><div class="column-value">${money(workspaceState.pages[stage]?.value||0)}</div>${rows.map(card).join("") || '<div class="empty-column"><span>＋</span>Nenhuma oportunidade<br>nesta etapa</div>'}${workspacePager(stage)}</section>`;
        })
        .join("")}</div>` +
      banner();
  } else if (view === "contacts") {
    html =
      toolbar(
        "Sua base de contatos",
        `${workspaceState.pages.list?.total||0} contatos encontrados`,
      ) +
      (list.length
        ? `<div class="table-wrap"><table><thead><tr><th>CONTATO</th><th>WHATSAPP</th><th>CIDADE / UF</th><th>INSTAGRAM</th><th>PERFIL</th><th>ETAPA</th><th>ORIGEM</th><th>RESPONSÁVEL</th></tr></thead><tbody>${list.map((c) => `<tr data-contact="${c.id}" tabindex="0"><td><strong>${esc(c.name)}</strong></td><td>+${esc(c.phone)}</td><td>${c.location_pending ? '<span class="missing-location">Preencher localização</span>' : esc(c.city) + " / " + esc(c.state)}</td><td>${c.instagram ? `<a href="https://www.instagram.com/${esc(c.instagram)}/" target="_blank" rel="noopener noreferrer">@${esc(c.instagram)}</a>` : "—"}</td><td>${profileTag(c.lead_profile)}</td><td><span class="tag">${esc(boardStage(c))}</span></td><td>${esc(c.source)}</td><td>${esc(c.owner)} ${grasiOriginTag(c)}</td></tr>`).join("")}</tbody></table></div>`
        : empty(
            "Sua base começa com uma conversa.",
            "Os novos contatos entram pelos anúncios identificados pela Meta.",
          ));
  } else if (view === "inbox") {
    const rows = list.filter((c) => c.message_count);
    html =
      toolbar("Conversas e notas", "Histórico por contato") +
      (rows.length
        ? `<div class="panel" style="padding:0">${rows.map((c) => `<button class="inbox-item" data-contact="${c.id}"><span class="avatar">${esc(initials(c.name))}</span><div><strong>${esc(c.name)}</strong><p>${esc(c.last_message?.body||"")}</p></div><small>${date(c.last_message?.created||0)}</small></button>`).join("")}</div>`
        : empty(
            "Pronto para o primeiro oi.",
            "As mensagens dos leads vindos de anúncios aparecerão aqui.",
          ));
  } else if (view === "followups") {
    html = followupView(list);
  } else if (view === "reports") {
    html = reportsView();
  } else if (view === "map") {
    html = mapView();
  } else if (view === "team") {
    html = teamView();
  } else if (view === "trash") {
    html = trashView();
  } else {
    html = settingsView();
  }
  patchWorkspaceContent(html+(["contacts","inbox","followups"].includes(view)?workspacePager():""),incremental);
  bindWorkspacePages();
  if (view === "team") bindTeam();
  if (view === "map") initMap();
  if (view === "settings") bindAutomation();
  if (view === "trash") bindTrash();
  if (view === "followups") bindFollowupView();
  $("#empty-simulate")?.addEventListener("click", () => openCreate(true));
  const searchField=$("#search");
  if(searchField)searchField.oninput=(e) => {
    const pos = e.target.selectionStart;
    query = e.target.value;
    clearTimeout(window.workspaceSearchTimer);
    window.workspaceSearchTimer=setTimeout(async()=>{await load();if($("#search")){ $("#search").focus();$("#search").setSelectionRange(pos,pos);}},200);
  };
  document.querySelectorAll("[data-contact]").forEach((b) => {
    b.onclick = (e) => {
      if (!e.target.closest("a, [data-call-bell], .call-step")) detail(b.dataset.contact);
    };
    b.onkeydown = (e) => {
      if (e.key === "Enter" && e.target===b && (b.tagName === "TR" || b.matches('.card,.followup-item'))) detail(b.dataset.contact);
    };
  });
  document
    .querySelectorAll(".card")
    .forEach((b) =>
      b.ondragstart = (e) => {
        if(e.target.closest('input,button,label')){e.preventDefault();return;}
        e.dataTransfer.setData("text/plain", b.dataset.contact);
      },
    );
  document.querySelectorAll(".column").forEach((col) => {
    col.ondragover=(e) => e.preventDefault();
    col.ondrop=async (e) => {
      e.preventDefault();
      const c = contacts.find(
        (c) => c.id === e.dataTransfer.getData("text/plain"),
      );
      if(c && col.dataset.stage==="Ganho" && c.stage!=="Ganho"){openSaleDialog(c);return;}
      if (c)
        try {
          await api("/api/update", {
            id: c.id,
            revision: c.revision,
            stage: col.dataset.stage,
          });
          await load();
          toast("Etapa atualizada.");
        } catch (err) {
          toast(err.message);
          if (err.status === 409) await load();
        }
    };
  });
  bindCallControls();
}
function empty(title, body) {
  return `<div class="panel empty-state"><div class="empty-icon">◌</div><h3>${title}</h3><p>${body}</p>${systemStatus.simulation ? '<button class="secondary" id="empty-simulate">↓ Simular primeiro contato</button>' : ""}</div>`;
}
function ownerInput(c={owner_id:currentUser.id}) {
  const people=teamUsers.filter(u=>u.active && (currentUser.role==="admin" || u.id===currentUser.id));
  const empty=currentUser.role==="admin" ? '<option value="">Sem responsável</option>' : "";
  const inactive=c.owner_id && !people.some(u=>u.id===c.owner_id) && currentUser.role==="admin" ? `<option value="${esc(c.owner_id)}" selected>${esc(c.owner)} · indisponível</option>` : "";
  return `<label>Responsável<select name="owner_id">${empty}${people.map(u=>`<option value="${esc(u.id)}" ${u.id===c.owner_id?"selected":""}>${esc(u.name)}</option>`).join("")}${inactive}</select></label>`;
}
function openCreate(sim) {
  simulate = sim;
  $("#create-form").reset();
  $("#create-form").elements.phone.setCustomValidity("");
  $("#create-phone-error").hidden=true;
  $("#create-location-fields").innerHTML = locationInputs({},sim);
  bindLocationFields($("#create-location-fields"));
  $("#form-title").textContent = sim
    ? "Simular lead do anúncio"
    : "Nova oportunidade";
  $("#form-description").textContent = sim
    ? "Teste o recebimento de uma mensagem. O telefone identifica o contato e evita duplicações."
    : "Cidade e estado são opcionais e podem ser preenchidos depois. Cadastro manual, sem iniciar o assistente. As próximas mensagens desse número aparecerão no CRM. As demais conversas comuns continuam fora.";
  $("#create-opportunity-fields").innerHTML = sim ? "" : `${profileInput({})}<label>Etapa do funil<select name="stage">${stages.map(s=>`<option>${esc(s)}</option>`).join("")}</select></label>${ownerInput()}<label>Valor da oportunidade (R$)<input type="number" name="value" value="0" min="0" max="1000000000000" step="0.01" required></label><label>Observação<textarea name="note" maxlength="20000" rows="3"></textarea></label>`;
  $("#body-field").hidden = !sim;
  $("#create-form").elements.body.required = sim;
  if(!sim)saleDateField($("#create-form"));
  $("#create-dialog").showModal();
}
function qualificationLabel(state) {
  return ({not_started:"Aguardando atendimento",waiting_profile:"Perguntando perfil",waiting_city:"Perguntando cidade/UF",waiting_label:"Perguntando marca e volume (opcionais)",no_response:"Encerrado sem resposta",exclusive_partner:"Direcionado ao revendedor parceiro",completed:"Qualificação concluída",human:"Atendimento humano"})[state] || "Aguardando atendimento";
}
function profileInput(c) {
  return `<label>Perfil do cliente<select name="lead_profile"><option value="">A identificar</option>${(systemStatus.lead_profiles || ["Lojista","Revenda","Consumidor Final"]).map(p => `<option ${c.lead_profile === p ? "selected" : ""}>${esc(p)}</option>`).join("")}</select></label>`;
}
function qualificationTools(c) {
  const choices=teamUsers.filter(u=>u.active);
  const selected=c.owner_id || currentUser.id;
  const transfer=currentUser.role==="admin" ? `<label>Encaminhar para<select id="handoff-owner">${choices.map(u=>`<option value="${esc(u.id)}" ${u.id===selected?"selected":""}>${esc(u.name)}</option>`).join("")}</select></label><button class="secondary" id="handoff-contact">Encaminhar atendimento</button>` : "";
  const reminders=c.qualification_reminders;
  const send=c.qualification_last_send;
  const sendInfo=send && ["failed","uncertain"].includes(send.status) ? `Último envio: ${send.status==="failed"?"falhou":"sem confirmação"}${send.error_code?" · código "+send.error_code:""}${send.error_detail?" · "+send.error_detail:""}.` : "";
  const reminderInfo=reminders?.closed_reason==="exclusive_partner" ? "Encerrado como Perdido: cidade com revendedor parceiro exclusivo. Sem novas retomadas automáticas." : reminders?.label_due ? `Marca e volume opcionais; encaminhamento previsto para ${date(reminders.label_due)}.` : reminders?.closed_reason==="no_response" ? "Encerrado como Perdido após 24 horas sem resposta ao atendimento virtual." : reminders?.next_due ? `Próximo lembrete: ${date(reminders.next_due)}.` : reminders?.closed_reason==="finished" ? "Última tentativa enviada; aguardando resposta do cliente." : reminders?.closed_reason==="window_margin" ? "Aguardando resposta; não há mais uma retomada nesta janela." : reminders?.closed_reason==="window_closed" ? "Janela de 24h encerrada; uma nova mensagem do cliente permite retomar." : "";
  return `<section class="qualification-panel"><strong>${esc(qualificationLabel(c.qualification_state))}</strong>${reminderInfo?`<p>${esc(reminderInfo)}</p>`:""}${sendInfo?`<p>${esc(sendInfo)}</p>`:""}<p>${c.qualification_pause_reason?`Assistente pausado: ${esc(c.qualification_pause_reason)}`:"Ao assumir, as perguntas automáticas são pausadas. Complete os dados pendentes na ficha."}</p><div class="handoff-actions">${transfer}<button class="primary" id="claim-contact">Assumir atendimento</button></div></section>`;
}
function bindQualification(c) {
  const claim=async owner_id=>{
    try {
      await api("/api/claim",{id:c.id,revision:c.revision,owner_id});
      await load(); detail(c.id); toast("Responsável atualizado. Assistente pausado neste contato.");
    } catch(e) { toast(e.message); if(e.status===409 || e.status===404) { await load(); detail(c.id); } }
  };
  $("#claim-contact").onclick=()=>claim(currentUser.id);
  if($("#handoff-contact")) $("#handoff-contact").onclick=()=>claim($("#handoff-owner").value);
}
async function detail(id) {
  const serial=++detailRequest;currentDetailId=id;
  detailData=null;
  $('#detail').innerHTML='<button type="button" class="close" id="close-detail" aria-label="Fechar">×</button><p>Carregando a ficha…</p>';
  $('#close-detail').onclick=()=>$('#detail-dialog').close();
  $('#detail-dialog').onclose=()=>{currentDetailId=null;detailData=null;++detailRequest;};
  if(!$('#detail-dialog').open)$('#detail-dialog').showModal();
  try {
    const result=await api('/api/contacts/'+encodeURIComponent(id));
    if(serial!==detailRequest||currentDetailId!==id)return;
    detailData=result.contact;renderDetail(result.contact);
  } catch(e) {if(e.status===404)unavailableContact('detail',id);else toast(e.message);}
}
function renderDetail(c) {
  const id=c.id;
  currentDetailId = id;
  const whatsappNumber=String(c.phone || "").replace(/\D/g,"");
  const whatsappLink=/^\d{10,15}$/.test(whatsappNumber) ? `<a id="open-whatsapp" class="whatsapp-button" href="https://wa.me/${whatsappNumber}" target="_blank" rel="noopener noreferrer">Chamar no WhatsApp</a><small>Abre o WhatsApp conectado neste aparelho.</small>` : "";
  const whatsappAction=`<div class="contact-actions"><button id="edit-contact-name" type="button" class="secondary">Editar nome</button>${whatsappLink}</div><form id="contact-name-form" class="contact-name-editor" hidden><label>Nome do cliente<input name="contact_name" value="${esc(c.name)}" required maxlength="120" autocomplete="off"></label><div class="dialog-actions"><button type="button" class="secondary" id="cancel-contact-name">Cancelar</button><button class="primary">Salvar nome</button></div></form>`;
  let ref = null;
  try {
    ref = JSON.parse(c.referral);
  } catch {}
  $("#detail").innerHTML =
    `<div class="dialog-header"><div><p class="eyebrow">CONTATO · +${esc(c.phone)}</p><h2>${esc(c.name)}</h2></div><button class="close" id="close-detail" aria-label="Fechar">×</button></div>${whatsappAction}<span class="source">${esc(c.source)}</span>${grasiOriginTag(c)}${c.location_pending ? '<div class="location-warning">Cidade/UF pendentes para o mapa. Você pode editar esta oportunidade e mudar a etapa do funil enquanto completa a localização.</div>' : ""}${qualificationTools(c)}<form id="detail-form"><div class="detail-grid">${profileInput(c)}${locationInputs(c, false)}<label>Instagram<input name="instagram" value="${esc(c.instagram || "")}" placeholder="@usuario ou link do perfil" maxlength="180"></label>${c.instagram ? `<div class="instagram-link"><a href="https://www.instagram.com/${esc(c.instagram)}/" target="_blank" rel="noopener noreferrer">Abrir @${esc(c.instagram)} ↗</a></div>` : ""}<label>Etapa do funil<select name="stage">${stages.map((s) => `<option ${c.stage === s ? "selected" : ""}>${esc(s)}</option>`).join("")}</select></label><label>Valor da oportunidade (R$)<input type="number" name="value" value="${c.value}" min="0" max="1000000000000" step="0.01" required></label>${ownerInput(c)}<label>Observação<textarea name="note" maxlength="20000" rows="3">${esc(c.note)}</textarea></label></div><div class="dialog-actions"><button type="button" class="secondary" id="refresh-detail">Recarregar card</button><button class="primary">Salvar oportunidade</button></div></form>${followupDetail(c)}${salesDetail(c)}${ref ? `<div class="referral">↓ Origem do anúncio: ${esc(ref.headline || ref.source_id || "Anúncio Meta")}${ref.ctwa_clid ? "<br>Identificador de clique recebido da Meta." : ""}</div>` : ""}<h3>Histórico do contato</h3>${conversationView(c)}<form id="note-form"><label>Nova nota interna<textarea name="body" required maxlength="5000" placeholder="Registre o próximo passo ou detalhes do atendimento."></textarea></label><p>Notas ficam no CRM. Não são enviadas pelo WhatsApp.</p><div class="dialog-actions"><button class="secondary">Adicionar nota</button></div></form>${sendView(c)}${auditView(c)}`;
  $("#close-detail").onclick = () => $("#detail-dialog").close();
  $("#detail-dialog").onclose=()=>{currentDetailId=null;detailData=null;++detailRequest;};
  bindOlderHistory(c);
  bindOlderAudit(c);
  $("#refresh-detail").onclick = async () => {
    await load();
    detail(id);
  };
  bindLocationFields($("#detail-form"));
  bindFollowupDetail(c);
  bindSalesDetail(c);
  saleDateField($("#detail-form"),c.stage);
  bindSend(c);
  bindQualification(c);
  const nameForm=$("#contact-name-form");
  $("#edit-contact-name").onclick=()=>{
    nameForm.hidden=false;nameForm.elements.contact_name.value=c.name;
    nameForm.elements.contact_name.focus();nameForm.elements.contact_name.select();
  };
  $("#cancel-contact-name").onclick=()=>{nameForm.hidden=true;};
  nameForm.onsubmit=async event=>{
    event.preventDefault();
    const button=nameForm.querySelector("button.primary");button.disabled=true;
    try {
      const result=await api("/api/update",{id:c.id,revision:c.revision,name:nameForm.elements.contact_name.value});
      c.revision=result.revision;c.name=result.name;
      contacts=contacts.map(row=>row.id===c.id?{...row,name:c.name,revision:c.revision}:row);
      $("#detail h2").textContent=c.name;nameForm.hidden=true;
      render();toast("Nome do cliente atualizado.");
    } catch(err) {
      toast(err.message);
      if(err.status===409 || err.status===404) {await load();detail(id);}
    } finally {button.disabled=false;}
  };
  if(currentUser.role==="admin") {
    const button=document.createElement("button");
    button.type="button";
    button.className="danger";
    button.id="delete-contact";
    button.textContent="Excluir card";
    $("#detail-form .dialog-actions").prepend(button);
    button.onclick=async()=>{
      if(!confirm(`Mover o card de ${c.name} para a lixeira? O atendimento automático será interrompido. Você poderá restaurar o card depois.`)) return;
      button.disabled=true;
      try {
        await api("/api/contacts/delete",{id:c.id,revision:c.revision});
        await load();
        toast("Card movido para a lixeira.");
      } catch(err) {
        toast(err.message);
        if(err.status===409 || err.status===404) { await load(); detail(id); }
      } finally {button.disabled=false;}
    };
  }
  const detailForm=$("#detail-form"), initialLocation={city:detailForm.elements.city_id.value,state:detailForm.elements.state_picker.value};
  detailForm.onsubmit = async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.target));
    // Location is independent of other edits. Disabled city selects are omitted
    // by FormData, so send an explicit empty value when the operator clears UF.
    const selectedCity=e.target.elements.city_id.value;
    if(selectedCity===initialLocation.city && data.state_picker===initialLocation.state) {
      delete data.city_id;delete data.state_picker;
    } else data.city_id=selectedCity;
    const controls=[...e.target.querySelectorAll('input,select,textarea,button')].map(node=>[node,node.disabled]);
    controls.forEach(([node])=>node.disabled=true);
    try {
      const result = await api("/api/update", {
        id,
        revision: c.revision,
        ...data,
      });
      c.revision = result.revision;
      await load();
      await detail(id);
      toast("Oportunidade atualizada.");
    } catch (err) {
      toast(err.message);
      if (err.status === 409) await load();
    } finally {
      controls.forEach(([node,disabled])=>{if(node.isConnected)node.disabled=disabled;});
    }
  };
  $("#note-form").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await api("/api/messages", {
        id,
        body: new FormData(e.target).get("body"),
      });
      await load();
      detail(id);
      toast("Nota adicionada.");
    } catch (err) {
      toast(err.message);
    }
  };
  if (!$("#detail-dialog").open) $("#detail-dialog").showModal();
}
$("#profile-filter").onchange = (e) => {profileFilter=e.target.value; render();};
$("#stage-filter").onchange = (e) => {stageFilter=e.target.value; render();};
$("#owner-filter").onchange = (e) => {ownerFilter=e.target.value; render();};
function applyDates() {
  const from=$('#date-from').value,to=$('#date-to').value;
  $('#date-to').setCustomValidity(from && to && from>to?'A data final deve ser igual ou posterior à inicial.':'');
  if(!$('#date-to').reportValidity())return;
  dateFrom=from;dateTo=to;render();
}
for(const id of ['date-from','date-to'])$('#'+id).onchange=applyDates;
$('#call-date-filter').onchange=()=>{
  if(view==='followups')followupFilter='all';
  callDateFilter=$('#call-date-filter').value;$('#custom-call-period').hidden=callDateFilter!=='range';$('#clear-dates').hidden=callDateFilter==='all';
  if(callDateFilter==='range'&&!$('#date-from').value&&!$('#date-to').value){$('#date-from').value=followupToday();$('#date-to').value=followupToday();}
  $('#date-to').setCustomValidity('');dateFrom=$('#date-from').value;dateTo=$('#date-to').value;render();
};
$('#clear-dates').onclick=()=>{$('#call-date-filter').value='all';callDateFilter='all';$('#custom-call-period').hidden=true;$('#clear-dates').hidden=true;$('#date-from').value='';$('#date-to').value='';$('#date-to').setCustomValidity('');dateFrom='';dateTo='';render();};
$("#new-contact").onclick = () => openCreate(false);
$("#simulate").onclick = () => openCreate(true);
document
  .querySelectorAll("[data-close]")
  .forEach(
    (b) => (b.onclick = () => document.getElementById(b.dataset.close).close()),
  );
document.querySelectorAll("[data-view]").forEach(
  (b) =>
    (b.onclick = async () => {
      view = b.dataset.view;
      query = "";
      if(view==="trash") { await load(); return; }
      if(view==="followups") { await load(); return; }
      if (view === "team" || view === "settings") {
        try {
          teamUsers = (await api("/api/team")).users;
          systemStatus = await api("/api/status");
        } catch (e) {
          toast(e.message);
        }
      }
      render();
    }),
);
$("#create-form").onsubmit = async (e) => {
  e.preventDefault();
  const button = e.target.querySelector("[type=submit]");
  button.disabled = true;
  try {
    const created = await api(
      simulate ? "/api/simulate" : "/api/contacts",
      Object.fromEntries(new FormData(e.target)),
    );
    $("#create-dialog").close();
    await load();
    toast(
      simulate
        ? "Mensagem recebida e contato registrado no CRM."
        : "Oportunidade criada. Atendimento humano, sem mensagens automáticas.",
    );
    if (!simulate && created.id) detail(created.id);
  } catch (err) {
    if(!simulate && err.status===409) {
      const field=e.target.elements.phone;
      field.setCustomValidity(err.message);
      $("#create-phone-error").textContent=err.message;
      $("#create-phone-error").hidden=false;
      field.focus();
    }
    toast(err.message);
  } finally {
    button.disabled = false;
  }
};
$("#create-form").elements.phone.oninput=()=>{
  $("#create-form").elements.phone.setCustomValidity("");
  $("#create-phone-error").hidden=true;
};
$("#logout").onclick = async () => {
  try {
    try {await stopPhonePush();} catch {}
    await api("/api/logout", {});
    location.replace("/login?next="+encodeURIComponent(location.pathname+location.search));
  } catch (e) {
    toast(e.message);
  }
};
initSalesUI();
bootstrap();
setInterval(() => {
  if (
    currentUser && !document.hidden && !workspaceFlight &&
    !["team","settings"].includes(view) &&
    !document.querySelector("input:focus") &&
    !document.querySelector("textarea:focus") &&
    !document.querySelector("select:focus")
  )
    load();
}, 5000);

function trashView() {
  if(currentUser.role!=="admin") return '<div class="panel">Apenas o administrador acessa a lixeira.</div>';
  return `<div class="panel"><h3>Cards excluídos</h3><p>Cards na lixeira ficam fora do funil, mapa, indicadores e atendimento. Novas mensagens desses números não são gravadas enquanto estiverem excluídos. Ao restaurar, o histórico e o responsável são preservados e o atendimento continua humano.</p>${trashContacts.length?`<div class="table-wrap"><table><thead><tr><th>CLIENTE</th><th>PERFIL</th><th>RESPONSÁVEL</th><th>EXCLUÍDO EM</th><th>AÇÃO</th></tr></thead><tbody>${trashContacts.map(c=>`<tr><td><strong>${esc(c.name)}</strong><br>+${esc(c.phone)}</td><td>${profileTag(c.lead_profile)}</td><td>${ownerTag(c)}${grasiOriginTag(c)}</td><td>${date(c.deleted_at)}</td><td><button class="secondary" data-restore="${esc(c.id)}">Restaurar card</button></td></tr>`).join("")}</tbody></table></div>`:'<p>A lixeira está vazia.</p>'}</div>`;
}
function bindTrash() {
  document.querySelectorAll("[data-restore]").forEach(button=>{
    button.onclick=async()=>{
      const c=trashContacts.find(c=>c.id===button.dataset.restore);
      button.disabled=true;
      try {
        await api("/api/contacts/restore",{id:c.id,revision:c.revision});
        await load();
        toast("Card restaurado. Atendimento humano mantido.");
      } catch(err) {toast(err.message); await load();}
      finally {button.disabled=false;}
    };
  });
}
function teamView() {
  return `<div class="panel"><h3>Pessoas com acesso</h3><p>Somente o administrador vê todas as oportunidades e as que estão sem responsável. Cada atendente vê e edita apenas as atribuídas à sua conta, inclusive no mapa, atendimento e indicadores.</p><div class="table-wrap"><table><thead><tr><th>PESSOA</th><th>E-MAIL</th><th>PERFIL</th><th>SITUAÇÃO</th>${currentUser.role === "admin" ? "<th>AÇÕES</th>" : ""}</tr></thead><tbody>${teamUsers.map((u) => `<tr><td>${esc(u.name)}</td><td>${esc(u.email)}</td><td>${u.role === "admin" ? "Administrador" : "Membro"}</td><td>${u.active ? "Ativo" : "Desativado"}</td>${currentUser.role === "admin" ? `<td><button class="secondary" data-rename-user="${esc(u.id)}" aria-label="Editar nome de ${esc(u.name)}">Editar nome</button> <button class="secondary" data-reset-user="${u.id}" ${!u.active ? "disabled" : ""}>Redefinir senha</button> ${u.id !== currentUser.id ? `<button class="secondary" data-toggle-user="${u.id}">${u.active ? "Desativar" : "Reativar"}</button>` : ""}</td>` : ""}</tr>`).join("")}</tbody></table></div></div>${currentUser.role === "admin" ? `<div class="panel" style="margin-top:20px"><h3>Convidar alguém para a equipe</h3><p>Gere um link individual e compartilhe com a pessoa. O convite vale por 48 horas e só pode ser usado uma vez. O link não é enviado por e-mail automaticamente.</p><form id="invite-form"><div class="detail-grid"><label>E-mail da pessoa<input type="email" name="email" required autocomplete="off"></label><label>Perfil<select name="role"><option value="member">Atendente · somente suas oportunidades</option></select></label></div><div class="dialog-actions"><button class="primary">Gerar convite</button></div></form><div id="invite-result" hidden><label>Link de acesso individual<input id="invite-link" readonly></label><p>Compartilhe somente com a pessoa convidada.</p><button id="copy-invite" class="secondary">Copiar link</button></div></div>` : '<div class="info-banner"><span>✓</span><div><strong>Você acessa somente suas oportunidades.</strong><p>Você também pode cadastrar oportunidades manuais para sua conta. Para transferir atendimentos ou recuperar senhas, fale com o administrador.</p></div></div>'}`;
}
function showInvite(path) {
  $("#invite-result").hidden = false;
  $("#invite-link").value = (systemStatus.team_url || location.origin) + path;
  $("#invite-link").focus();
  $("#invite-link").select();
}
function bindTeam() {
  if (currentUser.role !== "admin") return;
  const nameForm=$('#team-name-form');
  document.querySelectorAll('[data-rename-user]').forEach(button=>{
    button.onclick=()=>{
      const person=teamUsers.find(user=>user.id===button.dataset.renameUser);
      nameForm.dataset.userId=person.id;
      nameForm.elements.team_name.value=person.name;
      $('#team-name-dialog').showModal();
      nameForm.elements.team_name.focus();
    };
  });
  nameForm.onsubmit=async(event)=>{
    event.preventDefault();
    const button=nameForm.querySelector('[type=submit]');button.disabled=true;
    try {
      await api('/api/team/name',{id:nameForm.dataset.userId,name:nameForm.elements.team_name.value});
      teamUsers=(await api('/api/team')).users;
      currentUser=(await api('/api/me')).user;
      $('#profile-name').textContent=currentUser.name;
      $('#team-name-dialog').close();
      render();
      toast('Nome da equipe atualizado.');
    } catch(error){toast(error.message);}
    finally{button.disabled=false;}
  };
  $("#invite-form").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const result = await api(
        "/api/invites",
        Object.fromEntries(new FormData(e.target)),
      );
      showInvite(result.path);
      toast("Convite criado. Compartilhe o link individual.");
    } catch (err) {
      toast(err.message);
    }
  };
  $("#copy-invite").onclick = async () => {
    try {
      await navigator.clipboard.writeText($("#invite-link").value);
      toast("Link copiado.");
    } catch {
      $("#invite-link").select();
      toast("Selecione e copie o link.");
    }
  };
  document.querySelectorAll("[data-toggle-user]").forEach(
    (b) =>
      (b.onclick = async () => {
        const user = teamUsers.find((u) => u.id === b.dataset.toggleUser);
        try {
          await api("/api/team/update", { id: user.id, active: !user.active });
          teamUsers = (await api("/api/team")).users;
          render();
          toast("Acesso atualizado.");
        } catch (e) {
          toast(e.message);
        }
      }),
  );
  document.querySelectorAll("[data-reset-user]").forEach(
    (b) =>
      (b.onclick = async () => {
        try {
          const result = await api("/api/team/reset", {
            id: b.dataset.resetUser,
          });
          showInvite(result.path);
          toast("Link de redefinição criado. Válido por uma hora.");
        } catch (e) {
          toast(e.message);
        }
      }),
  );
}
function reportsView() {
  const totals=workspaceState.stats;const selected={length:totals.total};
  const profiles=[...(systemStatus.lead_profiles || ["Lojista","Revenda","Consumidor Final"]),""];
  const profileRows=profiles.filter(p=>!profileFilter || (profileFilter==="__pending__"?!p:p===profileFilter)).map(profile=>{
    const metric=totals.profiles.find(row=>row.profile===profile)||{total:0,open:0,won:0,open_value:0,won_value:0};
    const sold=totals.sales.profiles.find(row=>row.profile===profile)||{count:0,value:0};
    return `<tr data-profile-summary="${esc(profile || "pending")}"><td>${profileTag(profile)}</td><td>${metric.total}</td><td>${metric.open}</td><td>${money(metric.open_value)}</td><td>${sold.count}</td><td>${money(sold.value)}</td></tr>`;
  }).join("");
  return `<div class="panel"><h3>Resultados por perfil</h3><p>Compare os leads, oportunidades abertas e vendas de cada perfil. O período de vendas usa a data do fechamento; a próxima chamada é independente. Todas as vendas pertencem à responsável atual pelo lead.</p><p>Período: <strong>${esc(totals.sales.label)}</strong> · Acumulado: <strong>${money(totals.sales.all_value)}</strong>${totals.sales.undated_count?` · ${totals.sales.undated_count} venda(s) antiga(s) aguardam confirmação da data`:""}</p><div class="table-wrap"><table><thead><tr><th>PERFIL</th><th>LEADS</th><th>OPORTUNIDADES ABERTAS</th><th>VALOR EM NEGOCIAÇÃO</th><th>VENDAS NO PERÍODO</th><th>VALOR VENDIDO</th></tr></thead><tbody>${profileRows}</tbody></table></div></div><div class="grid-two automation-panel"><div class="panel"><h3>Distribuição no funil</h3>${stages.map((stage,i)=>{const count=(totals.stages[stage]?.total||0);return `<div class="report-row"><span>${esc(stage)}</span><div class="bar"><div style="width:${selected.length?count/selected.length*100:0}%;background:${colors[i]}"></div></div><strong>${count}</strong></div>`;}).join("")}</div><div class="panel"><h3>Origem dos contatos</h3>${totals.sources.map(({source,total:count})=>{return `<div class="report-row"><span>${esc(source)}</span><strong>${count}</strong></div>`;}).join("") || "<p>Os dados aparecerão após o primeiro lead.</p>"}</div></div>`;
}
function teamTransitionNotice() {
  const state=systemStatus.team_transition;
  if(!state) return "";
  if(state.state==="done") return `<p>Carteira da Grasi transferida: <strong>${Number(state.transferred?.maria||0)} para Maria</strong> e <strong>${Number(state.transferred?.chai||0)} para Chai</strong>. Perdidos preservados. Acesso da Grasi desativado.</p>`;
  return `<p class="location-warning">Transferência da carteira pendente: ${esc(state.reason||"confira Chai e Maria.")}${state.access_revoked?" Acesso da Grasi já desativado.":""}</p>`;
}
function settingsView() {
  const a=systemStatus.automation || {enabled:false,assignment_mode:"regional",regional_owners:{}};
  const people=teamUsers.filter(u=>u.active);
  const select=(group,label)=>`<label>${label}<select name="${group}"><option value="">Selecione a conta da equipe</option>${people.map(u=>`<option value="${esc(u.id)}" ${a.regional_owners?.[group]===u.id?"selected":""}>${esc(u.name)}</option>`).join("")}</select></label>`;
  return `<div class="panel"><h3>Entrada automática somente por anúncios</h3><p>Novos leads entram quando a Meta envia a identificação de um anúncio para o WhatsApp oficial <strong>+55 (54) 3443-6405</strong>. Conversas comuns e o texto “vim do anúncio” não criam novos cards. As próximas mensagens de um lead já identificado continuam no histórico. Para uma indicação ou outro cliente, use <strong>Nova oportunidade</strong>: a origem será Manual, com atendimento humano e recebimento das próximas mensagens apenas desse número.</p><p>Os cadastros anteriores à atualização são preservados. Um link comum para o WhatsApp pode não trazer identificação de anúncio; valide a entrada pelo anúncio publicado.</p></div><div class="panel automation-panel"><h3>Primeiro atendimento automático</h3><p>O assistente oferece um menu no WhatsApp com Lojista, Revenda e Consumidor Final. O cliente toca em Selecionar perfil para escolher, ou escreve sua resposta. Depois, pergunta apenas os dados que faltam: cidade e UF. Entende uso próprio, intenção de começar a revender e interesse em marca própria, sem exigir respostas por número. As respostas confirmadas são salvas na ficha e no mapa. O assistente aproveita as informações da conversa e pede apenas o que falta. Se o município tiver uma única correspondência no Brasil, a UF é preenchida automaticamente. Se houver cidades com o mesmo nome em estados diferentes, pergunta só o estado. Também responde a dúvidas comuns sem inventar valores, prazos ou disponibilidade. O atendimento é executado no próprio servidor, sem API de IA paga. Não repete a apresentação em mensagens de continuação.</p>${currentUser.role==="admin"?`<div id="team-transition-status">${teamTransitionNotice()}</div><form id="automation-form"><label class="check-option"><input type="checkbox" name="enabled" ${a.enabled?"checked":""}>Ativar o roteiro para leads de anúncios</label><label>Distribuição após qualificar<select name="assignment_mode"><option value="regional" ${a.assignment_mode==="regional"?"selected":""}>Por perfil · Chai / Maria</option><option value="manual" ${a.assignment_mode==="manual"?"selected":""}>Escolher manualmente no card</option></select></label><div class="detail-grid">${select("chai","Chai · Todos os Lojistas e Revendas")}${select("maria","Maria · Todos os Consumidores Finais")}</div><p><strong>White Label / Private Label / PL / WL → Willian (administrador original).</strong> Antes de encaminhar, pergunta marca e volume mensal e registra nas Observações. Esses dados são opcionais: se a cliente não souber ou não responder em 15 minutos após a pergunta, encaminha com os dados disponíveis. O nome de quem atenderá não é enviado ao cliente.</p><p>Todos os novos consumidores finais vão para Maria, exceto as cidades com revendedor parceiro exclusivo. Lojistas e revendas vão para Chai. Selecione as duas contas ativas. A carteira anterior da Grasi é transferida uma única vez: Lojistas/Revendas para Chai e os demais para Maria; Perdidos ficam preservados. Cada atendente acessa apenas seus leads.</p><div class="dialog-actions"><button class="primary">Salvar primeiro atendimento</button></div></form>`:`<p>Roteiro: <strong>${a.enabled?"Ativado":"Desativado"}</strong>. Um administrador configura o atendimento automático e a distribuição.</p>`}<p>Sem resposta, faz até quatro retomadas: 20 minutos, 3 horas, 8 horas e 23h50 após a última mensagem do cliente. Os textos variam e pedem apenas o dado pendente. Uma resposta reinicia a sequência para os dados pendentes. Qualificar ou atribuir não muda a coluna do lead. Ao assumir ou enviar pelo CRM, a equipe pausa o roteiro. Pedidos para parar são respeitados. Após 24 horas sem resposta a uma pergunta enviada pelo assistente, move o lead ainda não assumido para Perdido e registra Sem Resposta nas Observações, inclusive se uma indisponibilidade interrompeu as retomadas. Falhas de envio e intervenções da equipe não recebem esse encerramento. Uma nova resposta pode reabrir apenas um encerramento automático que não tenha sido alterado pela equipe. Fora da janela de 24 horas, não envia novas mensagens.</p></div><div class="panel automation-panel"><h3>Acesso da equipe</h3><p>Endereço do CRM: <a href="${esc(systemStatus.team_url || location.origin)}">${esc(systemStatus.team_url || location.origin)}</a></p><p>Gere um convite individual em <strong>Equipe</strong>. Cada pessoa cria sua senha e acessa pelo navegador na rede da empresa. Cada atendente vê e edita somente suas oportunidades. O administrador vê todas, inclusive as sem responsável.</p><p>Credenciais de envio: ${systemStatus.sending_configured?"configuradas":"pendentes"}. Recebimento: ${systemStatus.webhook_configured?"configurado":"pendente"}.</p></div>`;
}
function bindAutomation() {
  const form=$("#automation-form");
  if(!form) return;
  form.onsubmit=async(e)=>{
    e.preventDefault();
    const fields=new FormData(form);
    try {
      const result=await api("/api/automation",{enabled:form.elements.enabled.checked,assignment_mode:fields.get("assignment_mode"),regional_owners:{chai:fields.get("chai"),maria:fields.get("maria")}});
      systemStatus.automation=result.automation;
      systemStatus.team_transition=result.team_transition;
      const notice=$("#team-transition-status");if(notice)notice.innerHTML=teamTransitionNotice();
      toast("Primeiro atendimento salvo.");
    } catch(err) {toast(err.message);}
  };
}
function statusLabel(status) {
  return (
    {
      queued: "Aguardando envio",
      sending: "Enviando",
      cancelled: "Cancelada · equipe assume",
      pending: "Em processamento",
      accepted: "Aceita pela Meta",
      sent: "Enviada",
      delivered: "Entregue",
      read: "Lida",
      failed: "Falhou",
      uncertain: "Sem confirmação",
    }[status] || status
  );
}
function sendView(c) {
  if (!systemStatus.sending_configured)
    return '<p class="send-info">O envio de mensagens estará disponível após conectar a conta oficial do WhatsApp.</p>';
  const last = Math.max(c.latest_incoming_at||0,c.messages
    .filter((m) => m.direction === "in" && m.channel === "meta")
    .reduce((a, m) => Math.max(a, m.created), 0));
  if (Date.now() / 1000 - last >= 86400)
    return '<p class="send-info">Janela de atendimento encerrada. Aguarde nova mensagem do cliente para responder por texto. Templates ainda não estão disponíveis.</p>';
  return `<form id="send-form"><label>Responder pelo WhatsApp<textarea name="body" required maxlength="4096" placeholder="Escreva a mensagem para o cliente."></textarea></label><p>Esta mensagem será enviada ao WhatsApp do contato pela conta conectada.</p><div class="dialog-actions"><button class="primary">Enviar pelo WhatsApp</button></div></form>`;
}
function bindSend(c) {
  const form = $("#send-form");
  if (!form) return;
  const requestId = requestKey();
  form.onsubmit = async (e) => {
    e.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const response = await api("/api/send", {
        id: c.id,
        body: form.elements.body.value,
        request_id: requestId,
      });
      await load();
      detail(c.id);
      toast(
        response.status === "accepted"
          ? "Mensagem aceita pela Meta."
          : "Situação do envio: " + statusLabel(response.status),
      );
    } catch (err) {
      toast(err.message);
      await load();
      button.disabled = false;
    }
  };
}
function auditEventsView(events) {
  return events?.length?events.map(a=>`<div><strong>${esc(a.actor)}</strong> · ${esc(a.action)}<small>${date(a.created)}</small>${auditDetails(a.details)}</div>`).join(''):'<p>As próximas alterações serão registradas aqui.</p>';
}
function auditView(c) {
  return `<h3>Atividade da equipe</h3><div class="activity">${auditEventsView(c.audit)}</div>${c.audit_cursor?'<button type="button" class="secondary" id="older-audit">Ver atividades anteriores</button>':''}`;
}
function auditDetails(raw) {
  let details;
  try {
    details = JSON.parse(raw);
  } catch {
    return "";
  }
  return Object.entries(details)
    .filter(
      ([k, v]) => k !== "city_id" && v && typeof v === "object" && "antes" in v,
    )
    .map(
      ([k, v]) =>
        `<p>${esc({ stage: "Etapa", owner: "Responsável", value: "Valor", note: "Observação", city: "Cidade", state: "Estado", instagram: "Instagram", city_id: "Município" }[k] || k)}: ${esc(v.antes)} → ${esc(v.depois)}</p>`,
    )
    .join("");
}

// getRandomValues works on a private HTTP LAN address, where randomUUID may be unavailable.
function requestKey() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
}

function locationInputs(c = {}, required = true) {
  const marker=required?'<span class="required">*</span>':'(opcional)', attribute=required?'required':'';
  return `<label>Estado / UF ${marker}<select name="state_picker" data-location-state ${attribute}><option value="">Selecione o estado</option>${states.map((s) => `<option value="${s}" ${s === c.state ? "selected" : ""}>${s}</option>`).join("")}</select></label><label>Cidade ${marker}<select name="city_id" data-location-city ${attribute} ${!c.state ? "disabled" : ""}><option value="">Selecione a cidade</option>${cities
    .filter((city) => city.state === c.state)
    .map(
      (city) =>
        `<option value="${city.id}" ${city.id === c.city_id ? "selected" : ""}>${esc(city.name)}</option>`,
    )
    .join("")}</select></label>`;
}
function bindLocationFields(container) {
  const state = container.querySelector("[data-location-state]"),
    city = container.querySelector("[data-location-city]");
  state.onchange = () => {
    city.disabled = !state.value;
    city.innerHTML =
      '<option value="">Selecione a cidade</option>' +
      cities
        .filter((c) => c.state === state.value)
        .map((c) => `<option value="${c.id}">${esc(c.name)}</option>`)
        .join("");
  };
}
function mapView() {
  return `<div class="toolbar map-toolbar"><div class="toolbar-title">Onde estão seus clientes<span>Pins na sede do município; não representam o endereço exato.</span></div><div class="map-filters"><select id="map-state" aria-label="Filtrar mapa por estado"><option value="">Todos os estados</option>${states.map((s) => `<option ${s === mapState ? "selected" : ""}>${s}</option>`).join("")}</select><button class="secondary" id="fit-map">Enquadrar pins</button></div></div><div class="map-layout"><section class="map-canvas-wrap"><div id="lead-map" aria-label="Mapa geográfico dos leads"></div><div id="map-status" role="status">Mapa por município · carregando cartografia</div></section><section class="panel map-summary"><p class="eyebrow">COBERTURA COMERCIAL</p><h3 id="map-count">Localizando clientes</h3><p id="map-pending-count"></p><div id="map-city-list"></div><div id="map-pending-list"></div></section></div><p class="map-footnote">A cidade é selecionada de um catálogo de municípios brasileiros. Contatos e nomes não são enviados a serviços de geocodificação. O mapa inicia com cartografia local. Para ver ruas, use o seletor de camadas no canto superior direito; essa opção depende do OpenStreetMap e de internet.</p>`;
}
async function initMap() {
  if (!window.L) {
    $("#lead-map").textContent =
      "Não foi possível carregar o mapa. Recarregue a página.";
    return;
  }
  const instance = L.map("lead-map", { scrollWheelZoom: true }).setView(
    [-14.2, -51.9],
    4,
  );
  leadMap = instance;
  mapSignature = "";
  const localBase = L.layerGroup().addTo(instance);
  pinLayer = L.layerGroup().addTo(instance);
  const tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    referrerPolicy: "strict-origin-when-cross-origin",
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
  });
  const tileStatus = () => {
    if (leadMap === instance && $("#map-status"))
      $("#map-status").textContent = "OpenStreetMap · pins por município";
  };
  let unavailable = false;
  tiles.on("load", () => {
    if (!unavailable) tileStatus();
  });
  tiles.on("tileerror", () => {
    if (leadMap !== instance || unavailable) return;
    unavailable = true;
    if (instance.hasLayer(tiles)) instance.removeLayer(tiles);
    if (!instance.hasLayer(localBase)) localBase.addTo(instance);
    if (leadMap === instance && $("#map-status"))
      $("#map-status").textContent =
        "Limites estaduais locais · camada de ruas indisponível";
  });
  instance.on("baselayerchange", event => {
    if(leadMap!==instance)return;
    if(event.layer===tiles){unavailable=false;$("#map-status").textContent="Carregando ruas · OpenStreetMap";}
    else $("#map-status").textContent="Mapa local · municípios e limites estaduais";
  });
  try {
    if (!boundaryData) {
      const response = await fetch("/data/brazil-states.geojson");
      if (!response.ok) throw Error("Cartografia indisponível");
      boundaryData = await response.json();
    }
    if (leadMap !== instance) return;
    const outline = L.geoJSON(boundaryData, {
      style: {
        color: "#819cbe",
        weight: 1,
        fillColor: "#eaf1f8",
        fillOpacity: 0.35,
      },
      onEachFeature: (feature, layer) =>
        layer.bindTooltip(feature.properties.sigla, { permanent: true, direction: "center", className: "state-label" }),
    }).addTo(instance);
    outline.bringToBack();
    L.control
      .layers(
        { "Mapa local": localBase, "Ruas · OpenStreetMap": tiles },
        { "Limites estaduais": outline },
        { collapsed: true },
      )
      .addTo(instance);
  } catch {
    if (leadMap === instance)
      toast(
        "Limites estaduais não carregaram. Verifique a instalação dos arquivos de dados.",
      );
  }
  if (leadMap !== instance) return;
  $("#map-status").textContent="Mapa local · municípios e limites estaduais";
  $("#map-state").onchange = (e) => {
    mapState = e.target.value;
    refreshPins(true);
  };
  $("#fit-map").onclick = () => refreshPins(true);
  refreshPins(true);
  requestAnimationFrame(() => instance.invalidateSize());
}
function refreshPins(fit = false) {
  if(!workspaceReady()||!leadMap||!pinLayer)return;
  const signature=JSON.stringify([workspaceETag,mapState,stageFilter,ownerFilter,profileFilter]);
  if(!fit&&signature===mapSignature)return;
  mapSignature=signature;pinLayer.clearLayers();
  const groups=new Map((workspaceState.map_groups||[]).map(c=>[c.city_id,c])),bounds=[];
  for(const c of groups.values()) {
    const label=c.city+' / '+c.state;
    const icon=L.divIcon({className:'lead-pin-wrap',html:`<div class="lead-pin"><span>${c.total}</span></div>`,iconSize:[36,44],iconAnchor:[18,43]});
    const marker=L.marker([c.latitude,c.longitude],{icon,title:label+' · '+c.total+' lead(s)'}).addTo(pinLayer);
    const popup=document.createElement('div');popup.className='city-popup';
    const heading=document.createElement('strong');heading.textContent=label;popup.append(heading);
    const note=document.createElement('p');note.textContent=c.total+' lead(s) neste município';popup.append(note);
    const members=document.createElement('div');popup.append(members);
    const show=async(page=0)=>{
      members.textContent='Carregando contatos…';
      try {
        const params=workspaceParams();params.set('view','contacts');params.set('city',c.city_id);params.set('exclude_lost','1');params.set('page',page);
        const data=await api('/api/workspace?'+params);members.innerHTML='';
        for(const contact of data.contacts){const button=document.createElement('button');button.className='popup-lead';button.textContent=contact.name+' · '+boardStage(contact);button.onclick=()=>detail(contact.id);members.append(button);}
        const pagination=data.pages.list;
        if(pagination.page>0){const previous=document.createElement('button');previous.textContent='‹ Anteriores';previous.onclick=()=>show(page-1);members.append(previous);}
        if((pagination.page+1)*pagination.size<pagination.total){const next=document.createElement('button');next.textContent='Próximos ›';next.onclick=()=>show(page+1);members.append(next);}
      }catch(e){members.textContent=e.message;}
    };
    marker.bindPopup(popup,{maxWidth:320});marker.on('popupopen',()=>show());
    marker.bindTooltip(label,{permanent:groups.size<=12,direction:'top',offset:[0,-36],className:'map-city-label'});
    bounds.push([c.latitude,c.longitude]);
  }
  $('#map-count').textContent=(workspaceState.map_total||0)+' lead(s) em '+groups.size+' cidade(s)';
  const pending=workspaceState.pending_total||0;
  $('#map-pending-count').textContent=pending?pending+' contato(s) ainda precisam de cidade/UF.':'Todos os contatos têm cidade e estado preenchidos.';
  $('#map-city-list').innerHTML=[...groups.values()].slice(0,100).map(c=>`<button class="map-city" data-city="${c.city_id}"><span>${esc(c.city)} / ${esc(c.state)}</span><b>${c.total}</b></button>`).join('')||'<p>Nenhum lead localizado para este filtro.</p>';
  if(groups.size>100)$('#map-city-list').insertAdjacentHTML('beforeend','<p>Use os filtros de estado e etapa para refinar a lista. Todos os municípios estão no mapa.</p>');
  $('#map-pending-list').innerHTML=pending?`<h4>Localização pendente</h4>${contacts.map(c=>`<button class="pending-lead" data-pending="${c.id}">${esc(c.name)}<small>Preencher cidade / UF</small></button>`).join('')}${workspacePager('pending')}`:'';
  document.querySelectorAll('[data-city]').forEach(b=>b.onclick=()=>{const c=groups.get(b.dataset.city);leadMap.setView([c.latitude,c.longitude],9);});
  document.querySelectorAll('[data-pending]').forEach(b=>b.onclick=()=>detail(b.dataset.pending));
  bindWorkspacePages();
  if(fit&&bounds.length)leadMap.fitBounds(bounds,{padding:[45,45],maxZoom:8,animate:false});
  else if(fit)leadMap.setView([-14.2,-51.9],4);
}

document.addEventListener("visibilitychange",()=>{if(!document.hidden&&currentUser)load();});
