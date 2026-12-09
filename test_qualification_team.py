"""Reassign only the former Grasi portfolio, keeping every Lost card intact."""
import json
import unittest

import test_qualification as fixtures
from qualification_team import apply_grasi_transition, transition_status
from server import create_app, database


class TeamTransitionTest(unittest.TestCase):
    setUp=fixtures.QualificationTest.setUp
    tearDown=fixtures.QualificationTest.tearDown
    post=fixtures.QualificationTest.post

    def legacy(self, **owners):
        config={'enabled':False,'assignment_mode':'regional',
                'regional_owners':{'chai':'chai','grasi':'grasi','maria':'maria',**owners}}
        with database(self.app) as db:
            db.execute("INSERT INTO crm_settings VALUES('qualification',?)",(json.dumps(config),))

    def card(self,profile='',stage='Novo contato',owner='grasi'):
        if not hasattr(self,'number'):self.number=0
        self.number+=1
        result=self.post('/api/contacts',{'name':'Histórico '+str(self.number),'phone':f'555499997{self.number:04}',
                         'owner_id':owner,'lead_profile':profile,'stage':stage,'value':'200.50',
                         'note':'Observação anterior','city_id':'4309407','sold_on':'2026-12-01'})
        self.assertEqual(result.status_code,201,result.json)
        return result.json['id']

    def row(self,cid):
        with database(self.app) as db:return dict(db.execute('SELECT * FROM contacts WHERE id=?',(cid,)).fetchone())

    def restart(self):self.app=create_app(dict(self.app.config))

    def login(self,uid):
        client=self.app.test_client()
        result=client.post('/api/login',json={'email':uid+'@example.test','password':'fixture-password-123'})
        self.assertEqual(result.status_code,200)
        return client

    def test_upgrade_moves_every_nonlost_grasi_card_by_profile_and_preserves_data(self):
        self.legacy()
        cases=[('Consumidor Final','Novo contato','maria'),('Lojista','Em atendimento','chai'),
               ('Revenda','Negociação','chai'),('','Novo contato','maria'),
               ('Marca própria (PL/WL)','Novo contato','maria'),('Consumidor Final','Ganho','maria'),
               ('Consumidor Final','Perdido','grasi'),('Revenda','Perdido','grasi')]
        ids=[self.card(profile,stage) for profile,stage,_ in cases]
        other=self.card('Consumidor Final',owner='admin')
        promised=self.post('/api/followups',{'id':ids[0],'version':0,'mode':'promised',
                                           'last_conversation_on':'2026-12-08','next_on':'2026-12-18'})
        self.assertEqual(promised.status_code,200,promised.json)
        self.post('/api/messages',{'id':ids[0],'body':'Conversa registrada anteriormente'})
        before={cid:self.row(cid) for cid in ids+[other]}
        grasi=self.login('grasi')
        with database(self.app) as db:
            followups=[dict(r) for r in db.execute('SELECT * FROM followups ORDER BY contact_id')]
            sales=[dict(r) for r in db.execute('SELECT * FROM sales ORDER BY id')]
            messages=[dict(r) for r in db.execute('SELECT * FROM messages ORDER BY id')]
            db.execute("INSERT INTO push_subscriptions VALUES('former-device','grasi','https://push.example.test/former','fixture','fixture',1,1,1)")
        self.restart()
        for cid,(_,_,owner) in zip(ids,cases):
            after=self.row(cid)
            self.assertEqual(after['owner_id'],owner)
            if owner=='grasi':self.assertEqual(after,before[cid])
            else:
                for field in before[cid]:
                    if field not in ('owner_id','owner','updated','revision'):
                        self.assertEqual(after[field],before[cid][field],(cid,field))
                self.assertEqual(after['revision'],before[cid]['revision']+1)
        self.assertEqual(self.row(other),before[other])
        with database(self.app) as db:
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM followups ORDER BY contact_id')],followups)
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM sales ORDER BY id')],sales)
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM messages ORDER BY id')],messages)
            self.assertEqual(db.execute("SELECT active FROM users WHERE id='grasi'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions WHERE user_id='grasi'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT enabled FROM push_subscriptions WHERE id='former-device'").fetchone()[0],0)
            state=transition_status(db)
        self.assertEqual(state['transferred'],{'chai':2,'maria':4})
        self.assertEqual(state['state'],'done')
        self.assertEqual(grasi.get('/api/contacts').status_code,401)
        maria=self.login('maria');chai=self.login('chai')
        self.assertEqual({c['id'] for c in maria.get('/api/contacts').json['contacts']},{cid for cid,case in zip(ids,cases) if case[2]=='maria'})
        self.assertEqual({c['id'] for c in chai.get('/api/contacts').json['contacts']},{ids[1],ids[2]})
        self.assertEqual(maria.get('/api/contacts/'+ids[1]).status_code,404)
        self.assertIsNone(maria.get('/api/status').json['team_transition'])
        report=maria.get('/api/workspace?view=reports&sales_period=all').json
        self.assertEqual(report['stats']['sales']['value'],200.5)
        self.assertEqual(self.sent,[])

    def test_inactive_destination_defers_movement_but_revokes_former_access_then_retries(self):
        self.legacy();cid=self.card('Revenda');before=self.row(cid)
        with database(self.app) as db:db.execute("UPDATE users SET active=0 WHERE id='maria'")
        self.restart()
        self.assertEqual(self.row(cid),before)
        with database(self.app) as db:
            self.assertEqual(transition_status(db)['state'],'pending')
            self.assertEqual(db.execute("SELECT active FROM users WHERE id='grasi'").fetchone()[0],0)
        result=self.post('/api/team/update',{'id':'maria','active':True})
        self.assertEqual(result.status_code,200,result.json)
        self.assertEqual(self.row(cid)['owner_id'],'chai')
        self.assertEqual(self.client.get('/api/status').json['team_transition']['state'],'done')

    def test_completed_transfer_is_not_reapplied_after_restart_or_later_manual_assignment(self):
        self.legacy();cid=self.card('Consumidor Final');lost=self.card('Consumidor Final','Perdido')
        self.restart()
        c=self.row(cid)
        result=self.post('/api/update',{'id':cid,'revision':c['revision'],'owner_id':'chai'})
        self.assertEqual(result.status_code,200)
        snapshot=self.row(cid);lost_before=self.row(lost)
        with database(self.app) as db:count=db.execute("SELECT COUNT(*) FROM audit WHERE action='Carteira transferida após saída da equipe'").fetchone()[0]
        self.restart();self.restart()
        self.assertEqual(self.row(cid),snapshot);self.assertEqual(self.row(lost),lost_before)
        with database(self.app) as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM audit WHERE action='Carteira transferida após saída da equipe'").fetchone()[0],count)

    def test_transfer_and_access_revocation_roll_back_together_on_failure(self):
        self.legacy();cid=self.card('Consumidor Final');before=self.row(cid)
        with self.assertRaisesRegex(RuntimeError,'transaction fixture'):
            with database(self.app) as db:
                apply_grasi_transition(db)
                raise RuntimeError('transaction fixture')
        self.assertEqual(self.row(cid),before)
        with database(self.app) as db:
            self.assertIsNone(transition_status(db))
            self.assertEqual(db.execute("SELECT active FROM users WHERE id='grasi'").fetchone()[0],1)

    def test_fresh_settings_do_not_retire_any_account_by_name_or_accept_a_new_source_id(self):
        self.post('/api/automation',{'enabled':True,'assignment_mode':'regional',
                  'regional_owners':{'chai':'chai','maria':'maria','grasi':'grasi'}})
        cid=self.card('Consumidor Final');before=self.row(cid)
        self.restart()
        self.assertEqual(self.row(cid),before)
        with database(self.app) as db:
            self.assertIsNone(transition_status(db))
            self.assertEqual(db.execute("SELECT active FROM users WHERE id='grasi'").fetchone()[0],1)

    def test_misconfigured_source_never_disables_primary_admin_or_a_destination(self):
        self.legacy(grasi='admin')
        self.restart()
        with database(self.app) as db:
            self.assertEqual(db.execute("SELECT active FROM users WHERE id='admin'").fetchone()[0],1)
            self.assertEqual(transition_status(db)['state'],'pending')
        with database(self.app) as db:
            db.execute('DELETE FROM crm_settings WHERE key=?',('grasi_team_transition_20261209',))
            config=json.loads(db.execute("SELECT value FROM crm_settings WHERE key='qualification'").fetchone()[0])
            config['regional_owners']['grasi']='maria'
            db.execute("UPDATE crm_settings SET value=? WHERE key='qualification'",(json.dumps(config),))
        self.restart()
        with database(self.app) as db:self.assertEqual(db.execute("SELECT active FROM users WHERE id='maria'").fetchone()[0],1)

    def test_deleted_cards_follow_same_stage_rule_and_transferred_pending_bot_is_paused(self):
        self.legacy();cid=self.card('Consumidor Final');lost=self.card('Revenda','Perdido')
        with database(self.app) as db:
            db.execute('UPDATE contacts SET deleted_at=1 WHERE id IN (?,?)',(cid,lost))
        lost_before=self.row(lost)
        active=self.card('Consumidor Final')
        with database(self.app) as db:
            db.execute("UPDATE contacts SET qualification_state='waiting_city' WHERE id=?",(active,))
            db.execute('INSERT INTO qualification_progress(contact_id,next_due) VALUES(?,1)',(active,))
            db.execute("INSERT INTO messages(id,contact_id,body,direction,created,channel,status,automation,automation_step) VALUES('queued-fixture',?,'Pergunta anterior','out',1,'meta','queued',1,'waiting_city')",(active,))
        self.restart()
        self.assertEqual(self.row(cid)['owner_id'],'maria');self.assertEqual(self.row(cid)['deleted_at'],1)
        self.assertEqual(self.row(lost),lost_before)
        self.assertEqual(self.row(active)['qualification_state'],'human')
        with database(self.app) as db:
            self.assertEqual(db.execute("SELECT status FROM messages WHERE id='queued-fixture'").fetchone()[0],'cancelled')
            self.assertEqual(db.execute('SELECT next_due FROM qualification_progress WHERE contact_id=?',(active,)).fetchone()[0],0)
        self.assertEqual(self.sent,[])


if __name__=='__main__':unittest.main()
