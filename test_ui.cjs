const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const temp = fs.mkdtempSync(path.join(os.tmpdir(), "saisblue-ui-"));
const secret = crypto.randomBytes(24).toString("hex");
const base = "http://127.0.0.1:3001";
let server, browser;
async function login(page, email, password) {
  await page.goto(base + "/login");
  await page.locator("[name=email]").fill(email);
  await page.locator("[name=password]").fill(password);
  await page.getByRole("button", { name: "Entrar", exact: true }).click();
  await page.locator("body[data-auth=ready]").waitFor();
}
(async () => {
  server = spawn(
    path.join(__dirname, ".venv/bin/python"),
    [
      "-c",
      `
import os,time,io,json
from server import app,database,password,start_automation_worker
from waitress import serve
counter=0
def fake_sender(req,timeout):
 global counter
 counter+=1
 return io.BytesIO(json.dumps({'messages':[{'id':'fixture-out-'+str(counter)}]}).encode())
app.config['META_SENDER']=fake_sender
app.config['ACCESS_URL']=''
with database(app) as db:
 db.execute('INSERT INTO users VALUES(?,?,?,?,?,1,?)',('admin-test','admin@example.test','Admin de demonstração',password(os.environ['TEST_PASSWORD']),'admin',time.time()))
 db.execute('INSERT INTO users VALUES(?,?,?,?,?,1,?)',('maria-test','maria@example.test','maria@example.test',password(os.environ['TEST_PASSWORD']),'member',time.time()))
 db.execute('INSERT INTO users VALUES(?,?,?,?,?,0,?)',('grasi-former','former@example.test','Grasi',password(os.environ['TEST_PASSWORD']),'member',time.time()))
 db.execute('INSERT INTO crm_settings VALUES(?,?)',('grasi_team_transition_20261209',json.dumps({'state':'done','access_revoked':True,'source_id':'grasi-former','source_name':'Grasi','transferred':{'chai':0,'maria':0}})))
start_automation_worker(app)
serve(app,host='127.0.0.1',port=3001,threads=4)
`,
    ],
    {
      cwd: __dirname,
      env: {
        ...process.env,
        CRM_DB: path.join(temp, "crm.db"),
        TEST_PASSWORD: secret,
        APP_ENV: "development",
        APP_URL: base,
        ALLOW_SIMULATION: "1",
        META_APP_SECRET: "ui-fixture-secret",
        META_VERIFY_TOKEN: "ui-fixture-verify",
        META_ACCESS_TOKEN: "ui-fixture-token",
        META_PHONE_NUMBER_ID: "ui-fixture-phone",
      },
      stdio: ["ignore", "ignore", "pipe"],
    },
  );
  server.stderr.on("data", (d) => process.stderr.write(d));
  for (let i = 0; i < 80; i++) {
    try {
      if ((await fetch(base + "/healthz")).ok) break;
    } catch {}
    await new Promise((r) => setTimeout(r, 100));
  }
  browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
    args: ["--no-sandbox"],
  });
  const a = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
    }),
    b = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  const admin = await a.newPage(),
    member = await b.newPage();
  const errors = [];
  for (const p of [admin, member])
    p.on("pageerror", (e) => errors.push(e.message));
  await member.addInitScript(()=>{
    window.__alertToneStarts=0;
    if(window.OscillatorNode) {
      const original=OscillatorNode.prototype.start;
      OscillatorNode.prototype.start=function(...args){window.__alertToneStarts++;return original.apply(this,args);};
    }
  });
  await member.goto(base + "/");
  await member.waitForURL(url=>url.pathname==="/login");
  await login(admin, "admin@example.test", secret);
  await admin.locator("#release-version").filter({hasText:"2026.12.16.1"}).waitFor();
  assert.equal(await admin.locator("#new-contact").isVisible(), true);
  const appManifest=await admin.evaluate(async()=>(await fetch('/manifest.webmanifest')).json());
  assert.equal(appManifest.display,'standalone');
  assert.equal(appManifest.scope,'/');
  await admin.evaluate(()=>navigator.serviceWorker.ready);
  const publicCache=await admin.evaluate(async()=>{
    const cache=await caches.open('saisblue-public-v1');
    await fetch('/api/contacts');
    return (await cache.keys()).map(r=>new URL(r.url).pathname).sort();
  });
  assert.deepEqual(publicCache,['/brand/app-icon.png','/offline.html']);

  assert.equal(await admin.locator('.column[data-stage="Proposta enviada"]').count(),0);
  await admin.evaluate(() => document.fonts.load("400 14px Montserrat"));
  assert.equal(await admin.locator(".brand-asset img").evaluate(img => img.complete && img.naturalWidth > 0), true);
  assert.match(await admin.evaluate(() => requestKey()), /^[a-f0-9]{32}$/);
  await admin.locator("[data-view=team]").click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('[data-rename-user="maria-test"]').click();
  await admin.locator('#team-name-form [name=team_name]').fill('Maria Bresolin');
  await admin.getByRole('button',{name:'Salvar nome da equipe',exact:true}).click();
  await admin.getByRole('status').filter({hasText:'Nome da equipe atualizado.'}).waitFor();
  await admin.getByRole('cell',{name:'Maria Bresolin',exact:true}).waitFor();
  assert.equal((await admin.evaluate(async()=>(await api('/api/team')).users.find(u=>u.id==='maria-test'))).email,'maria@example.test');
  await admin.locator("#invite-form [name=email]").fill("vendas@example.test");
  await admin.getByRole("button", { name: "Gerar convite" }).click();
  await admin.locator("#invite-result:not([hidden])").waitFor();
  const invite = await admin.locator("#invite-link").inputValue();
  await member.goto(invite);
  await member.locator("[name=name]").fill("Vendedora de demonstração");
  await member.locator("[name=password]").fill(secret);
  await member.getByRole("button", { name: "Ativar meu acesso" }).click();
  await member.locator("body[data-auth=ready]").waitFor();
  assert.equal(await member.locator('#owner-filter').isHidden(),true);
  assert.equal(await member.locator('#trash-nav').isHidden(),true);
  await member.getByRole('button',{name:'Avisos de oportunidades',exact:true}).click();
  await member.getByRole('button',{name:'Ativar avisos com som',exact:true}).click();
  await member.getByRole('status').filter({hasText:'Avisos com som ativados.'}).waitFor();
  const initialTones=await member.evaluate(()=>window.__alertToneStarts);
  assert.equal(initialTones,2);
  await member.getByRole('button',{name:'Fechar avisos',exact:true}).click();
  await admin.locator("[data-view=pipeline]").click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('#owner-filter').isVisible(),true);
  await admin.getByRole("button", { name: "Simular lead do anúncio" }).click();
  await admin.locator("[name=name]").fill("Cliente de demonstração");
  await admin.locator("[name=phone]").fill("5511999991234");
  await admin.locator("[name=state_picker]").selectOption("RS");
  await admin.locator("[name=city_id]").selectOption("4302105");
  await admin
    .locator("[name=instagram]")
    .fill("https://www.instagram.com/saisblue/");
  await admin
    .locator("[name=body]")
    .fill("Olá, vi o anúncio da Sais Blue. Quero saber mais!");
  await admin.getByRole("button", { name: "Adicionar ao CRM" }).click();
  assert.equal((await member.evaluate(async()=> (await api('/api/contacts')).contacts)).length,0);
  await admin.evaluate(async()=>{
    const row=(await api('/api/contacts')).contacts.find(c=>c.name==='Cliente de demonstração');
    const person=(await api('/api/team')).users.find(u=>u.email==='vendas@example.test');
    await api('/api/update',{id:row.id,revision:row.revision,owner_id:person.id});
    await load();
  });
  await admin
    .locator(".card")
    .filter({ hasText: "Cliente de demonstração" })
    .locator(".card-top").click();
  await member
    .locator(".card")
    .filter({ hasText: "Cliente de demonstração" })
    .waitFor({ timeout: 15000 });
  const firstAlert=member.locator('[data-notification-popup]').filter({hasText:'Cliente de demonstração'});
  await firstAlert.waitFor({timeout:15000});
  assert.ok((await member.evaluate(()=>window.__alertToneStarts))>initialTones);
  await firstAlert.getByRole('button',{name:'Ver oportunidade',exact:true}).click();
  await member.locator('#detail h2').filter({hasText:'Cliente de demonstração'}).waitFor();
  await member.locator('#notification-count').waitFor({state:'hidden'});
  const noticeId=await member.evaluate(async()=>(await api('/api/notifications')).notifications[0].id);
  const deeplink=await b.newPage();
  await deeplink.goto(base+'/?notice='+noticeId);
  await deeplink.locator('#detail h2').filter({hasText:'Cliente de demonstração'}).waitFor();
  await deeplink.close();
  const freshContext=await browser.newContext();
  const afterLogin=await freshContext.newPage();
  await afterLogin.goto(base+'/?notice='+noticeId);
  await afterLogin.waitForURL(url=>url.pathname==='/login');
  assert.equal(new URL(afterLogin.url()).searchParams.get('next'),'/?notice='+noticeId);
  await afterLogin.locator('[name=email]').fill('vendas@example.test');
  await afterLogin.locator('[name=password]').fill(secret);
  await afterLogin.getByRole('button',{name:'Entrar',exact:true}).click();
  await afterLogin.locator('#detail h2').filter({hasText:'Cliente de demonstração'}).waitFor();
  await afterLogin.locator('#close-detail').click();
  await afterLogin.getByRole('button',{name:'Avisos de oportunidades',exact:true}).click();
  await afterLogin.locator('#phone-push-status').filter({hasText:'endereço HTTPS'}).waitFor();
  assert.equal(await afterLogin.locator('#enable-phone-push').isDisabled(),true);
  await freshContext.setOffline(true);
  await afterLogin.goto(base+'/');
  await afterLogin.getByRole('heading',{name:'Vamos reconectar.'}).waitFor();
  assert.equal(await afterLogin.locator('.card').count(),0);
  await freshContext.close();

  const tonesAfterAlert=await member.evaluate(()=>window.__alertToneStarts);
  await member.evaluate(async()=>{await refreshNotifications();await refreshNotifications();});
  assert.equal(await member.evaluate(()=>window.__alertToneStarts),tonesAfterAlert);
  assert.equal(await member.locator('#delete-contact').count(),0);
  await member.getByRole('button',{name:'Editar nome',exact:true}).click();
  await member.locator('#contact-name-form [name=contact_name]').fill('Cliente com nome confirmado');
  await member.getByRole('button',{name:'Salvar nome',exact:true}).click();
  await member.locator('#detail h2').filter({hasText:'Cliente com nome confirmado'}).waitFor();
  assert.equal(await member.locator('#contact-name-form').isHidden(),true);

  const whatsappLink=member.getByRole('link',{name:'Chamar no WhatsApp',exact:true});
  assert.equal(await whatsappLink.getAttribute('href'),'https://wa.me/5511999991234');
  assert.equal(await whatsappLink.getAttribute('target'),'_blank');
  assert.match(await whatsappLink.getAttribute('rel'),/noopener/);
  await b.route('https://wa.me/**',route=>route.fulfill({contentType:'text/html',body:'WhatsApp navigation fixture'}));
  const whatsappPopup=b.waitForEvent('page');
  await whatsappLink.click();
  const chatPage=await whatsappPopup;
  await chatPage.waitForURL('https://wa.me/5511999991234');
  await chatPage.close();
  await b.unroute('https://wa.me/**');
  await member.locator("[name=stage]").selectOption("Em atendimento");
  await member.locator("[name=value]").fill("2500");
  await member.getByRole("button", { name: "Salvar oportunidade" }).click();
  await member.getByText("Oportunidade atualizada.", { exact: true }).waitFor();
  // Admin's old open form must not overwrite the member's update.
  await admin.locator("[name=stage]").selectOption("Negociação");
  await admin.getByRole("button", { name: "Salvar oportunidade" }).click();
  await admin
    .getByRole("status")
    .filter({ hasText: "atualizado por outra pessoa" })
    .waitFor();
  await admin.getByRole("button", { name: "Recarregar card" }).click();
  await admin.waitForFunction(
    () => document.querySelector("[name=stage]")?.value === "Em atendimento",
  );
  await member
    .locator("#note-form [name=body]")
    .fill("Demonstração: retornar ao cliente.");
  await member.getByRole("button", { name: "Adicionar nota" }).click();
  await member
    .locator(".message.note")
    .filter({ hasText: "Demonstração: retornar" })
    .waitFor();
  await member
    .locator(".activity")
    .getByText("Vendedora de demonstração", { exact: true })
    .first()
    .waitFor();
  await member.screenshot({
    path: __dirname + "/preview-card.png",
    fullPage: true,
  });
  await member.locator("#close-detail").click();
  await member.reload();
  await member
    .locator('.column[data-stage="Em atendimento"] .card')
    .waitFor();
  await member.screenshot({ path: __dirname + "/preview.png", fullPage: true });
  await member.locator("[data-view=team]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member
    .getByText("Você acessa somente suas oportunidades.", { exact: true })
    .waitFor();
  assert.equal(await member.locator("#invite-form").count(), 0);
  assert.equal(await member.locator('[data-rename-user]').count(),0);
  await member.locator("[data-view=contacts]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member
    .getByRole("cell", { name: "Cliente com nome confirmado", exact: true })
    .waitFor();
  await member.locator("[data-view=inbox]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator(".inbox-item").first().waitFor();
  // The map groups clients in the same municipality and keeps unlocated leads visible.
  await admin.evaluate(async () => {
    await api("/api/simulate", {
      name: "Segundo cliente de Bento",
      body: "Mensagem de anúncio",
      phone: "5554999990001",
      city_id: "4302105",
      instagram: "@cliente_bento",
    });
    await api("/api/simulate", {
      name: "Cliente de São Paulo",
      body: "Mensagem de anúncio",
      phone: "5511999990002",
      city_id: "3550308",
    });
    await api("/api/simulate", {
      name: "Lead sem localização",
      phone: "5521999990003",
      body: "Vim do anúncio",
    });
    const person=(await api('/api/team')).users.find(u=>u.email==='vendas@example.test');
    for(const row of (await api('/api/contacts')).contacts.filter(c=>c.owner_id!==person.id)) {
      if(row.city_id) await api('/api/update',{id:row.id,revision:row.revision,owner_id:person.id});
      else await api('/api/claim',{id:row.id,revision:row.revision,owner_id:person.id});
    }
  });
  const mapRequests=[];
  await member.route('https://tile.openstreetmap.org/**',async route=>{
    mapRequests.push(route.request().headers());
    await route.fulfill({status:403,body:'Blocked provider fixture'});
  });
  await member.reload();
  await member.locator("[data-view=map]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member
    .locator("#map-count")
    .filter({ hasText: "3 lead(s) em 2 cidade(s)" })
    .waitFor();
  assert.equal(await member.locator(".lead-pin").count(), 2);
  assert.equal(mapRequests.length,0,'Default map must not depend on external tiles');
  await member.locator('.leaflet-control-layers').hover();
  await member.getByText('Ruas · OpenStreetMap',{exact:true}).click();
  await member.locator('#map-status').filter({hasText:'camada de ruas indisponível'}).waitFor();
  assert.ok(mapRequests.length>0);
  assert.ok(mapRequests.every(headers=>headers.referer===base+'/'),'Only the app origin should be sent as Referer');
  assert.equal(await member.locator('.lead-pin').count(),2,'Provider failure must preserve lead pins');
  await member.locator(".lead-pin").filter({ hasText: "2" }).click();
  await member
    .locator(".city-popup")
    .getByRole("button", { name: "Segundo cliente de Bento · Novo contato" })
    .waitFor();
  await member.locator("#map-state").selectOption("RS");
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member
    .locator("#map-count")
    .filter({ hasText: "2 lead(s) em 1 cidade(s)" })
    .waitFor();
  assert.equal(await member.locator(".lead-pin").count(), 1);
  await member
    .getByRole("button", { name: "Lead sem localização Preencher cidade / UF" })
    .click();
  await member.locator(".location-warning").waitFor();
  await member.locator("[name=state_picker]").selectOption("RS");
  await member.locator("[name=city_id]").selectOption("4302105");
  await member.locator("#detail-form [name=instagram]").fill("@lead_mapeado");
  await member.getByRole("button", { name: "Salvar oportunidade" }).click();
  await member.getByText("Oportunidade atualizada.", { exact: true }).waitFor();
  assert.equal(await member.locator(".location-warning").count(), 0);
  await member.locator("#close-detail").click();
  await member.locator("#map-state").selectOption("");
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member
    .locator("#map-count")
    .filter({ hasText: "4 lead(s) em 2 cidade(s)" })
    .waitFor();
  await member.screenshot({
    path: __dirname + "/preview-map.png",
    fullPage: true,
  });
  await member.setViewportSize({ width: 390, height: 844 });
  await member.screenshot({
    path: __dirname + "/preview-map-mobile.png",
    fullPage: true,
  });
  assert.equal(
    await member.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
    false,
  );
  await member.setViewportSize({ width: 1440, height: 1000 });
  await member.locator("[data-view=reports]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.getByText("Distribuição no funil", { exact: true }).waitFor();
  await member.locator("[data-view=settings]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member
    .getByRole("heading", { name: "Primeiro atendimento automático", exact: true })
    .waitFor();
  assert.equal(await member.locator("#automation-form").count(),0);
  if(await admin.locator('#detail-dialog').isVisible()) await admin.locator('#close-detail').click();
  await admin.locator("[data-view=settings]").click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#automation-form [name=enabled]').check();
  const accounts=await admin.evaluate(async()=> (await api('/api/team')).users);
  const seller=accounts.find(u=>u.email==='vendas@example.test');
  await admin.locator('#automation-form [name=chai]').selectOption('admin-test');
  assert.equal(await admin.locator('#automation-form [name=grasi]').count(),0);
  await admin.locator('#automation-form [name=maria]').selectOption('maria-test');
  await admin.getByRole('button',{name:'Salvar primeiro atendimento'}).click();
  await admin.getByRole('status').filter({hasText:'Primeiro atendimento salvo.'}).waitFor();
  assert.equal(await admin.evaluate(()=>systemStatus.automation.regional_owners.maria),'maria-test');
  await admin.screenshot({path:__dirname+'/preview-automation.png',fullPage:true});
  let serial=0;
  async function whatsapp(body,ad=false,number='5554999997444',timestamp=Date.now()/1000) {
    const content=typeof body==='object'?{type:'interactive',interactive:body}:{type:'text',text:{body}};
    const message={id:'ui-qualification-'+(++serial),from:number,...content,timestamp:String(timestamp)};
    if(ad) message.referral={source_type:'ad',source_id:'ui-ad-fixture'};
    const raw=JSON.stringify({entry:[{changes:[{value:{metadata:{phone_number_id:'ui-fixture-phone'},contacts:[{wa_id:number,profile:{name:'Lead qualificado UI'}}],messages:[message]}}]}]});
    const signature='sha256='+crypto.createHmac('sha256','ui-fixture-secret').update(raw).digest('hex');
    const response=await fetch(base+'/webhooks/whatsapp',{method:'POST',headers:{'Content-Type':'application/json','X-Hub-Signature-256':signature},body:raw});
    assert.equal(response.status,200);
  }
  await whatsapp('Mensagem comum',false,'5554999997555');
  await whatsapp('Vim do anúncio',true);
  await admin.waitForFunction(async()=>{
    const data=await fetch('/api/contacts').then(r=>r.json());
    return data.contacts.find(c=>c.phone==='5554999997444')?.messages.some(m=>m.automation && m.status==='accepted' && m.body.includes('assistente virtual'));
  });
  await whatsapp({type:'list_reply',list_reply:{id:'saisblue:profile:reseller',title:'Revenda'}});
  await admin.waitForFunction(async()=>{
    const data=await fetch('/api/contacts').then(r=>r.json());
    return data.contacts.find(c=>c.phone==='5554999997444')?.messages.some(m=>m.automation && m.status==='accepted' && m.body.includes('De qual cidade'));
  });
  await whatsapp('Guaporé/RS');
  await admin.waitForFunction(async()=>{
    const data=await fetch('/api/contacts').then(r=>r.json());
    return data.contacts.find(c=>c.phone==='5554999997444')?.messages.some(m=>m.automation && m.status==='accepted' && m.body.includes('Seu atendimento foi registrado'));
  });
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('.card').filter({hasText:'Lead qualificado UI'}).waitFor({timeout:15000});
  await admin.locator('#profile-filter').selectOption('Revenda');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.card').count(),1);
  assert.equal(await admin.locator('.profile-tag.revenda').count(),1);
  assert.equal(await admin.locator('.card .source').count(),0);
  assert.equal(await admin.locator('.card .owner-tag').textContent(),'Admin de demonstração');
  assert.equal(await admin.locator('.card').getByText('Qualificação concluída',{exact:true}).count(),0);
  await admin.locator('.card .card-top').click();
  assert.equal(await admin.locator('#detail-form [name=lead_profile]').inputValue(),'Revenda');
  assert.equal(await admin.locator('#detail-form [name=city_id]').inputValue(),'4309407');
  assert.equal(await admin.locator('#detail-form [name=owner_id]').inputValue(),'admin-test');
  await admin.getByRole('button',{name:'Assumir atendimento',exact:true}).click();
  await admin.getByRole('status').filter({hasText:'Assistente pausado'}).waitFor();
  await admin.locator('#close-detail').click();
  await admin.locator('[data-view=reports]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.getByRole('heading',{name:'Resultados por perfil'}).waitFor();
  assert.equal(await admin.locator('[data-profile-summary]').count(),1);
  await admin.locator('#profile-filter').selectOption('');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('[data-profile-summary]').count(),5);
  await admin.screenshot({path:__dirname+'/preview-profiles.png',fullPage:true});
  await admin.locator('#profile-filter').selectOption('Lojista');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('[data-view=map]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#map-count').filter({hasText:'0 lead(s)'}).waitFor();
  await admin.locator('#profile-filter').selectOption('');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  const stored=await admin.evaluate(async()=> (await api('/api/contacts')).contacts);
  assert.equal(stored.some(c=>c.phone==='5554999997555'),false);
  await member.locator('[data-view=pipeline]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.getByRole('button',{name:'Nova oportunidade'}).click();
  const manual=member.locator('#create-form');
  await manual.locator('[name=name]').fill('Oportunidade por indicação');
  await manual.locator('[name=phone]').fill('5554999997666');
  assert.equal(await manual.locator('[name=state_picker]').getAttribute('required'),null);
  assert.equal(await manual.locator('[name=city_id]').getAttribute('required'),null);
  assert.equal(await manual.locator('[name=city_id]').isDisabled(),true);
  const cityOption=await member.evaluate(()=>cities.find(c=>c.name==='Florianópolis'&&c.state==='SC').id);
  await manual.locator('[name=lead_profile]').selectOption('Lojista');
  await manual.locator('[name=stage]').selectOption('Negociação');
  await manual.locator('[name=value]').fill('1250.50');
  await manual.locator('[name=owner_id]').selectOption({label:'Vendedora de demonstração'});
  await member.screenshot({path:__dirname+'/preview-manual-form.png',fullPage:true});
  await manual.getByRole('button',{name:'Adicionar ao CRM'}).click();
  await member.locator('#detail-dialog').getByRole('heading',{name:'Oportunidade por indicação',exact:true}).waitFor();
  assert.equal(await member.locator('#detail .source').textContent(),'Manual');
  assert.equal(await member.locator('#detail-form [name=state_picker]').inputValue(),'');
  assert.equal(await member.locator('#detail-form [name=city_id]').inputValue(),'');
  await member.locator('#detail .location-warning').waitFor();
  await member.locator('#detail-form [name=state_picker]').selectOption('SC');
  await member.locator('#detail-form [name=city_id]').selectOption(cityOption);
  const locationCompleted=member.waitForResponse(r=>r.url().endsWith('/api/update')&&r.request().method()==='POST');
  await member.getByRole('button',{name:'Salvar oportunidade',exact:true}).click();
  assert.equal((await locationCompleted).status(),200);
  await member.getByRole('status').filter({hasText:'Oportunidade atualizada.'}).waitFor();
  assert.equal(await member.locator('#detail .location-warning').count(),0);
  assert.equal(await member.locator('#detail-form [name=city_id]').inputValue(),cityOption);
  assert.equal(await member.locator('#detail-form [name=value]').inputValue(),'1250.5');
  assert.equal(await member.getByRole('link',{name:'Chamar no WhatsApp',exact:true}).getAttribute('href'),'https://wa.me/5554999997666');
  await member.locator('#close-detail').click();
  await whatsapp('Mensagem recebida do cadastro manual',false,'5554999997666');
  await member.locator('#new-contact').click();
  const duplicateForm=member.locator('#create-form');
  await duplicateForm.locator('[name=name]').fill('Nome que não deve substituir o cadastro');
  await duplicateForm.locator('[name=phone]').fill('54 9999-7666');
  await duplicateForm.locator('[name=state_picker]').selectOption('SC');
  await duplicateForm.locator('[name=city_id]').selectOption(cityOption);
  await duplicateForm.getByRole('button',{name:'Adicionar ao CRM',exact:true}).click();
  await member.locator('#create-phone-error').filter({hasText:'números duplicados'}).waitFor();
  assert.equal(await member.locator('#create-dialog').isVisible(),true);
  assert.equal(await duplicateForm.locator('[name=name]').inputValue(),'Nome que não deve substituir o cadastro');
  assert.equal(await duplicateForm.locator('[name=phone]').evaluate(el=>el.validity.customError),true);
  await duplicateForm.locator('[name=phone]').fill('55 54 99999-7007');
  assert.equal(await member.locator('#create-phone-error').isVisible(),false);
  assert.equal(await duplicateForm.locator('[name=phone]').evaluate(el=>el.validity.valid),true);
  await member.evaluate(()=>document.querySelector('#create-dialog').close());
  const manualData=await member.evaluate(async()=> (await api('/api/contacts')).contacts.find(c=>c.phone==='5554999997666'));
  assert.equal(manualData.manual_origin,1);
  assert.equal(manualData.ad_origin,0);
  assert.equal(manualData.qualification_state,'human');
  assert.equal(manualData.messages.length,1);
  assert.equal(manualData.messages[0].body,'Mensagem recebida do cadastro manual');
  await member.screenshot({path:__dirname+'/preview-manual.png',fullPage:true});
  assert.equal((await member.evaluate(async()=> (await api('/api/contacts')).contacts)).some(c=>c.phone==='5554999997444'),false);
  await admin.evaluate(async()=>{
    await api('/api/contacts',{name:'Sem responsável privado',phone:'5554999997888',city_id:'4309407',owner_id:''});
  });
  await member.evaluate(async()=>await load());
  assert.equal(await member.getByText('Sem responsável privado',{exact:true}).count(),0);
  await member.mouse.move(0,0);
  await member.locator('.card').filter({hasText:'Oportunidade por indicação'}).locator('.card-top').click();
  await admin.evaluate(async()=>{
    const row=(await api('/api/contacts')).contacts.find(c=>c.phone==='5554999997666');
    await api('/api/update',{id:row.id,revision:row.revision,owner_id:'admin-test'});
  });
  await member.evaluate(async()=>await load());
  assert.equal(await member.locator('#detail-dialog').isVisible(),false);
  assert.equal(await member.locator('#detail').textContent(),'');
  assert.equal((await member.evaluate(async()=> (await api('/api/contacts')).contacts)).some(c=>c.phone==='5554999997666'),false);
  // Admin combines stable account IDs and profiles across every opportunity view.
  await admin.evaluate(async()=>{
    const row=(await api('/api/contacts')).contacts.find(c=>c.name==='Cliente com nome confirmado');
    await api('/api/update',{id:row.id,revision:row.revision,lead_profile:'Revenda'});
    await load();
  });
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#owner-filter').selectOption(seller.id);
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#profile-filter').selectOption('Revenda');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('#owner-filter').inputValue(),seller.id);
  assert.equal(await admin.locator('.card').count(),1);
  assert.match(await admin.locator('.card').textContent(),/Cliente com nome confirmado/);
  assert.equal(await admin.locator('.card .profile-tag').textContent(),'Revenda');
  assert.equal(await admin.locator('.card .owner-tag').textContent(),'Vendedora de demonstração');
  assert.equal(await admin.locator('.card .source').count(),0);
  assert.equal((await admin.locator('.stat-number').first().textContent()).trim(),'1');
  await admin.screenshot({path:__dirname+'/preview-owner-filter.png',fullPage:true});
  await admin.locator('[data-view=contacts]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.getByRole('cell',{name:'Cliente com nome confirmado',exact:true}).count(),1);
  assert.equal(await admin.getByRole('cell',{name:'Lead qualificado UI',exact:true}).count(),0);
  await admin.locator('[data-view=inbox]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.inbox-item').count(),1);
  await admin.locator('[data-view=reports]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('[data-profile-summary=Revenda] td').nth(1).textContent(),'1');
  await admin.locator('[data-view=map]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#map-count').filter({hasText:'1 lead(s) em 1 cidade(s)'}).waitFor();
  assert.equal(await admin.locator('.lead-pin').count(),1);
  await admin.locator('#profile-filter').selectOption('Lojista');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#map-count').filter({hasText:'0 lead(s)'}).waitFor();
  assert.equal(await admin.locator('.lead-pin').count(),0);
  await admin.locator('#owner-filter').selectOption('admin-test');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#map-count').filter({hasText:'1 lead(s) em 1 cidade(s)'}).waitFor();
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.card').count(),1);
  assert.match(await admin.locator('.card').textContent(),/Oportunidade por indicação/);
  await admin.locator('#owner-filter').selectOption('__unassigned__');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.card').count(),0);
  await admin.locator('#profile-filter').selectOption('__pending__');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.card').count(),1);
  assert.match(await admin.locator('.card').textContent(),/Sem responsável privado/);
  await admin.locator('#owner-filter').selectOption(seller.id);
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.card').count(),3);
  await admin.locator('#profile-filter').selectOption('Revenda');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#owner-filter').selectOption('');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('#profile-filter').inputValue(),'Revenda');
  assert.equal(await admin.locator('.card').count(),2);
  await admin.locator('#profile-filter').selectOption('');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('[data-view=team]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#owner-filter').waitFor({state:'hidden'});
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.setViewportSize({width:390,height:844});
  assert.equal(await admin.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  assert.equal(await admin.locator('#owner-filter').isVisible(),true);
  await admin.screenshot({path:__dirname+'/preview-owner-filter-mobile.png',fullPage:true});
  await admin.setViewportSize({width:1440,height:1000});
  await admin.locator('.card').filter({hasText:'Oportunidade por indicação'}).locator('.card-top').click();
  admin.once('dialog',dialog=>dialog.dismiss());
  await admin.getByRole('button',{name:'Excluir card',exact:true}).click();
  assert.equal(await admin.locator('#detail-dialog').isVisible(),true);
  admin.once('dialog',dialog=>dialog.accept());
  await admin.getByRole('button',{name:'Excluir card',exact:true}).click();
  await admin.locator('#detail-dialog').waitFor({state:'hidden'});
  assert.equal(await admin.locator('.card').filter({hasText:'Oportunidade por indicação'}).count(),0);
  await admin.locator('#trash-nav').click();
  await admin.getByRole('heading',{name:'Cards excluídos',exact:true}).waitFor();
  const deletedRow=admin.locator('tbody tr').filter({hasText:'Oportunidade por indicação'});
  await deletedRow.getByRole('button',{name:'Restaurar card'}).click();
  await admin.getByRole('status').filter({hasText:'Card restaurado.'}).waitFor();
  assert.equal(await admin.locator('tbody tr').filter({hasText:'Oportunidade por indicação'}).count(),0);
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.card').filter({hasText:'Oportunidade por indicação'}).count(),1);
  await member.locator('[data-view=pipeline]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator('.card').filter({hasText:'Cliente com nome confirmado'}).locator('.card-top').click();
  await member.locator('#note-form [name=body]').fill('Rascunho que deve permanecer enquanto chega um aviso');
  const tonesBeforeTyping=await member.evaluate(()=>window.__alertToneStarts);
  await admin.evaluate(async owner_id=>{
    await api('/api/contacts',{name:'Novo cliente para aviso',phone:'5554999997991',city_id:'4309407',lead_profile:'Consumidor Final',owner_id});
  },seller.id);
  const typingAlert=member.locator('#detail-dialog [data-notification-popup]').filter({hasText:'Novo cliente para aviso'});
  await typingAlert.waitFor({timeout:15000});
  assert.equal(await member.locator('#note-form [name=body]').inputValue(),'Rascunho que deve permanecer enquanto chega um aviso');
  assert.ok((await member.evaluate(()=>window.__alertToneStarts))>tonesBeforeTyping);
  await typingAlert.getByRole('button',{name:'Dispensar aviso'}).click();
  await member.locator('#close-detail').click();
  const returningContext=await browser.newContext();
  const returning=await returningContext.newPage();
  await login(returning,'vendas@example.test',secret);
  await returning.locator('#notification-count').waitFor();
  assert.equal(await returning.locator('[data-notification-popup]').count(),0,'Old unread alerts must not flood the screen on login');
  await returningContext.close();
  await member.getByRole('button',{name:'Avisos de oportunidades',exact:true}).click();
  await member.locator('#notifications-list').getByText('Novo cliente para aviso',{exact:true}).waitFor();
  assert.equal(await member.locator('#notifications-list').getByText('Sem responsável privado',{exact:true}).count(),0);
  await member.getByRole('button',{name:'Marcar todas como lidas',exact:true}).click();
  await member.locator('#notification-count').waitFor({state:'hidden'});
  await member.screenshot({path:__dirname+'/preview-notifications.png',fullPage:true});
  await member.getByRole('button',{name:'Fechar avisos',exact:true}).click();
  // A lead with no city/UF must remain editable through the form and Kanban.
  const pendingId=await admin.evaluate(async owner_id=>{
    await api('/api/simulate',{name:'Lead sem localização',phone:'5554999997881',body:'Olá pelo anúncio'});
    const row=(await api('/api/contacts')).contacts.find(c=>c.phone==='5554999997881');
    await api('/api/update',{id:row.id,revision:row.revision,owner_id});
    return row.id;
  },seller.id);
  const editing=await b.newPage();
  await editing.goto(base+'/');
  await editing.locator('body[data-auth=ready]').waitFor();
  const pendingCard=()=>editing.locator(`.card[data-contact="${pendingId}"]`);
  await pendingCard().locator('.card-top').click();
  assert.equal(await editing.locator('#detail-form [name=state_picker]').getAttribute('required'),null);
  assert.equal(await editing.locator('#detail-form [name=city_id]').getAttribute('required'),null);
  await editing.locator('#detail-form [name=lead_profile]').selectOption('Revenda');
  await editing.locator('#detail-form [name=stage]').selectOption('Ganho');
  await editing.locator('#detail-form [name=value]').fill('180');
  await editing.locator('#detail-form [name=note]').fill('Cidade será informada depois');
  await editing.locator('#detail-form [name=instagram]').fill('@saisblue');
  const savePending=async()=>{
    const response=editing.waitForResponse(r=>r.url().endsWith('/api/update') && r.request().method()==='POST');
    await editing.getByRole('button',{name:'Salvar oportunidade',exact:true}).click();
    assert.equal((await response).status(),200);
    await editing.getByRole('status').filter({hasText:'Oportunidade atualizada.'}).waitFor();
  };
  const pendingRow=()=>editing.evaluate(async id=>(await api('/api/contacts')).contacts.find(c=>c.id===id),pendingId);
  await savePending();
  let saved=await pendingRow();
  assert.equal(saved.lead_profile,'Revenda');assert.equal(saved.stage,'Ganho');assert.equal(saved.location_pending,true);
  assert.equal(saved.value,180);assert.equal(saved.instagram,'saisblue');assert.equal(saved.owner_id,seller.id);
  await editing.locator('#close-detail').click();
  const dragData=await editing.evaluateHandle(()=>new DataTransfer());
  await pendingCard().dispatchEvent('dragstart',{dataTransfer:dragData});
  await editing.locator('.column[data-stage="Negociação"]').dispatchEvent('dragover',{dataTransfer:dragData});
  await editing.locator('.column[data-stage="Negociação"]').dispatchEvent('drop',{dataTransfer:dragData});
  await editing.getByRole('status').filter({hasText:'Etapa atualizada.'}).waitFor();
  assert.equal((await pendingRow()).stage,'Negociação');
  await pendingCard().locator('.card-top').click();
  await editing.locator('#detail-form [name=state_picker]').selectOption('SC');
  await savePending();
  saved=await pendingRow();assert.equal(saved.state,'SC');assert.equal(saved.city_id,'');assert.equal(saved.location_pending,true);
  await editing.locator('#detail-form [name=value]').fill('210');
  await savePending();assert.equal((await pendingRow()).state,'SC');
  await editing.locator('#detail-form [name=state_picker]').selectOption('');
  await savePending();assert.equal((await pendingRow()).state,'');
  await editing.locator('#detail-form [name=state_picker]').selectOption('RS');
  await editing.locator('#detail-form [name=city_id]').selectOption('4302105');
  await savePending();
  saved=await pendingRow();assert.equal(saved.location_pending,false);assert.equal(saved.city,'Bento Gonçalves');
  assert.equal(saved.note,'Cidade será informada depois');
  await editing.close();
  // White/Private Label is an additional profile, private to its responsible
  // account, with structured observations that survive a normal form save.
  await whatsapp('Quero White Label, sou de Curitiba PR',true,'5554999997998');
  await admin.waitForFunction(async()=>{
    const rows=(await fetch('/api/contacts').then(r=>r.json())).contacts;
    const c=rows.find(c=>c.phone==='5554999997998');
    return c?.qualification_state==='waiting_label' && c.messages.some(m=>m.automation && m.status==='accepted' && m.body.includes('marca'));
  });
  await whatsapp('Minha marca é Urban.Fit, giro 800 peças por mês',false,'5554999997998');
  await admin.waitForFunction(async()=>{
    const c=(await fetch('/api/contacts').then(r=>r.json())).contacts.find(c=>c.phone==='5554999997998');
    return c?.owner_id==='admin-test' && c.qualification_state==='completed';
  });
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#profile-filter').selectOption('Marca própria (PL/WL)');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('.card').count(),1);
  await admin.locator('.profile-tag.label').waitFor();
  await admin.locator('.card .card-top').click();
  const labelObservations=await admin.locator('#detail-form [name=note]').inputValue();
  assert.match(labelObservations,/Marca: Urban\.Fit/);assert.match(labelObservations,/Volume mensal: 800/);
  assert.ok(labelObservations.includes('\n'));
  await admin.locator('#detail-form [name=value]').fill('1500');
  await admin.getByRole('button',{name:'Salvar oportunidade',exact:true}).click();
  await admin.getByRole('status').filter({hasText:'Oportunidade atualizada.'}).waitFor();
  assert.equal(await admin.locator('#detail-form [name=note]').inputValue(),labelObservations);
  const labelPrivate=await member.evaluate(async()=>(await api('/api/contacts')).contacts.some(c=>c.phone==='5554999997998'));
  assert.equal(labelPrivate,false);
  await admin.locator('#close-detail').click();
  await admin.locator('[data-view=reports]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('[data-profile-summary="Marca própria (PL/WL)"]').waitFor();
  // The customer's store answer is enough to identify Lojista. The next
  // question asks only location; Gaspar/SC completes it without another menu.
  await whatsapp('Estou abrindo uma loja',true,'5547999997333');
  const storeRow=()=>admin.evaluate(async()=>(await api('/api/contacts')).contacts.find(c=>c.phone==='5547999997333'));
  let store;
  for(let attempt=0;attempt<100;attempt++) {
    store=await storeRow();
    if(store?.qualification_state==='waiting_city' && store.messages.some(m=>m.direction==='out' && m.status==='accepted')) break;
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  assert.equal(store.lead_profile,'Lojista');assert.equal(store.qualification_state,'waiting_city');
  await whatsapp('Gaspar SC',false,'5547999997333');
  for(let attempt=0;attempt<100;attempt++) {
    store=await storeRow();
    if(store?.qualification_state==='completed' && store.messages.filter(m=>m.direction==='out' && m.status==='accepted').length===2) break;
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  assert.equal(store.city,'Gaspar');assert.equal(store.state,'SC');assert.equal(store.owner_id,'admin-test');
  assert.equal(store.stage,'Novo contato');assert.equal(store.qualification_state,'completed');
  const storeReplies=store.messages.filter(m=>m.direction==='out');
  assert.equal(storeReplies.length,2);
  assert.equal(storeReplies.some(m=>m.body.includes('para revender ou') || m.body.includes('Pará')),false);
  assert.match(storeReplies[1].body,/Seu atendimento foi registrado/);
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#profile-filter').selectOption('Lojista');await admin.evaluate(async()=>load());
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  const storeCard=admin.locator('.card').filter({hasText:'5547999997333'});
  await storeCard.waitFor();assert.equal(await storeCard.locator('.profile-tag').textContent(),'Lojista');
  assert.match(await storeCard.textContent(),/Gaspar/);
  // A personal-use answer already received hours earlier must not be asked
  // again when the customer supplies their city, even if automation was off.
  const savedRouting=await admin.evaluate(async()=>(await api('/api/status')).automation);
  for(const [number,purpose,location,city,uf,expectedOwner] of [
    ['5537999997551','Prô meu uso','Cláudio Minas Gerais','Cláudio','MG','maria-test'],
    ['5543999997552','para uso','Apucarana/ Paraná','Apucarana','PR','maria-test'],
  ]) {
    await admin.evaluate(async a=>api('/api/automation',{...a,enabled:false}),savedRouting);
    await whatsapp(purpose,true,number,Date.now()/1000-5*3600);
    await admin.evaluate(async a=>api('/api/automation',a),savedRouting);
    const consumerRow=()=>admin.evaluate(async phone=>(await api('/api/contacts')).contacts.find(c=>c.phone===phone),number);
    assert.equal((await consumerRow()).messages.filter(m=>m.direction==='out').length,0);
    await whatsapp(location,false,number);
    let consumer;
    for(let attempt=0;attempt<100;attempt++) {
      consumer=await consumerRow();
      if(consumer?.qualification_state==='completed' && consumer.messages.some(m=>m.direction==='out' && m.status==='accepted')) break;
      await new Promise(resolve=>setTimeout(resolve,100));
    }
    assert.equal(consumer.lead_profile,'Consumidor Final');assert.equal(consumer.city,city);assert.equal(consumer.state,uf);
    assert.equal(consumer.owner_id,expectedOwner);assert.equal(consumer.stage,'Novo contato');
    assert.equal(consumer.messages.filter(m=>m.direction==='out').length,1);
    await whatsapp('para uso próprio',false,number);
    await whatsapp('A partir de qtas peças pra sair no valor de atacado',false,number);
    consumer=await consumerRow();assert.equal(consumer.lead_profile,'Consumidor Final');
    assert.equal(consumer.messages.filter(m=>m.direction==='out').length,1);
  }
  // The attendant works from the card: check D3, get D7 automatically,
  // schedule a date through its bell, see an overdue red label, and filter today.
  const today=await admin.evaluate(()=>followupToday());
  const agendaId=await admin.evaluate(async owner=>{
    const result=await api('/api/contacts',{name:'Lembrete da atendente',phone:'5554999999666',city_id:'4309407',lead_profile:'Lojista',owner_id:owner});
    await load();return result.id;
  },seller.id);
  await member.locator('[data-view=pipeline]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator('#profile-filter').selectOption('');
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.evaluate(async()=>load());
  while(await member.locator('[data-dismiss-alert]').count())await member.locator('[data-dismiss-alert]').first().click();
  const agendaCard=member.locator(`.card[data-contact="${agendaId}"]`);
  await agendaCard.waitFor();
  assert.equal(await member.locator('.column[data-stage="Qualificação pendente"]').count(),0);
  await agendaCard.locator('[data-quick-step=D3]').check();
  const agendaRow=()=>member.evaluate(async id=>(await api('/api/contacts')).contacts.find(c=>c.id===id),agendaId);
  let agenda;
  for(let attempt=0;attempt<100;attempt++) {
    agenda=await agendaRow();if(agenda?.followup.progress.D3)break;
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  assert.equal(agenda.followup.next_key,'D7');assert.equal(agenda.followup.last_conversation_on,'');
  assert.deepEqual(Object.keys(agenda.followup.progress),['D3']);
  assert.equal(await member.locator('#detail-dialog').evaluate(d=>d.open),false);
  await agendaCard.locator('.call-bell.planned').waitFor();
  await agendaCard.locator('[data-call-bell]').click();
  await member.locator('#call-dialog').waitFor({state:'visible'});
  const yesterday=await member.evaluate(()=>callDatePlus(-1));
  await member.locator('#call-date-form [name=next_on]').fill(yesterday);
  await member.getByRole('button',{name:'Agendar chamada',exact:true}).click();
  await agendaCard.locator('.call-bell.late').waitFor();
  assert.match(await agendaCard.locator('.call-bell').textContent(),/ATRASADO/);
  while(await member.locator('[data-dismiss-alert]').count())await member.locator('[data-dismiss-alert]').first().click();
  await agendaCard.screenshot({path:__dirname+'/preview-call-overdue.png'});
  await member.locator('#call-date-filter').selectOption('overdue');
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await member.locator('.card').count(),1);
  await member.locator('[data-view=followups]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator('.followup-item').filter({hasText:'Lembrete da atendente'}).waitFor();
  await member.locator('#call-date-filter').selectOption('today');
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await member.locator('.followup-item').count(),0);
  await member.locator('#clear-dates').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator('.followup-item').filter({hasText:'Lembrete da atendente'}).locator('[data-call-bell]').click();
  await member.locator('[data-call-days="0"]').click();
  await member.getByRole('button',{name:'Agendar chamada',exact:true}).click();
  await member.locator('.followup-item .call-bell.today').waitFor();
  await member.locator('#call-date-filter').selectOption('today');
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await member.locator('.followup-item').count(),1);
  assert.match(await member.locator('.followup-item .call-bell').textContent(),/CHAMAR HOJE/);
  await member.locator('#call-date-filter').selectOption('range');
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator('#date-from').fill(today);await member.locator('#date-to').fill(today);await member.locator('#date-to').blur();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await member.locator('.followup-item').count(),1);
  await member.locator('#date-from').fill('2099-01-01');await member.locator('#date-to').fill('2099-01-02');await member.locator('#date-to').blur();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await member.locator('.followup-item').count(),0);
  await member.locator('#clear-dates').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await member.locator('.followup-item').filter({hasText:'Lembrete da atendente'}).count(),1);
  agenda=await agendaRow();assert.equal(agenda.messages.length,0);assert.equal(agenda.stage,'Novo contato');assert.equal(agenda.owner_id,seller.id);
  await admin.locator('[data-view=followups]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('[data-followup-filter=scheduled]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('[data-followup-filter=today]').first().click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#profile-filter').selectOption('Lojista');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#owner-filter').selectOption(seller.id);
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await admin.locator('#call-date-filter').selectOption('today');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.followup-item').filter({hasText:'Lembrete da atendente'}).count(),1);
  await admin.locator('#owner-filter').selectOption('admin-test');
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.followup-item').filter({hasText:'Lembrete da atendente'}).count(),0);
  await admin.locator('#owner-filter').selectOption('');await admin.locator('#profile-filter').selectOption('');await admin.locator('#clear-dates').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  // Completing a task preserves an unfinished edit in the lead's main form.
  // Manual dates keep the checkboxes available and yield to an explicit mark.
  await member.evaluate(async id=>{
    const c=(await api('/api/contacts')).contacts.find(c=>c.id===id);
    let saved=await api('/api/followups',{id,version:c.followup.version,mode:'awaiting',last_conversation_on:followupToday(),restart:true});
    await api('/api/followups',{id,version:saved.followup.version,action:'record_step',step:'D3'});
  },agendaId);
  await member.locator('[data-view=pipeline]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await agendaCard.locator('[data-call-bell]').click();
  const manualReturn=await member.evaluate(()=>callDatePlus(20));
  await member.locator('#call-date-form [name=next_on]').fill(manualReturn);
  await member.locator('#call-date-form [name=next_step]').fill('Cliente pediu retorno em outra data');
  await member.getByRole('button',{name:'Agendar chamada',exact:true}).click();
  await member.locator('#call-dialog').waitFor({state:'hidden'});
  await agendaCard.locator('.call-bell').filter({hasText:manualReturn.split('-').reverse().join('/')}).waitFor();
  assert.equal(await agendaCard.locator('[data-quick-step=D7]').isEnabled(),true);
  await agendaCard.locator('[data-quick-step=D7]').check();
  await agendaCard.locator('.call-bell').filter({hasText:'D14'}).waitFor();
  agenda=await agendaRow();assert.equal(agenda.followup.mode,'awaiting');assert.equal(agenda.followup.next_on,'');
  await agendaCard.locator('[data-quick-step=D7]').uncheck();
  await agendaCard.locator('.call-bell').filter({hasText:manualReturn.split('-').reverse().join('/')}).waitFor();
  agenda=await agendaRow();assert.equal(agenda.followup.mode,'promised');assert.equal(agenda.followup.next_on,manualReturn);
  await agendaCard.locator('.card-top').click();
  await member.locator('#detail-form [name=note]').fill('Rascunho que deve permanecer');
  assert.equal(await member.locator('#detail [data-quick-step=D7]').isEnabled(),true);
  await member.locator('#detail [data-quick-step=D7]').check();
  await member.locator('#detail .call-bell').filter({hasText:'D14'}).waitFor();
  assert.equal(await member.locator('#detail-form [name=note]').inputValue(),'Rascunho que deve permanecer');
  agenda=await agendaRow();assert.ok(agenda.followup.progress.D3);assert.ok(agenda.followup.progress.D7);assert.equal(agenda.followup.next_key,'D14');
  await member.locator('#detail [data-quick-step=D14]').check();
  await member.locator('#detail .call-bell').filter({hasText:'D30'}).waitFor();
  agenda=await agendaRow();assert.equal(agenda.followup.queue,'active');assert.equal(agenda.followup.next_key,'D30');
  assert.equal(agenda.stage,'Novo contato');assert.equal(agenda.messages.length,0);
  assert.equal(await member.locator('#detail-form [name=note]').inputValue(),'Rascunho que deve permanecer');
  await member.locator('#close-detail').click();
  await member.locator('[data-view=followups]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.locator('[data-followup-filter=scheduled]').click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.setViewportSize({width:390,height:844});
  assert.equal(await member.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  while(await member.locator('[data-dismiss-alert]').count())await member.locator('[data-dismiss-alert]').first().click();
  await member.screenshot({path:__dirname+'/preview-calls-mobile.png',fullPage:true});
  await member.setViewportSize({width:1440,height:1000});
  await member.screenshot({path:__dirname+'/preview-calls.png',fullPage:true});
  await admin.locator('[data-view=pipeline]').click();
  await admin.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  assert.equal(await admin.locator('.column[data-stage="Qualificação pendente"]').count(),0);
  await member.setViewportSize({ width: 390, height: 844 });
  await member.locator("[data-view=pipeline]").click();
  await member.evaluate(async()=>load()); // Server-side filters and pagination are asynchronous.
  await member.screenshot({
    path: __dirname + "/preview-mobile.png",
    fullPage: true,
  });
  // Final attempts close as lost; unchecking restores an untouched automatic closure.
  const finalId=await admin.evaluate(async owner=>(await api('/api/contacts',{name:'Consumidora retorno final',phone:'5554999999667',city_id:'4309407',lead_profile:'Consumidor Final',owner_id:owner})).id,seller.id);
  await member.evaluate(async()=>load());
  const finalCard=member.locator(`.card[data-contact="${finalId}"]`);
  await finalCard.locator('[data-quick-step=D7]').check();
  await finalCard.locator('.call-bell.planned').filter({hasText:'D15'}).waitFor();
  await finalCard.locator('[data-quick-step=D15]').check();
  await member.locator(`.column[data-stage="Perdido"] .card[data-contact="${finalId}"]`).waitFor();
  await finalCard.locator('[data-quick-step=D15]').uncheck();
  await member.locator(`.column[data-stage="Novo contato"] .card[data-contact="${finalId}"]`).waitFor();
  await finalCard.locator('.call-bell').filter({hasText:'D15'}).waitFor();
  await finalCard.locator('[data-quick-step=D15]').check();
  await member.locator(`.column[data-stage="Perdido"] .card[data-contact="${finalId}"]`).waitFor();
  await member.locator('[data-view=followups]').click();await member.evaluate(async()=>load());
  await member.locator('#more-followup-queues').selectOption('closed');await member.evaluate(async()=>load());
  await member.locator(`.followup-item[data-contact="${finalId}"]`).waitFor();
  const finalRow=await member.evaluate(async id=>(await api('/api/contacts')).contacts.find(c=>c.id===id),finalId);
  assert.equal(finalRow.stage,'Perdido');assert.equal(finalRow.followup.queue,'closed');assert.equal(finalRow.messages.length,0);
  // Real paginated UI: all totals/searches, off-page detail and lazy history.
  const pagedIds=await admin.evaluate(async owner=>{
    const ids=[];
    for(let i=0;i<35;i++)ids.push((await api('/api/contacts',{name:'Teste paginação '+i,phone:String(5554999881000+i),city_id:'4309407',lead_profile:'Lojista',owner_id:owner})).id);
    return ids;
  },seller.id);
  await member.locator('[data-view=pipeline]').click();await member.evaluate(async()=>load());
  await member.locator('#search').fill('Teste paginação');await member.evaluate(async()=>load());
  const pagedColumn=member.locator('.column[data-stage="Novo contato"]');
  assert.equal(await pagedColumn.locator('.card').count(),30);
  assert.equal(await pagedColumn.locator('.column-head b').textContent(),'35');
  const incremental=await member.evaluate(async()=>{
    const first=document.querySelector('.card'),id=first.dataset.contact;
    const target=currentContact(document.querySelectorAll('.card')[1].dataset.contact);
    await api('/api/update',{id:target.id,revision:target.revision,name:'Teste paginação atualizado'});
    await load();
    return first===document.querySelector(`.card[data-contact="${id}"]`);
  });
  assert.equal(incremental,true,'Updating another lead must preserve unchanged cards in place.');
  await member.evaluate(()=>document.querySelectorAll('[data-dismiss-alert]').forEach(b=>b.click()));
  await pagedColumn.getByRole('button',{name:'Próximos ›',exact:true}).click();await member.evaluate(async()=>load());
  assert.equal(await pagedColumn.locator('.card').count(),5);
  const stable=await member.evaluate(async()=>{const card=document.querySelector('.card');await load();return card===document.querySelector('.card');});
  assert.equal(stable,true,'An unchanged refresh must preserve the existing cards.');
  const historyId=await pagedColumn.locator('.card').first().getAttribute('data-contact');
  assert.ok(pagedIds.includes(historyId));
  await pagedColumn.locator('.card').first().locator('.card-top').click();
  await member.locator('#detail-form').waitFor();
  await member.evaluate(async id=>{
    for(let i=0;i<105;i++)await api('/api/messages',{id,body:'Histórico paginado '+i});
  },historyId);
  await member.locator('#refresh-detail').click();await member.locator('#older-messages').waitFor();
  assert.equal(await member.locator('.message.note').count(),100);
  await member.locator('#detail-form [name=note]').fill('Rascunho preservado durante histórico');
  await member.locator('#older-messages').click();
  await member.waitForFunction(()=>document.querySelectorAll('.message.note').length===105);
  assert.equal(await member.locator('#detail-form [name=note]').inputValue(),'Rascunho preservado durante histórico');
  await member.locator('#older-audit').click();
  await member.waitForFunction(()=>document.querySelectorAll('#detail .activity>div').length===60);
  assert.equal(await member.locator('#detail-form [name=note]').inputValue(),'Rascunho preservado durante histórico');
  await member.locator('#close-detail').click();
  assert.equal(await member.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  // The stage selector is shared by Contacts and Map, with scoped totals.
  await admin.locator('[data-view=contacts]').click();await admin.evaluate(async()=>load());
  await admin.locator('#profile-filter').selectOption('Consumidor Final');await admin.evaluate(async()=>load());
  await admin.locator('#owner-filter').selectOption(seller.id);await admin.evaluate(async()=>load());
  await admin.locator('#stage-filter').selectOption('Perdido');await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('.table-wrap tbody tr').count(),1);
  assert.equal(await admin.locator(`tr[data-contact="${finalId}"]`).count(),1);
  assert.equal(await admin.evaluate(()=>workspaceState.stats.total),1);
  await admin.locator('[data-view=map]').click();await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('#stage-filter').inputValue(),'');
  assert.equal(await admin.locator('#stage-filter option[value=Perdido]').count(),0);
  assert.equal(await admin.evaluate(()=>workspaceState.stats.stages.Perdido?.total||0),0);
  assert.equal(await admin.locator('#map-stage').count(),0);
  await admin.locator('#profile-filter').selectOption('Lojista');await admin.evaluate(async()=>load());
  assert.ok(await admin.evaluate(()=>workspaceState.map_total>=35));
  await admin.locator('#stage-filter').selectOption('Novo contato');await admin.evaluate(async()=>load());
  assert.ok(await admin.evaluate(()=>workspaceState.map_total>=35));
  await admin.locator('#profile-filter').selectOption('');await admin.evaluate(async()=>load());
  await admin.locator('[data-view=pipeline]').click();await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('#stage-filter').isHidden(),true);
  assert.equal(await admin.evaluate(()=>workspaceParams().get('filter_stage')),'');
  assert.equal(await admin.evaluate(()=>stageFilter),'Novo contato');
  assert.equal(await admin.locator(`.column[data-stage="Perdido"] .card[data-contact="${finalId}"]`).count(),1);
  await member.locator('[data-view=contacts]').click();await member.evaluate(async()=>load());
  await member.locator('#stage-filter').selectOption('Novo contato');await member.evaluate(async()=>load());
  assert.equal(await member.locator('#owner-filter').isHidden(),true);
  assert.equal(await member.evaluate(()=>workspaceState.contacts.every(c=>c.stage==='Novo contato'&&c.owner_id===currentUser.id)),true);
  assert.equal(await member.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  assert.equal(
    await member.evaluate(
      () => document.documentElement.scrollWidth > innerWidth,
    ),
    false,
  );
  // Sale dates are independent from call dates and several purchases keep one card.
  await member.locator('#sales-period').selectOption('month');await member.evaluate(async()=>load());
  const beforeSales=await member.evaluate(()=>workspaceState.stats.sales.value);
  const salesId=await member.evaluate(async()=>(await api('/api/contacts',{name:'Compras sem duplicar cadastro',phone:'5554999999788',city_id:'4309407',lead_profile:'Revenda'})).id);
  await member.evaluate(async id=>detail(id),salesId);
  await member.getByRole('button',{name:'Registrar venda',exact:true}).waitFor();
  const saleToday=await member.evaluate(()=>followupToday());
  const previousSaleDay=await member.evaluate(()=>{const d=new Date(followupToday().slice(0,7)+'-01T12:00:00Z');d.setUTCDate(0);return d.toISOString().slice(0,10);});
  async function registerUiSale(value,on) {
    await member.getByRole('button',{name:'Registrar venda',exact:true}).click();
    await member.locator('#sale-form [name=sale_value]').fill(String(value));
    await member.locator('#sale-form [name=sale_on]').fill(on);
    const saved=member.waitForResponse(r=>r.url().endsWith('/api/sales')&&r.request().method()==='POST');
    await member.getByRole('button',{name:'Salvar venda',exact:true}).click();
    assert.equal((await saved).status(),200);
    await member.locator('#sale-dialog').waitFor({state:'hidden'});
  }
  await registerUiSale(500,previousSaleDay);
  await member.waitForFunction(id=>document.querySelector('#sales-history')?.textContent.includes('500'),salesId);
  await member.evaluate(async()=>load());assert.equal(await member.evaluate(()=>workspaceState.stats.sales.value),beforeSales);
  await registerUiSale(200,saleToday);
  await member.waitForFunction(expected=>workspaceState.stats.sales.value===expected,beforeSales+200);
  assert.equal(await member.evaluate(async()=>(await api('/api/contacts')).contacts.filter(c=>c.phone==='5554999999788').length),1);
  await member.locator('#sales-history tbody tr').filter({hasText:'500'}).getByRole('button',{name:'Corrigir venda',exact:true}).click();
  await member.locator('#sale-form [name=sale_on]').fill(saleToday);
  const corrected=member.waitForResponse(r=>r.url().endsWith('/api/sales')&&r.request().method()==='POST');
  await member.getByRole('button',{name:'Salvar venda',exact:true}).click();assert.equal((await corrected).status(),200);
  await member.waitForFunction(expected=>workspaceState.stats.sales.value===expected,beforeSales+700);
  member.once('dialog',dialog=>dialog.accept());
  await member.locator('#sales-history tbody tr').filter({hasText:'500'}).getByRole('button',{name:'Cancelar venda',exact:true}).click();
  await member.waitForFunction(expected=>workspaceState.stats.sales.value===expected,beforeSales+200);
  await member.locator('#sales-history tbody tr').filter({hasText:'500'}).getByRole('button',{name:'Restaurar',exact:true}).click();
  await member.waitForFunction(expected=>workspaceState.stats.sales.value===expected,beforeSales+700);
  assert.equal(await member.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  await member.locator('#close-detail').click();
  await member.locator('[data-view=reports]').click();await member.evaluate(async()=>load());
  assert.equal(await member.locator('#date-filters').isHidden(),true);
  await member.locator('#sales-period').selectOption('range');await member.evaluate(async()=>load());
  await member.locator('#sales-from').fill(saleToday);await member.locator('#sales-to').fill(saleToday);await member.locator('#sales-to').blur();
  await member.evaluate(async()=>load());
  assert.equal(await member.evaluate(()=>workspaceState.stats.sales.start),saleToday);
  assert.equal(await member.evaluate(()=>workspaceState.stats.sales.value),beforeSales+700);
  await member.locator('#sales-period').selectOption('previous');await member.evaluate(async()=>load());
  assert.equal(await member.evaluate(()=>workspaceState.stats.sales.value),0);
  // Personal-use leads in an exclusive municipality are referred, not assigned.
  await whatsapp('Para meu uso, sou de Serafina Corrêa RS',true,'5554999999799');
  await admin.waitForFunction(async()=>{
    const c=(await fetch('/api/contacts').then(r=>r.json())).contacts.find(c=>c.phone==='5554999999799');
    return c?.qualification_state==='exclusive_partner' && c.messages.some(m=>m.automation&&m.status==='accepted');
  });
  const partnerId=await admin.evaluate(async()=>(await api('/api/contacts')).contacts.find(c=>c.phone==='5554999999799').id);
  await admin.evaluate(async id=>detail(id),partnerId);
  await admin.locator('.qualification-panel strong').filter({hasText:'Direcionado ao revendedor parceiro'}).waitFor();
  assert.equal(await admin.locator('#detail-form [name=stage]').inputValue(),'Perdido');
  assert.match(await admin.locator('#detail-form [name=note]').inputValue(),/Revendedor parceiro exclusivo em Serafina Corrêa\/RS/);
  assert.equal(await admin.locator('.qualification-panel').getByText('Encerrado como Perdido: cidade com revendedor parceiro exclusivo. Sem novas retomadas automáticas.',{exact:true}).count(),1);
  assert.equal(await member.evaluate(async id=>(await api('/api/contacts')).contacts.some(c=>c.id===id),partnerId),false);
  await admin.locator('#close-detail').click();
  // A historical owner filter keeps the current owner and the member's privacy.
  const origin = await admin.evaluate(async sellerId=>{
    await api('/api/team/update',{id:'grasi-former',active:true});
    const transferred=await api('/api/contacts',{name:'Carteira anterior Grasi',phone:'5554999999801',owner_id:'grasi-former',lead_profile:'Revenda'});
    const retained=await api('/api/contacts',{name:'Perdido anterior Grasi',phone:'5554999999802',owner_id:'grasi-former',lead_profile:'Revenda',stage:'Perdido'});
    const c=(await api('/api/contacts/'+transferred.id)).contact;
    await api('/api/update',{id:c.id,revision:c.revision,owner_id:sellerId});
    await api('/api/team/update',{id:'grasi-former',active:false});
    return {transferred:transferred.id,retained:retained.id};
  },seller.id);
  await admin.reload();await admin.locator('body[data-auth=ready]').waitFor();
  await admin.locator('[data-view=pipeline]').click();await admin.evaluate(async()=>load());
  await admin.locator('#owner-filter').selectOption({label:'Grasi (inativo)'});await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('.card').count(),2);
  const inherited=admin.locator(`.card[data-contact="${origin.transferred}"]`);
  assert.equal(await inherited.locator('.grasi-origin').textContent(),'G');
  assert.equal(await inherited.locator('.grasi-origin').getAttribute('aria-label'),'Origem: carteira da Grasi');
  assert.equal(await inherited.locator('.owner-tag').textContent(),'Vendedora de demonstração');
  assert.equal(await admin.locator(`.card[data-contact="${origin.retained}"] .grasi-origin`).count(),0);
  await admin.locator('#profile-filter').selectOption('Consumidor Final');await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('.card').count(),0);
  await admin.locator('#profile-filter').selectOption('Revenda');await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('.card').count(),2);
  await admin.locator('[data-view=contacts]').click();await admin.evaluate(async()=>load());
  assert.equal(await admin.locator('tbody .grasi-origin').count(),1);
  await admin.locator(`tr[data-contact="${origin.transferred}"]`).click();
  await admin.locator('#detail .grasi-origin').waitFor();
  assert.equal(await admin.locator('#detail-form [name=owner_id]').inputValue(),seller.id);
  await admin.locator('#close-detail').click();
  await admin.setViewportSize({width:390,height:844});
  assert.equal(await admin.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  await member.reload();await member.locator('body[data-auth=ready]').waitFor();
  await member.locator('[data-view=pipeline]').click();await member.evaluate(async()=>load());
  assert.equal(await member.locator(`.card[data-contact="${origin.transferred}"] .grasi-origin`).textContent(),'G');
  assert.equal(await member.locator(`.card[data-contact="${origin.retained}"]`).count(),0);
  assert.equal(await member.locator('#owner-filter').isHidden(),true);
  await member.getByRole("button", { name: "Sair", exact: true }).click();
  await member.waitForURL(url=>url.pathname==="/login");
  await member.screenshot({
    path: __dirname + "/preview-login.png",
    fullPage: true,
  });
  assert.deepEqual(errors, []);
  console.log(
    "UI OK: tag G, filtro Grasi inativo com responsável atual e privacidade; consumidor encaminhado ao parceiro exclusivo e Perdido, vendas por data, correção/cancelamento/restauração, Mapa sem Perdidos, filtro de etapa em Contatos, paginação, resumos condicionais, cards preservados, histórico e auditoria sob demanda, sino no card, D14/D30 e D7/D15 automáticos, Perdido automático e desfazer caixinhas, D3/D7 automáticos, atraso vermelho, filtros rápidos, rascunhos preservados, edição e movimento de cards sem cidade/UF, localização parcial e mapa, editar nome, avisos privados com som e sem perder rascunhos, WhatsApp, filtros combinados, exclusão e restauração, acesso restrito, anúncios, qualificação, distribuição, indicadores e mobile.",
  );
})()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(async () => {
    await browser?.close();
    server?.kill();
    fs.rmSync(temp, { recursive: true, force: true });
  });
