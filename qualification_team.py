"""One-time reassignment of the former Grasi portfolio, without WhatsApp sends."""
import json
import time

from qualification import ACTIVE_STEPS, settings

TRANSITION_KEY='grasi_team_transition_20261209'


def transition_status(db):
    row=db.execute('SELECT value FROM crm_settings WHERE key=?',(TRANSITION_KEY,)).fetchone()
    return json.loads(row['value']) if row else None


def apply_grasi_transition(db):
    # Resolve identities only from the administrator's previously saved IDs.
    # Fresh installations never disable a person by matching their name.
    if not db.in_transaction:db.execute('BEGIN IMMEDIATE')
    record=transition_status(db) or {'state':'pending','access_revoked':False}
    if record['state']=='done':return record
    owners=settings(db).get('regional_owners',{})
    source_id=record.get('source_id') or owners.get('grasi','')
    if not source_id:return None
    record['source_id']=source_id
    def save():
        db.execute('INSERT INTO crm_settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                   (TRANSITION_KEY,json.dumps(record,ensure_ascii=False)))
        return record
    primary=db.execute("SELECT value FROM crm_settings WHERE key='workspace_admin'").fetchone()
    source=db.execute("SELECT id,name FROM users WHERE id=? AND role='member'",(source_id,)).fetchone()
    if not source or (primary and source_id==primary['value']) or source_id in (owners.get('chai'),owners.get('maria')):
        record['reason']='Confira as contas de Chai e Maria. A conta anterior da Grasi deve ser uma atendente distinta.'
        return save()
    record['source_name']=source['name']
    current=time.time()
    if not record['access_revoked']:
        db.execute('UPDATE users SET active=0 WHERE id=?',(source_id,))
        db.execute('DELETE FROM sessions WHERE user_id=?',(source_id,))
        db.execute('UPDATE push_subscriptions SET enabled=0 WHERE user_id=?',(source_id,))
        db.execute('INSERT INTO audit(actor,action,details,created) VALUES(?,?,?,?)',
                   ('Sistema','Acesso encerrado após saída da equipe',json.dumps({'user_id':source_id,'nome':source['name']},ensure_ascii=False),current))
        record['access_revoked']=True
    people={key:db.execute('SELECT id,name FROM users WHERE id=? AND active=1',(owners.get(key,''),)).fetchone()
            for key in ('chai','maria')}
    if not all(people.values()) or people['chai']['id']==people['maria']['id']:
        record['reason']='Selecione contas ativas e diferentes para Chai e Maria em Integrações para concluir a transferência.'
        return save()
    rows=db.execute("SELECT id,lead_profile FROM contacts WHERE owner_id=? AND stage<>'Perdido'",(source_id,)).fetchall()
    counts={'chai':0,'maria':0}
    events=[]
    for row in rows:
        key='chai' if row['lead_profile'] in ('Lojista','Revenda') else 'maria'
        counts[key]+=1
        events.append((row['id'],'Sistema','Carteira transferida após saída da equipe',
                       json.dumps({'antes':source['name'],'antes_id':source_id,'depois':people[key]['name'],
                                   'depois_id':people[key]['id'],'perfil':row['lead_profile']},ensure_ascii=False),current))
    db.executemany('INSERT INTO audit(contact_id,actor,action,details,created) VALUES(?,?,?,?,?)',events)
    # Pause existing automated questions as a normal human handoff would. This
    # migration neither sends messages nor changes internal follow-up dates.
    scope="SELECT id FROM contacts WHERE owner_id=? AND stage<>'Perdido'"
    db.execute("UPDATE messages SET status='cancelled' WHERE automation=1 AND status='queued' AND contact_id IN ("+scope+')',(source_id,))
    db.execute('UPDATE qualification_progress SET next_due=0,label_due=0 WHERE contact_id IN ('+scope+')',(source_id,))
    active=','.join('?' for _ in ACTIVE_STEPS)
    for key in ('chai','maria'):
        clause="lead_profile IN ('Lojista','Revenda')" if key=='chai' else "lead_profile NOT IN ('Lojista','Revenda')"
        person=people[key]
        db.execute('UPDATE contacts SET owner_id=?,owner=?,updated=?,revision=revision+1,qualification_state=CASE WHEN qualification_state IN ('+active+
                   ") THEN 'human' ELSE qualification_state END WHERE owner_id=? AND stage<>'Perdido' AND "+clause,
                   (person['id'],person['name'],current,*ACTIVE_STEPS,source_id))
    record.update(state='done',reason='',transferred=counts,completed_at=current,
                  targets={key:people[key]['id'] for key in people})
    return save()
