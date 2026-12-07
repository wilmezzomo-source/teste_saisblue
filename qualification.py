"""Durable qualification of ad leads with incremental answers and bounded follow-ups."""
import hashlib
import json
import re
import time

from qualification_location import (normalize, parse_city, accumulate_location, display_city,
                                    CITY_LOOKUP, CITY_NAMES, STATE_NAMES, STATE_ALIASES)
from notifications import notify_assigned
from qualification_menu import profile_menu
from qualification_dialogue import (LABEL_PROFILE, LABEL_WAIT, is_label_interest, conversation_location,
    conversational_reply, answer_intent, label_details, label_complete, label_question, label_note, merge_managed_note)

PROFILES = ('Lojista', 'Revenda', 'Consumidor Final', LABEL_PROFILE)
ACTIVE_STEPS = ('waiting_profile','waiting_city','waiting_label')
WELCOME = 'Oi! Sou o assistente virtual da Sais Blue. '
COMPLETION = 'Seu atendimento foi registrado. Em breve, uma consultora entrará em contato com você por aqui.'
EXCLUSIVE_PARTNER_STEP = 'exclusive_partner'
# IBGE municipality IDs include the UF: Sarandi/PR and Tapejara/PR are not covered.
EXCLUSIVE_CONSUMER_CITIES = frozenset((
    '4302105',  # Bento Gonçalves/RS
    '4302808',  # Caçapava do Sul/RS
    '4320107',  # Sarandi/RS
    '4306403',  # Dois Irmãos/RS
    '4310439',  # Ipê/RS
    '4318440',  # São Jorge/RS
    '4217204',  # São Miguel do Oeste/SC
    '4320404',  # Serafina Corrêa/RS
    '4320909',  # Tapejara/RS
    '4321402',  # Tenente Portela/RS
    '4321907',  # Três Passos/RS
))
REMINDER_OFFSETS = (20*60, 3*3600, 8*3600)
MIN_REMINDER_GAP = 60*60
FINAL_REMINDER_AFTER = 23*3600+50*60
WINDOW = 24*3600

def is_ad_referral(referral):
    if not isinstance(referral, dict):
        return False
    kind = referral.get('source_type', '')
    return kind in ('', 'ad') and (bool(referral.get('ctwa_clid')) or (kind == 'ad' and bool(referral.get('source_id'))))


def parse_profile(body):
    value = normalize(body)
    if is_label_interest(body):return LABEL_PROFILE
    numbered = re.fullmatch(r'(?:opcao )?([123])', value)
    if numbered:
        return PROFILES[int(numbered[1])-1]
    # Answers to the purchase-purpose question do not have to say "lojista".
    # Opening a shop describes the business; an explicit personal-use purpose
    # below can still take precedence over that description.
    store_answer=bool(re.fullmatch(r'(?:(?:para|pra|p) )?(?:(?:a|minha|uma|nova) )?(?:loja|lojinha)(?: (?:fisica|online|virtual|nova|de roupas))?',value))
    personal_answer=bool(re.fullmatch(r'(?:(?:para|pra|p|pro) )?(?:o |meu )?uso',value))
    aliases = {
        'Lojista': ('lojista', 'tenho loja', 'tenho uma loja', 'possuo loja', 'possuo uma loja'),
        'Revenda': ('revenda','revendedor','revendedora','quero revender','revendo','revender'),
        'Consumidor Final': ('consumidor final','consumidora final','consumidor','consumidora','cliente final',
                             'uso proprio','uso pessoal','uso individual','para mim','pra mim','p mim',
                             'para min','pra min','para eu usar','pra eu usar','para meu uso','pra meu uso',
                             'pro meu uso','para meu consumo','pra meu consumo','para uso proprio','para uso pessoal',
                             'vou usar','eu usar','uso meu'),
    }
    scores = {}
    def affirmative(match):
        return not {'nao','nem'}.intersection(value[:match.start()].split()[-3:])
    for profile, phrases in aliases.items():
        for phrase in phrases:
            for match in re.finditer(r'\b'+re.escape(phrase)+r'\b', value):
                if affirmative(match):scores[profile]=1
    if store_answer:scores['Lojista']=1
    if personal_answer:scores['Consumidor Final']=2
    opening_store=False
    for match in re.finditer(r'\b(?:estou|to|estamos|vou|vamos|quero|pretendo|planejo|comecando a)\s+(?:abrir|abrindo|montar|montando|inaugurar|inaugurando)\s+(?:(?:a|minha|uma|nova|propria)\s+){0,3}(?:loja|lojinha)\b',value):
        if affirmative(match):scores['Lojista']=1;opening_store=True
    # The purpose of this purchase is stronger evidence than occupation alone:
    # "tenho loja, mas quero comprar para mim" is personal use. Conflicting
    # explicit purchase purposes still require clarification instead of a guess.
    purposes=(
        ('Consumidor Final',r'\b(?:comprar|compro|compra|comprando|quero)\s+(?:\w+\s+){0,4}(?:para|pra|p)\s+(?:mim|min)\b'),
        ('Consumidor Final',r'\b(?:uso (?:proprio|pessoal|individual)|(?:para|pra) (?:eu (?:usar|vestir)|meu (?:uso|consumo)))\b'),
        ('Consumidor Final',r'\b(?:para|pra|p) (?:mim|min)\b'),
        ('Revenda',r'\b(?:quero|vou|pretendo|interesse em|comprar para|comprar pra)(?: (?:comecar|iniciar|trabalhar|atuar)(?: a| com)?)?\s+(?:revender|revenda)\b'),
        ('Lojista',r'\b(?:(?:comprar|compra|compro|quero|preciso|busco|procuro|e|sao)\s+(?:(?!nao\b|nem\b)\w+\s+){0,3})?(?:para|pra|p)\s+(?:(?:a|minha|uma|nova)\s+){0,3}(?:loja|lojinha)\b'),
    )
    for profile,pattern in purposes:
        if any(affirmative(match) for match in re.finditer(pattern,value)):
            scores[profile]=2
    if opening_store and scores.get('Revenda') and not scores.get('Consumidor Final'):
        return 'Lojista'
    matches=[profile for profile,score in scores.items() if score==max(scores.values())] if scores else []
    return matches[0] if len(matches)==1 else None


def rejects_profile(body):
    return bool(re.search(r'\b(?:nao|nem) (?:\w+ ){0,4}(?:loja|lojista|revenda|revender|consumidor|consumidora|uso proprio)\b',normalize(body)))


def next_question(profile, pending_city='', pending_state='', variant=0):
    if not profile:
        return (
            'Você está procurando peças para seu uso, para revender ou para uma loja?',
            'Para eu te direcionar: você tem loja, trabalha com revenda ou procura peças para você?',
            'A compra é para loja, revenda ou uso próprio?',
        )[variant%3]
    name=display_city(pending_city)
    if pending_city and not pending_state:
        return (f'Encontrei mais de uma cidade chamada {name}. Qual é o estado?',
                f'Só falta a UF de {name} para eu te direcionar.',
                f'{name} fica em qual estado?')[variant%3]
    if pending_state and not pending_city:
        return (f'Já anotei {STATE_NAMES[pending_state]}. Qual é a sua cidade?',
                f'Só falta a sua cidade. O estado já está registrado: {STATE_NAMES[pending_state]}.')[variant%2]
    if pending_city and pending_state:
        return (f'Não encontrei {name}/{pending_state}. Pode confirmar a cidade ou o estado?',
                f'Pode conferir se a cidade é {name} e a UF é {pending_state}?')[variant%2]
    return ('De qual cidade você fala?', 'Me conta sua cidade para continuarmos?', 'Qual é o nome da sua cidade?')[variant%3]


def reminder_text(profile, pending_city, pending_state, attempt, final=False):
    if final:
        return 'Vou deixar a conversa em aberto por aqui. Quando quiser retomar, é só responder esta mensagem. Se preferir encerrar as mensagens, responda SAIR.'
    question=next_question(profile,pending_city,pending_state,attempt-1)
    if attempt==1:
        return 'Oi! '+question+' Se preferir encerrar as mensagens, responda SAIR.'
    if attempt==2:
        return 'Seu atendimento ficou salvo por aqui. '+question
    missing=('se a compra é para loja, revenda ou uso próprio' if not profile else
             'só a UF de '+display_city(pending_city) if pending_city and not pending_state else
             'a cidade e a UF corretas' if pending_city and pending_state else 'sua cidade')
    return 'Quando puder, me envie '+missing+' para continuarmos.'


def settings(db):
    row = db.execute("SELECT value FROM crm_settings WHERE key='qualification'").fetchone()
    config=json.loads(row['value']) if row else {'enabled': False, 'assignment_mode': 'regional', 'regional_owners': {'chai':'','grasi':''}}
    owners=config.setdefault('regional_owners',{})
    if 'maria' not in owners:
        # Existing installations already map Chai/Grasi by ID. Resolve the newly
        # registered Maria only when there is one eligible account, never guess
        # between namesakes. The first successful assignment pins this ID.
        people=[p for p in db.execute("SELECT id,name FROM users WHERE active=1 AND role='member'")
                if normalize(p['name']).split()[:1]==['maria'] and p['id'] not in (owners.get('chai'),owners.get('grasi'))]
        owners['maria']=people[0]['id'] if len(people)==1 else ''
    return config


def routing_group(profile, state):
    if profile==LABEL_PROFILE:return 'willian'
    return 'chai' if profile in ('Lojista','Revenda') else 'consumers'


def exclusive_partner_reply(city):
    return (f'Em {city["name"]}/{city["state"]}, a Sais Blue tem um revendedor parceiro exclusivo. '
            'Para comprar peças para seu uso, procure o revendedor parceiro da sua cidade '
            'e faça a compra diretamente com ele. Obrigado pelo interesse na Sais Blue!')


def refer_exclusive_consumer(db, cid, profile, city, audit):
    if profile!='Consumidor Final' or not city or city.get('id') not in EXCLUSIVE_CONSUMER_CITIES:
        return False
    c=db.execute('SELECT * FROM contacts WHERE id=?',(cid,)).fetchone()
    if (not c or not c['ad_origin'] or c['manual_origin'] or c['deleted_at'] or c['owner_id']
            or c['stage'] not in ('Novo contato','Qualificação pendente')):
        return False
    cancel_pending(db,cid)
    reason=f'Revendedor parceiro exclusivo em {city["name"]}/{city["state"]}. Compra de consumidor final direcionada ao parceiro local.'
    note=c['note']+('\n\n' if c['note'] else '')+reason
    db.execute("UPDATE contacts SET stage='Perdido',qualification_state=?,note=?,updated=?,revision=revision+1 WHERE id=?",
               (EXCLUSIVE_PARTNER_STEP,note,time.time(),cid))
    db.execute('UPDATE qualification_progress SET closed_reason=?,next_due=0,label_due=0 WHERE contact_id=?',
               (EXCLUSIVE_PARTNER_STEP,cid))
    audit(db,'Consumidor final direcionado ao revendedor parceiro',cid,
          {'cidade':city['name'],'uf':city['state'],'antes':c['stage'],'depois':'Perdido','motivo':'Revendedor exclusivo'},
          actor='Assistente Sais Blue')
    return True


def cancel_pending(db, cid):
    db.execute("UPDATE messages SET status='cancelled' WHERE contact_id=? AND automation=1 AND status='queued'", (cid,))
    db.execute('UPDATE qualification_progress SET next_due=0,label_due=0 WHERE contact_id=?',(cid,))


def handover(db, cid, audit, reason):
    if reason in TECHNICAL_PAUSES:
        undo_loss_after_failure(db,cid,audit)
    cancel_pending(db, cid)
    db.execute("UPDATE qualification_progress SET closed_reason='paused' WHERE contact_id=?",(cid,))
    db.execute("UPDATE contacts SET qualification_state='human',updated=?,revision=revision+1 WHERE id=?", (time.time(), cid))
    audit(db, 'Qualificação encaminhada à equipe', cid, {'motivo': reason}, actor='Assistente Sais Blue')


def enqueue(db, cid, incoming_id, body, step, kind='question', cycle=''):
    mid = 'bot:' + hashlib.sha256(incoming_id.encode()).hexdigest()
    db.execute("INSERT OR IGNORE INTO messages(id,contact_id,body,direction,created,channel,status,author,automation,automation_step,automation_kind,automation_cycle) VALUES(?,?,?,'out',?,'meta','queued','Assistente Sais Blue',1,?,?,?)", (mid, cid, body, time.time(), step,kind,cycle))


def primary_administrator(db):
    saved=db.execute("SELECT value FROM crm_settings WHERE key='workspace_admin'").fetchone()
    if saved:
        return db.execute("SELECT id,name FROM users WHERE id=? AND active=1 AND role='admin'",(saved['value'],)).fetchone()
    return db.execute("SELECT id,name FROM users WHERE role='admin' AND active=1 ORDER BY created,id LIMIT 1").fetchone()


def save_label_details(db, cid, data, audit):
    progress=db.execute('SELECT label_note FROM qualification_progress WHERE contact_id=?',(cid,)).fetchone()
    contact=db.execute('SELECT note FROM contacts WHERE id=?',(cid,)).fetchone()
    block=label_note(data)
    note=merge_managed_note(contact['note'],progress['label_note'],block)
    db.execute('UPDATE qualification_progress SET label_data=?,label_note=? WHERE contact_id=?',
               (json.dumps(data,ensure_ascii=False),block,cid))
    if note!=contact['note']:
        db.execute('UPDATE contacts SET note=?,updated=?,revision=revision+1 WHERE id=?',(note,time.time(),cid))
        audit(db,'Informações de marca própria registradas',cid,{'marca':data.get('brand','Não informada'),'volume_mensal':data.get('volume','Não informado')},actor='Assistente Sais Blue')


def finish_label(db, cid, audit, *, missing=False):
    c=db.execute('SELECT * FROM contacts WHERE id=?',(cid,)).fetchone()
    p=db.execute('SELECT * FROM qualification_progress WHERE contact_id=?',(cid,)).fetchone()
    data=json.loads(p['label_data'])
    if missing:
        for field in ('brand','volume'):
            if not data.get(field):data[field+'_declined']=True
    save_label_details(db,cid,data,audit)
    cancel_pending(db,cid)
    db.execute("UPDATE contacts SET qualification_state='completed',updated=?,revision=revision+1 WHERE id=?",(time.time(),cid))
    db.execute("UPDATE qualification_progress SET closed_reason='completed' WHERE contact_id=?",(cid,))
    assign_qualified(db,cid,c['owner_id'],settings(db),LABEL_PROFILE,{'state':c['state']},audit)


def service_label_timers(db, audit):
    if not settings(db)['enabled']:return
    for p in db.execute('SELECT * FROM qualification_progress WHERE label_due>0 AND label_due<=? LIMIT 20',(time.time(),)).fetchall():
        c=db.execute('SELECT * FROM contacts WHERE id=?',(p['contact_id'],)).fetchone()
        if not c or c['deleted_at'] or c['manual_origin'] or c['owner_id'] or c['lead_profile']!=LABEL_PROFILE or c['stage']!='Novo contato' or c['qualification_state']!='waiting_label':
            db.execute('UPDATE qualification_progress SET label_due=0 WHERE contact_id=?',(p['contact_id'],));continue
        finish_label(db,c['id'],audit,missing=True)
        # The data are optional. Assign after the question has been sent, even
        # without a reply; never open an extra WhatsApp window or send after it.
        last=db.execute("SELECT MAX(created) FROM messages WHERE contact_id=? AND direction='in' AND channel='meta'",(c['id'],)).fetchone()[0]
        if last and time.time()-last<WINDOW:
            enqueue(db,c['id'],'label-timeout:'+p['cycle'],COMPLETION,'completed',cycle=p['cycle'])


def human_intervention_since(db, cid, since):
    for event in db.execute("SELECT action,details FROM audit WHERE contact_id=? AND user_id IS NOT NULL AND created>=?",(cid,since)):
        if event['action'] in ('Nota adicionada','Atendimento assumido','Envio solicitado'):return True
        if event['action']=='Acompanhamento interno atualizado':
            mode=json.loads(event['details']).get('situação','unset')
            if mode!='unset':return True
        if event['action']=='Oportunidade atualizada':
            changes=json.loads(event['details'])
            if any(key!='name' for key in changes):return True
    return False


def close_unresponsive(db, audit):
    if not settings(db)['enabled']:return
    total=len(REMINDER_OFFSETS)+1
    rows=db.execute('''SELECT p.* FROM qualification_progress p JOIN contacts c ON c.id=p.contact_id
        WHERE p.anchor>0 AND p.anchor<=?
        AND c.ad_origin=1 AND c.manual_origin=0 AND c.deleted_at=0 AND c.owner_id=''
        AND c.stage IN ('Novo contato','Qualificação pendente') AND c.qualification_state IN ('waiting_profile','waiting_city') ORDER BY p.anchor,p.contact_id''',
        (time.time()-WINDOW,)).fetchall()
    for p in rows:
        cid=p['contact_id']
        if human_intervention_since(db,cid,p['anchor']):continue
        last=db.execute("SELECT MAX(created) FROM messages WHERE contact_id=? AND direction='in' AND channel='meta'",(cid,)).fetchone()[0]
        sends=db.execute("SELECT automation_kind,status FROM messages WHERE contact_id=? AND automation=1 AND automation_cycle=?",(cid,p['cycle'])).fetchall()
        successful=[m for m in sends if m['status'] in ('accepted','sent','delivered','read')]
        asked=any(m['automation_kind']=='question' for m in successful)
        completed=len([m for m in successful if m['automation_kind'] in ('reminder','final')])>=total and any(m['automation_kind']=='final' for m in successful)
        if not last or last>p['anchor']+.01 or not (asked or completed):continue
        if any(m['status'] in ('failed','uncertain','sending') for m in sends):continue
        c=db.execute('SELECT * FROM contacts WHERE id=?',(cid,)).fetchone()
        cancel_pending(db,cid)
        suffix='' if 'Sem Resposta' in c['note'] else ('\n\n' if c['note'] else '')+'Sem Resposta'
        db.execute("UPDATE contacts SET stage='Perdido',qualification_state='no_response',note=?,updated=?,revision=revision+1 WHERE id=?",
                   (c['note']+suffix,time.time(),cid))
        db.execute("UPDATE qualification_progress SET closed_reason='no_response',next_due=0,auto_lost_at=?,auto_lost_revision=?,auto_lost_note=? WHERE contact_id=?",
                   (time.time(),c['revision']+1,suffix,cid))
        audit(db,'Lead encerrado sem resposta',cid,{'motivo':'Sem Resposta','retomadas':len([m for m in successful if m['automation_kind'] in ('reminder','final')]),'janela_horas':24},actor='Assistente Sais Blue')


def reopen_auto_lost(db, c, created, audit):
    if c['qualification_state']!='no_response' or c['stage']!='Perdido' or c['owner_id'] or c['manual_origin'] or c['deleted_at']:return c
    p=db.execute('SELECT * FROM qualification_progress WHERE contact_id=?',(c['id'],)).fetchone()
    if not p or not p['auto_lost_at'] or c['revision']!=p['auto_lost_revision']+1 or created<=p['anchor'] or time.time()-created>=WINDOW:return c
    if human_intervention_since(db,c['id'],p['auto_lost_at']):return c
    note=c['note']
    if p['auto_lost_note'] and note.endswith(p['auto_lost_note']):note=note[:-len(p['auto_lost_note'])]
    step='waiting_city' if c['lead_profile'] else 'waiting_profile'
    db.execute("UPDATE contacts SET stage='Novo contato',qualification_state=?,note=?,updated=?,revision=revision+1 WHERE id=?",(step,note,time.time(),c['id']))
    db.execute("UPDATE qualification_progress SET auto_lost_at=0,auto_lost_revision=-1,auto_lost_note='',closed_reason='' WHERE contact_id=?",(c['id'],))
    audit(db,'Lead reaberto após resposta do cliente',c['id'],{'antes':'Perdido','depois':'Novo contato'},actor='Assistente Sais Blue')
    return db.execute('SELECT * FROM contacts WHERE id=?',(c['id'],)).fetchone()


def undo_loss_after_failure(db, cid, audit):
    c=db.execute('SELECT * FROM contacts WHERE id=?',(cid,)).fetchone()
    p=db.execute('SELECT * FROM qualification_progress WHERE contact_id=?',(cid,)).fetchone()
    if not c or not p or c['qualification_state']!='no_response' or c['stage']!='Perdido' or not p['auto_lost_at'] or c['revision']!=p['auto_lost_revision']:return
    note=c['note']
    if p['auto_lost_note'] and note.endswith(p['auto_lost_note']):note=note[:-len(p['auto_lost_note'])]
    db.execute("UPDATE contacts SET stage='Novo contato',note=?,updated=?,revision=revision+1 WHERE id=?",(note,time.time(),cid))
    db.execute("UPDATE qualification_progress SET auto_lost_at=0,auto_lost_revision=-1,auto_lost_note='' WHERE contact_id=?",(cid,))
    audit(db,'Encerramento sem resposta revisto após falha de entrega',cid,{'antes':'Perdido','depois':'Novo contato'},actor='Assistente Sais Blue')


TECHNICAL_PAUSES = {
    'Credenciais de envio indisponíveis',
    'Envio automático falhou ou ficou sem confirmação',
    'Envio interrompido; conferir histórico antes de reenviar',
    'A Meta informou falha de entrega da mensagem automática',
}


def can_resume_after_reply(db,c,created,incoming_id=""):
    if not c or c['qualification_state']!='human' or not c['ad_origin'] or c['manual_origin'] or c['deleted_at'] or c['owner_id'] or c['stage']!='Novo contato':
        return False
    pause=db.execute("SELECT created,details FROM audit WHERE contact_id=? AND action='Qualificação encaminhada à equipe' ORDER BY id DESC LIMIT 1",(c['id'],)).fetchone()
    if not pause or time.time()-created>=WINDOW:
        return False
    progress=db.execute('SELECT cycle FROM qualification_progress WHERE contact_id=?',(c['id'],)).fetchone()
    cycle=progress['cycle'].removesuffix(':cadence2') if progress else ''
    cycle=cycle.removeprefix('recovered-reply:')
    identifiable=cycle and not cycle.startswith(('legacy:','recovered:','repaired:'))
    fresh=created>pause['created'] or (created>=int(pause['created']) and identifiable and incoming_id and incoming_id!=cycle)
    if not fresh:
        return False
    try:
        return json.loads(pause['details']).get('motivo') in TECHNICAL_PAUSES
    except (ValueError,TypeError):
        return False


def process_answer(db, cid, incoming_id, body, created, audit):
    config = settings(db)
    c = db.execute('SELECT * FROM contacts WHERE id=?', (cid,)).fetchone()
    if not c:return
    if config['enabled']:c=reopen_auto_lost(db,c,created,audit)
    if config['enabled'] and can_resume_after_reply(db,c,created,incoming_id):
        db.execute("UPDATE contacts SET qualification_state=? WHERE id=?",('waiting_city' if c['lead_profile'] else 'waiting_profile',cid))
        audit(db,'Assistente retomado após nova resposta do cliente',cid,actor='Assistente Sais Blue')
        c=db.execute('SELECT * FROM contacts WHERE id=?',(cid,)).fetchone()
    if not config['enabled'] or c['deleted_at'] or not c['ad_origin'] or c['manual_origin']:
        return
    if c['qualification_state'] in ('human','completed','no_response',EXCLUSIVE_PARTNER_STEP):
        if c['lead_profile']==LABEL_PROFILE and c['qualification_state'] in ('human','completed'):
            p=db.execute('SELECT label_data FROM qualification_progress WHERE contact_id=?',(cid,)).fetchone()
            if p:
                old=json.loads(p['label_data']);data=label_details(body,old)
                if data!=old:save_label_details(db,cid,data,audit)
        return
    if time.time()-created>=WINDOW or created<c['qualification_last_at']-120:
        return
    created=max(created,c['qualification_last_at'])
    value = normalize(body)
    if value in ('parar','pare','sair','cancelar','stop') or re.search(r'\bnao (?:quero|desejo) (?:mais |receber )?mensagens\b', value):
        handover(db, cid, audit, 'Cliente pediu para interromper mensagens automáticas')
        return
    if c['qualification_state'] == 'not_started' and (c['owner'] != 'Sem responsável' or c['stage'] != 'Novo contato'):
        return
    db.execute('INSERT OR IGNORE INTO qualification_progress(contact_id) VALUES(?)',(cid,))
    progress = db.execute('SELECT * FROM qualification_progress WHERE contact_id=?',(cid,)).fetchone()
    parsed=parse_profile(body)
    recent=[m['body'] for m in reversed(db.execute("SELECT body FROM messages WHERE contact_id=? AND direction='in' AND channel='meta' AND created>=? ORDER BY created DESC,rowid DESC LIMIT 4",(cid,created-120)).fetchall())]
    denies_profile=rejects_profile(body)
    if not parsed and not c['lead_profile'] and not denies_profile:
        for count in range(2,len(recent)+1):
            joined=' '.join(recent[-count:])
            if len(joined)<=300:
                parsed=parse_profile(joined)
                if parsed:break
        if not parsed:
            # A response can arrive several minutes after the earlier profile
            # answer. Consult this customer's received history, without starting
            # a recovery job or changing other conversations.
            for message in db.execute("SELECT body FROM messages WHERE contact_id=? AND direction='in' AND channel='meta' AND created BETWEEN ? AND ? ORDER BY created DESC,rowid DESC LIMIT 32",(cid,created-WINDOW,created)):
                parsed=parse_profile(message['body'])
                if parsed:break
    # A brand can contain words such as "Revenda". Do not interpret a direct
    # answer to the brand question as an unsolicited change of client profile.
    label_context=c['lead_profile']==LABEL_PROFILE and c['qualification_state']=='waiting_label'
    profile=LABEL_PROFILE if label_context else (parsed or c['lead_profile'])
    pending_city=progress['city_text'] or (normalize(c['city']) if c['city_id'] else '')
    pending_state=progress['state_text'] or (c['state'] if c['city_id'] else '')
    city=CITY_LOOKUP.get((pending_city,pending_state))
    explicit_location=bool(re.search(r'\b(?:sou de|moro|minha cidade|cidade de|meu estado|uf)\b',value))
    if not label_context or explicit_location:
        pending_city,pending_state,city=conversation_location(body,pending_city,pending_state)
    if not city and (pending_city,pending_state)==(progress['city_text'],progress['state_text']):
        fragments=recent
        for count in range(2,len(fragments)+1):
            joined=' '.join(fragments[-count:])
            if len(joined)>160:
                continue
            name,uf,match=conversation_location(joined,pending_city,pending_state)
            if match or (name,uf)!=(pending_city,pending_state):
                pending_city,pending_state,city=name,uf,match
                break

    data=json.loads(progress['label_data'])
    previous_data=dict(data)
    if profile==LABEL_PROFILE:
        for fragment in recent:data=label_details(fragment,data)
        asked_field='volume' if data.get('brand') or data.get('brand_declined') else ('brand' if data.get('volume') or data.get('volume_declined') else 'both')
        data=label_details(body,data,free_answer=label_context and bool(progress['label_asked_at']),asked_field=asked_field)
        skip_optional=label_context and answer_intent(body)=='human'
        if skip_optional or (label_context and data.get('questions',0)>=2 and not label_complete(data) and answer_intent(body) in ('','ack','greeting')):
            for field in ('brand','volume'):
                if not data.get(field):data[field+'_declined']=True
        save_label_details(db,cid,data,audit)
    step='completed' if profile and city else ('waiting_city' if profile else 'waiting_profile')
    if step=='completed' and profile==LABEL_PROFILE and not label_complete(data):step='waiting_label'
    unchanged=step==c['qualification_state'] and profile==c['lead_profile'] and (pending_city,pending_state)==(progress['city_text'],progress['state_text']) and data==previous_data
    asked=db.execute("SELECT created FROM messages WHERE contact_id=? AND automation=1 AND automation_kind='question' AND automation_step=? AND status IN ('accepted','sent','delivered','read','sending','uncertain') ORDER BY created DESC LIMIT 1",(cid,step)).fetchone()
    intent=answer_intent(body)
    dialogue=bool(intent and intent!='ack' and (intent!=progress['last_intent'] or time.time()-progress['last_intent_at']>=120))
    suppress=unchanged and asked and time.time()-asked['created']<120 and not dialogue
    attempt=c['qualification_attempts']+1 if step==c['qualification_state'] else 0
    question=label_question(data) if step=='waiting_label' else next_question(profile,pending_city,pending_state,attempt)
    introduced=db.execute("SELECT 1 FROM messages WHERE contact_id=? AND automation=1 AND status IN ('accepted','sent','delivered','read','sending','uncertain') LIMIT 1",(cid,)).fetchone()
    reply,intent=conversational_reply(body,profile,c['lead_profile'],pending_city,pending_state,question,first=not introduced) if step!='completed' else (COMPLETION,'')
    cancel_pending(db, cid)
    db.execute('UPDATE contacts SET lead_profile=?,qualification_state=?,qualification_attempts=?,qualification_last_at=?,updated=?,revision=revision+1 WHERE id=?',
               (profile,step,attempt,created,time.time(),cid))
    db.execute('''UPDATE qualification_progress SET city_text=?,state_text=?,cycle=?,anchor=?,reminders_sent=0,
                  next_due=0,closed_reason=?,cadence_version=2 WHERE contact_id=?''',
               (pending_city,pending_state,incoming_id,created,'completed' if step=='completed' else '',cid))
    if city:
        db.execute('UPDATE contacts SET city_id=?,city=?,state=? WHERE id=?',(city['id'],city['name'],city['state'],cid))
    if step=='completed':
        audit(db, 'Perfil e localização qualificados', cid, {'perfil':profile,'cidade':city['name'],'uf':city['state']}, actor='Assistente Sais Blue')
        if refer_exclusive_consumer(db,cid,profile,city,audit):
            step=EXCLUSIVE_PARTNER_STEP
            reply=exclusive_partner_reply(city)
        else:
            assign_qualified(db,cid,c['owner_id'],config,profile,city,audit)
    if suppress:
        due=0 if step=='waiting_label' else next_reminder_due(created,0,time.time())
        db.execute('UPDATE qualification_progress SET next_due=?,label_due=? WHERE contact_id=?',(due,progress['label_due'] if step=='waiting_label' else 0,cid))
        return
    if step=='waiting_label':
        data['questions']=data.get('questions',0)+1
        db.execute('UPDATE qualification_progress SET label_data=? WHERE contact_id=?',(json.dumps(data,ensure_ascii=False),cid))
    db.execute('UPDATE qualification_progress SET last_intent=?,last_intent_at=? WHERE contact_id=?',(intent,time.time(),cid))
    enqueue(db,cid,incoming_id,reply,step,cycle=incoming_id)



def assign_qualified(db, cid, previous_owner, config, profile, city, audit):
    current=db.execute('SELECT owner_id,owner,ad_origin,manual_origin,deleted_at FROM contacts WHERE id=?',(cid,)).fetchone()
    if not current or current['owner_id'] or current['owner']!='Sem responsável' or not current['ad_origin'] or current['manual_origin'] or current['deleted_at']:
        return None
    consumer=False
    if profile==LABEL_PROFILE:
        person=primary_administrator(db)
    elif config['assignment_mode']!='regional':
        return None
    else:
        group=routing_group(profile,city['state'])
        owners=config.get('regional_owners',{})
        consumer=group=='consumers'
        if consumer:
            turn=db.execute("SELECT value FROM crm_settings WHERE key='qualification_consumer_turn'").fetchone()
            group='maria' if turn and turn['value']=='maria' else 'grasi'
            ids=(owners.get('grasi',''),owners.get('maria',''))
            ready=len(set(ids))==2 and all(ids) and db.execute('SELECT COUNT(*) FROM users WHERE id IN (?,?) AND active=1',ids).fetchone()[0]==2
            person=db.execute('SELECT id,name FROM users WHERE id=? AND active=1',(owners.get(group,''),)).fetchone() if ready else None
        else:
            person=db.execute('SELECT id,name FROM users WHERE id=? AND active=1',(owners.get(group,''),)).fetchone()
    if person:
        db.execute('UPDATE contacts SET owner=?,owner_id=? WHERE id=?',(person['name'],person['id'],cid))
        if consumer:
            # The webhook/worker holds BEGIN IMMEDIATE: assigning the lead and
            # advancing the turn commit together, including concurrent arrivals.
            db.execute("INSERT INTO crm_settings VALUES('qualification_consumer_turn',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",('maria' if group=='grasi' else 'grasi',))
        saved=db.execute("SELECT value FROM crm_settings WHERE key='qualification'").fetchone()
        if saved and config.get('regional_owners',{}).get('maria'):
            stored=json.loads(saved['value'])
            if 'maria' not in stored.get('regional_owners',{}):
                stored.setdefault('regional_owners',{})['maria']=config['regional_owners']['maria']
                db.execute("UPDATE crm_settings SET value=? WHERE key='qualification'",(json.dumps(stored),))
        notify_assigned(db,cid,previous_owner)
        audit(db,'Responsável atribuído',cid,{'responsável':person['name'],'perfil':profile,'uf':city['state']},actor='Assistente Sais Blue')
    else:
        audit(db,'Atribuição pendente',cid,{'motivo':'Responsável do perfil indisponível; equipe deve assumir'},actor='Assistente Sais Blue')
    return person


def repair_waiting_locations(db, audit):
    """Use already received data once, without sending a new WhatsApp message."""
    key='qualification_location_catalog_v2'
    config=settings(db)
    if not config['enabled'] or db.execute('SELECT 1 FROM crm_settings WHERE key=?',(key,)).fetchone():
        return
    for paused in db.execute("SELECT * FROM contacts WHERE ad_origin=1 AND manual_origin=0 AND deleted_at=0 AND owner_id='' AND qualification_state='human'").fetchall():
        latest=db.execute("SELECT id,body,created FROM messages WHERE contact_id=? AND direction='in' AND channel='meta' ORDER BY created DESC,rowid DESC LIMIT 1",(paused['id'],)).fetchone()
        if latest and can_resume_after_reply(db,paused,latest['created'],latest['id']):
            process_answer(db,paused['id'],'recovered-reply:'+latest['id'],latest['body'],latest['created'],audit)
    rows=db.execute("SELECT * FROM contacts WHERE ad_origin=1 AND manual_origin=0 AND deleted_at=0 AND owner_id='' AND qualification_state IN ('waiting_profile','waiting_city')").fetchall()
    for c in rows:
        history=db.execute("SELECT id,body,created FROM messages WHERE contact_id=? AND direction='in' AND channel='meta' ORDER BY created DESC,rowid DESC LIMIT 32",(c['id'],)).fetchall()
        if not history:
            continue
        name,state='', ''
        profile=c['lead_profile']
        for message in reversed(history):
            if not c['lead_profile'] and not rejects_profile(history[0]['body']):
                profile=parse_profile(message['body']) or profile
            name,state,_=accumulate_location(message['body'],name,state)
        city=CITY_LOOKUP.get((normalize(c['city']),c['state'])) if c['city_id'] else CITY_LOOKUP.get((name,state))
        if profile and not c['lead_profile'] and not city:
            db.execute('UPDATE contacts SET lead_profile=?,updated=?,revision=revision+1 WHERE id=?',(profile,time.time(),c['id']))
            audit(db,'Perfil aproveitado do histórico',c['id'],{'perfil':profile},actor='Assistente Sais Blue')
            if time.time()-history[0]['created']<WINDOW:
                process_answer(db,c['id'],'recovered-profile:'+history[0]['id'],'',history[0]['created'],audit)
            else:
                db.execute("UPDATE contacts SET qualification_state='waiting_city' WHERE id=?",(c['id'],))
            continue
        if not city or (c['city_id'] and profile==c['lead_profile']):
            continue
        name,state=normalize(city['name']),city['state']
        if profile==LABEL_PROFILE:
            # Recover data from older conversations without bypassing the new
            # optional brand question or changing an existing human assignment.
            db.execute("UPDATE contacts SET city_id=?,city=?,state=?,lead_profile=?,qualification_state='waiting_city',updated=?,revision=revision+1 WHERE id=?",(city['id'],city['name'],city['state'],profile,time.time(),c['id']))
            db.execute('INSERT OR IGNORE INTO qualification_progress(contact_id) VALUES(?)',(c['id'],))
            db.execute('UPDATE qualification_progress SET city_text=?,state_text=? WHERE contact_id=?',(name,state,c['id']))
            if time.time()-history[0]['created']<WINDOW:
                process_answer(db,c['id'],'recovered-label:'+history[0]['id'],history[0]['body'],history[0]['created'],audit)
            else:
                info={}
                for message in reversed(history):info=label_details(message['body'],info)
                save_label_details(db,c['id'],info,audit)
                handover(db,c['id'],audit,'Marca própria identificada no histórico; janela de envio encerrada')
                assign_qualified(db,c['id'],c['owner_id'],config,LABEL_PROFILE,city,audit)
            continue
        cancel_pending(db,c['id'])
        step='completed' if profile else 'waiting_profile'
        db.execute('UPDATE contacts SET city_id=?,city=?,state=?,lead_profile=?,qualification_state=?,updated=?,revision=revision+1 WHERE id=?',
                   (city['id'],city['name'],city['state'],profile,step,time.time(),c['id']))
        db.execute('INSERT OR IGNORE INTO qualification_progress(contact_id,cycle,anchor) VALUES(?,?,?)',(c['id'],'repaired:'+history[0]['id'],history[0]['created']))
        db.execute('UPDATE qualification_progress SET city_text=?,state_text=?,closed_reason=?,next_due=? WHERE contact_id=?',
                   (name,state,'completed' if profile else '',0 if profile else history[0]['created']+REMINDER_OFFSETS[0],c['id']))
        audit(db,'Localização aproveitada do histórico',c['id'],{'cidade':city['name'],'uf':city['state'],'mensagem_enviada':False},actor='Assistente Sais Blue')
        if profile and not refer_exclusive_consumer(db,c['id'],profile,city,audit):
            assign_qualified(db,c['id'],c['owner_id'],config,profile,city,audit)
    db.execute('INSERT INTO crm_settings VALUES(?,?)',(key,'done'))


def next_reminder_due(anchor, count, current):
    if count>=len(REMINDER_OFFSETS)+1:
        return 0
    target=anchor+(REMINDER_OFFSETS[count] if count<len(REMINDER_OFFSETS) else FINAL_REMINDER_AFTER)
    floor=current+(REMINDER_OFFSETS[0] if count==0 else MIN_REMINDER_GAP)
    deadline=anchor+FINAL_REMINDER_AFTER
    return min(max(target,floor),deadline) if floor<=deadline else 0


def migrate_cadence(db):
    if not settings(db)['enabled']:
        return
    for p in db.execute('SELECT * FROM qualification_progress WHERE cadence_version=1').fetchall():
        c=db.execute('SELECT * FROM contacts WHERE id=?',(p['contact_id'],)).fetchone()
        active=c['ad_origin'] and not c['manual_origin'] and not c['deleted_at'] and c['qualification_state'] in ('waiting_profile','waiting_city')
        cycle=p['cycle']+':cadence2'
        db.execute("UPDATE messages SET status='cancelled' WHERE contact_id=? AND automation=1 AND automation_kind IN ('reminder','final') AND status='queued'",(c['id'],))
        count=p['reminders_sent']
        due=0
        reason=p['closed_reason']
        if active and not reason:
            sent=db.execute("SELECT MAX(created) FROM messages WHERE contact_id=? AND automation=1 AND status IN ('accepted','sent','delivered','read','uncertain','sending')",(c['id'],)).fetchone()[0] or p['anchor']
            target=p['anchor']+(REMINDER_OFFSETS[count] if count<len(REMINDER_OFFSETS) else FINAL_REMINDER_AFTER)
            due=max(target,sent+MIN_REMINDER_GAP) if count else max(target,time.time()+REMINDER_OFFSETS[0])
            due=min(due,p['anchor']+FINAL_REMINDER_AFTER)
            if count>=len(REMINDER_OFFSETS)+1:
                due,reason=0,'finished'
            for message in db.execute("SELECT id FROM messages WHERE contact_id=? AND automation=1 AND automation_kind='question' AND status='queued'",(c['id'],)).fetchall():
                text=next_question(c['lead_profile'],p['city_text'],p['state_text'])
                introduced=db.execute("SELECT 1 FROM messages WHERE contact_id=? AND automation=1 AND status IN ('accepted','sent','delivered','read') LIMIT 1",(c['id'],)).fetchone()
                db.execute('UPDATE messages SET body=?,automation_cycle=? WHERE id=?',(('' if introduced else WELCOME)+text,cycle,message['id']))
        db.execute('UPDATE qualification_progress SET cadence_version=2,cycle=?,reminders_sent=?,next_due=?,closed_reason=? WHERE contact_id=?',
                   (cycle,count,due,reason,c['id']))


def migrate_rules(db, audit):
    """Apply the revised ad routing once; preserve manual opportunities and stages."""
    config=settings(db)
    key='qualification_rules_20261109_6'
    if not config['enabled'] or db.execute('SELECT 1 FROM crm_settings WHERE key=?',(key,)).fetchone():
        return
    if config['assignment_mode']=='regional':
        chai=db.execute('SELECT id,name FROM users WHERE id=? AND active=1',(config.get('regional_owners',{}).get('chai',''),)).fetchone()
        if not chai:
            return
        for c in db.execute("SELECT * FROM contacts WHERE ad_origin=1 AND manual_origin=0 AND deleted_at=0 AND lead_profile='Lojista' AND stage NOT IN ('Ganho','Perdido') AND owner_id<>?",(chai['id'],)).fetchall():
            # Unfinished questions still wait for location before assignment.
            if c['qualification_state'] not in ('completed','human') or not c['city_id']:
                continue
            db.execute('UPDATE contacts SET owner=?,owner_id=?,updated=?,revision=revision+1 WHERE id=?',(chai['name'],chai['id'],time.time(),c['id']))
            notify_assigned(db,c['id'],c['owner_id'])
            audit(db,'Regra de Lojista aplicada',c['id'],{'responsável':chai['name'],'motivo':'Todo Lojista direcionado à Chai'},actor='Assistente Sais Blue')
    db.execute('INSERT INTO crm_settings VALUES(?,?)',(key,'done'))


def resume_legacy_questions(db, audit):
    key='qualification_resume_unrecognized_v1'
    if not settings(db)['enabled'] or db.execute('SELECT 1 FROM crm_settings WHERE key=?',(key,)).fetchone():
        return
    for c in db.execute("SELECT * FROM contacts WHERE ad_origin=1 AND manual_origin=0 AND deleted_at=0 AND stage='Novo contato' AND owner_id='' AND qualification_state='human' AND qualification_attempts>=1").fetchall():
        last=db.execute("SELECT details FROM audit WHERE contact_id=? AND action='Qualificação encaminhada à equipe' ORDER BY id DESC LIMIT 1",(c['id'],)).fetchone()
        if not last or json.loads(last['details']).get('motivo')!='Respostas não identificadas; conferir os campos pendentes':
            continue
        db.execute('UPDATE contacts SET qualification_state=?,qualification_attempts=0,updated=?,revision=revision+1 WHERE id=?',('waiting_city' if c['lead_profile'] else 'waiting_profile',time.time(),c['id']))
        db.execute('INSERT OR IGNORE INTO qualification_progress(contact_id) VALUES(?)',(c['id'],))
        name,uf='',''
        for message in reversed(db.execute("SELECT body FROM messages WHERE contact_id=? AND direction='in' AND channel='meta' ORDER BY created DESC,rowid DESC LIMIT 12",(c['id'],)).fetchall()):
            name,uf,_=accumulate_location(message['body'],name,uf)
        last_in=db.execute("SELECT MAX(created) FROM messages WHERE contact_id=? AND direction='in' AND channel='meta'",(c['id'],)).fetchone()[0] or c['qualification_last_at']
        db.execute("UPDATE qualification_progress SET city_text=?,state_text=?,cycle=?,anchor=?,next_due=?,reminders_sent=0,closed_reason='' WHERE contact_id=?",(name,uf,'recovered:'+c['id'],last_in,min(time.time()+300,last_in+FINAL_REMINDER_AFTER),c['id']))
        audit(db,'Qualificação retomada sem limite de duas respostas',c['id'],actor='Assistente Sais Blue')
        if c['lead_profile'] and CITY_LOOKUP.get((name,uf)) and time.time()-last_in<WINDOW:
            process_answer(db,c['id'],'recovered:'+c['id'],'',last_in,audit)
    db.execute('INSERT INTO crm_settings VALUES(?,?)',(key,'done'))


def seed_legacy_timers(db,current):
    db.execute('''INSERT OR IGNORE INTO qualification_progress(contact_id,cycle,anchor,next_due,cadence_version)
        SELECT c.id,'legacy:'||c.id,MAX(m.created),MIN(?,MAX(m.created)+?),2
        FROM contacts c JOIN messages m ON m.contact_id=c.id AND m.direction='in' AND m.channel='meta'
        WHERE NOT EXISTS(SELECT 1 FROM qualification_progress p WHERE p.contact_id=c.id) AND c.ad_origin=1 AND c.manual_origin=0 AND c.deleted_at=0 AND c.qualification_state IN ('waiting_profile','waiting_city')
        GROUP BY c.id''',(current+REMINDER_OFFSETS[0],FINAL_REMINDER_AFTER))


def use_answer_before_reminder(db,c,progress,last,audit):
    """Check only this already due contact; keep the existing reminder limit."""
    if c['lead_profile'] or c['qualification_state']!='waiting_profile':return False
    history=db.execute("SELECT body FROM messages WHERE contact_id=? AND direction='in' AND channel='meta' AND created BETWEEN ? AND ? ORDER BY created DESC,rowid DESC LIMIT 32",
                       (c['id'],last-WINDOW,last)).fetchall()
    for message in history:
        value=normalize(message['body'])
        stopped=value in ('parar','pare','sair','cancelar','stop') or re.search(r'\bnao (?:quero|desejo) (?:mais |receber )?mensagens\b',value)
        if stopped:
            handover(db,c['id'],audit,'Cliente pediu para interromper mensagens automáticas');return True
        profile=parse_profile(message['body'])
        if profile and profile!=LABEL_PROFILE:
            process_answer(db,c['id'],'profile-before-reminder:'+progress['cycle'],profile,last,audit)
            updated=db.execute('SELECT lead_profile,qualification_state FROM contacts WHERE id=?',(c['id'],)).fetchone()
            if not updated['lead_profile']:return False
            if updated['qualification_state'] in ('waiting_profile','waiting_city'):
                count=min(progress['reminders_sent']+1,len(REMINDER_OFFSETS)+1)
                db.execute('UPDATE qualification_progress SET reminders_sent=?,next_due=0 WHERE contact_id=?',(count,c['id']))
            audit(db,'Perfil aproveitado antes da retomada',c['id'],{'perfil':profile},actor='Assistente Sais Blue')
            return True
        if profile==LABEL_PROFILE or rejects_profile(message['body']):break
    return False


def schedule_reminder(db, audit, *, legacy=True):
    """One durable timer per unanswered question; no catch-up message bursts."""
    if not settings(db)['enabled']:
        return
    current=time.time()
    if legacy:seed_legacy_timers(db,current)
    progress=db.execute('SELECT * FROM qualification_progress WHERE next_due>0 AND next_due<=? ORDER BY next_due,contact_id LIMIT 1',(current,)).fetchone()
    if not progress:
        return
    c=db.execute('SELECT * FROM contacts WHERE id=?',(progress['contact_id'],)).fetchone()
    if c['deleted_at'] or not c['ad_origin'] or c['manual_origin'] or c['qualification_state'] not in ('waiting_profile','waiting_city'):
        db.execute("UPDATE qualification_progress SET next_due=0,closed_reason='paused' WHERE contact_id=?",(c['id'],))
        return
    last=db.execute("SELECT MAX(created) FROM messages WHERE contact_id=? AND direction='in' AND channel='meta'",(c['id'],)).fetchone()[0]
    if not last or current-last>=WINDOW:
        db.execute("UPDATE qualification_progress SET next_due=0,closed_reason='window_closed' WHERE contact_id=?",(c['id'],))
        audit(db,'Retomadas aguardam nova mensagem do cliente',c['id'],{'motivo':'Janela de 24 horas encerrada'},actor='Assistente Sais Blue')
        return
    if use_answer_before_reminder(db,c,progress,last,audit):return
    final_at=progress['anchor']+FINAL_REMINDER_AFTER
    final=current>=final_at or progress['reminders_sent']>=len(REMINDER_OFFSETS)
    if not final and current>=final_at-MIN_REMINDER_GAP:
        db.execute('UPDATE qualification_progress SET next_due=? WHERE contact_id=?',(final_at,c['id']))
        return
    index=len(REMINDER_OFFSETS)+1 if final else progress['reminders_sent']+1
    reply=reminder_text(c['lead_profile'],progress['city_text'],progress['state_text'],index,final)
    enqueue(db,c['id'],f'reminder:{progress["cycle"]}:{index}',reply,c['qualification_state'],kind='final' if final else 'reminder',cycle=progress['cycle'])
    db.execute('UPDATE qualification_progress SET next_due=0 WHERE contact_id=?',(c['id'],))


def schedule_after_send(db, row):
    progress=db.execute('SELECT * FROM qualification_progress WHERE contact_id=?',(row['contact_id'],)).fetchone()
    if not progress or (row['automation_cycle'] and row['automation_cycle']!=progress['cycle']):
        return
    c=db.execute('SELECT qualification_state FROM contacts WHERE id=?',(row['contact_id'],)).fetchone()
    if c['qualification_state']=='waiting_label':
        if row['automation_step']=='waiting_label':
            due=min(time.time()+LABEL_WAIT,progress['anchor']+WINDOW-1)
            db.execute('UPDATE qualification_progress SET label_asked_at=?,label_due=?,next_due=0 WHERE contact_id=?',(time.time(),due,row['contact_id']))
        return
    if c['qualification_state'] not in ('waiting_profile','waiting_city'):
        return
    total=len(REMINDER_OFFSETS)+1
    count=total if row['automation_kind']=='final' else progress['reminders_sent']+(1 if row['automation_kind']=='reminder' else 0)
    due=next_reminder_due(progress['anchor'],count,time.time())
    reason='finished' if count>=total else ('window_margin' if not due else '')
    db.execute('UPDATE qualification_progress SET reminders_sent=?,next_due=?,closed_reason=? WHERE contact_id=?',
               (count,due,reason,row['contact_id']))


def process_outbox(app, connect, transmit, audit):
    """Claim one send durably. Never retry an ambiguous network result."""
    with app.app_context(), connect(app) as db:
        current=time.time();maintenance=app.config['TESTING'] or current>=app.extensions.get('qualification_maintenance_due',0)
        if not maintenance:
            enabled=settings(db)['enabled']
            queued=db.execute("SELECT 1 FROM messages WHERE automation=1 AND status='queued' LIMIT 1").fetchone()
            stale=db.execute("SELECT 1 FROM messages WHERE automation=1 AND status='sending' AND send_started<? LIMIT 1",(current-120,)).fetchone()
            due=db.execute('SELECT 1 FROM qualification_progress WHERE next_due>0 AND next_due<=? LIMIT 1',(current,)).fetchone() if enabled else None
            label=db.execute('SELECT 1 FROM qualification_progress WHERE label_due>0 AND label_due<=? LIMIT 1',(current,)).fetchone() if enabled else None
            if not (queued or stale or due or label):return False
        db.execute('BEGIN IMMEDIATE')
        stale = db.execute("SELECT * FROM messages WHERE automation=1 AND status='sending' AND send_started<?", (time.time()-120,)).fetchall()
        for row in stale:
            db.execute("UPDATE messages SET status='uncertain' WHERE id=?", (row['id'],))
            if not row['automation_cycle'] or db.execute('SELECT 1 FROM qualification_progress WHERE contact_id=? AND cycle=?',(row['contact_id'],row['automation_cycle'])).fetchone():
                handover(db, row['contact_id'], audit, 'Envio interrompido; conferir histórico antes de reenviar')
        if maintenance:
            resume_legacy_questions(db,audit)
            migrate_rules(db,audit)
            repair_waiting_locations(db,audit)
            migrate_cadence(db)
            if settings(db)['enabled']:seed_legacy_timers(db,current)
            close_unresponsive(db,audit)
            app.extensions['qualification_maintenance_due']=current+60
        service_label_timers(db,audit)
        schedule_reminder(db,audit,legacy=False)
        row = db.execute("SELECT * FROM messages WHERE automation=1 AND status='queued' ORDER BY created,id LIMIT 1").fetchone()
        if not row:
            return False
        c = db.execute('SELECT * FROM contacts WHERE id=?', (row['contact_id'],)).fetchone()
        last = db.execute("SELECT MAX(created) FROM messages WHERE contact_id=? AND direction='in' AND channel='meta'", (c['id'],)).fetchone()[0]
        current_cycle = not row['automation_cycle'] or db.execute('SELECT 1 FROM qualification_progress WHERE contact_id=? AND cycle=?',(c['id'],row['automation_cycle'])).fetchone()
        if c['deleted_at'] or not settings(db)['enabled'] or c['qualification_state'] != row['automation_step'] or not last or time.time()-last >= WINDOW or not current_cycle:
            db.execute("UPDATE messages SET status='cancelled' WHERE id=?", (row['id'],))
            if last and time.time()-last>=WINDOW and current_cycle:
                db.execute("UPDATE qualification_progress SET next_due=0,closed_reason='window_closed' WHERE contact_id=?",(c['id'],))
                if c['qualification_state']=='waiting_label' and c['lead_profile']==LABEL_PROFILE:
                    finish_label(db,c['id'],audit,missing=True)
                    audit(db,'Marca própria encaminhada com dados disponíveis',c['id'],{'motivo':'Pergunta opcional não enviada antes do encerramento da janela'},actor='Assistente Sais Blue')
            return True
        # Upgrade only unsent automatic confirmations, including older queued
        # messages containing the responsible person's name. Preserve history.
        if row['automation_step']=='completed' and row['body']!=COMPLETION:
            db.execute('UPDATE messages SET body=? WHERE id=?',(COMPLETION,row['id']))
            row=db.execute('SELECT * FROM messages WHERE id=?',(row['id'],)).fetchone()
        if not app.config['META_ACCESS_TOKEN'] or not app.config['META_PHONE_NUMBER_ID']:
            db.execute("UPDATE messages SET status='failed' WHERE id=?", (row['id'],))
            handover(db, c['id'], audit, 'Credenciais de envio indisponíveis')
            return True
        db.execute("UPDATE messages SET status='sending',send_started=? WHERE id=? AND status='queued'", (time.time(), row['id']))
    body=profile_menu(row['body']) if row['automation_step']=='waiting_profile' and row['automation_kind']!='final' else row['body']
    result = transmit(app, c['phone'], body)
    with app.app_context(), connect(app) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('UPDATE messages SET status=?,external_id=?,error_code=?,error_detail=? WHERE id=?', (*result, row['id']))
        db.execute('UPDATE contacts SET updated=? WHERE id=?', (time.time(), c['id']))
        if result[0]=='accepted':
            schedule_after_send(db,row)
        elif not row['automation_cycle'] or db.execute('SELECT 1 FROM qualification_progress WHERE contact_id=? AND cycle=?',(c['id'],row['automation_cycle'])).fetchone():
            handover(db, c['id'], audit, 'Envio automático falhou ou ficou sem confirmação')
    return True
