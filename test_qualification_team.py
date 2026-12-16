"""Reassign only the former Grasi portfolio, keeping every Lost card intact."""
import json
import unittest

import test_qualification as fixtures
from qualification_team import apply_grasi_transition, transition_status, ORIGIN_BACKFILL_KEY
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
                self.assertEqual(after['grasi_origin'],1)
                for field in before[cid]:
                    if field not in ('owner_id','owner','updated','revision','grasi_origin'):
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

    def test_upgrade_recovers_old_transfers_once_without_reassigning_or_changing_business_data(self):
        self.legacy()
        moved=self.card('Consumidor Final','Ganho');lost=self.card('Revenda','Perdido')
        self.restart()
        c=self.row(moved)
        self.assertEqual(self.post('/api/update',{'id':moved,'revision':c['revision'],'owner_id':'admin'}).status_code,200)
        with database(self.app) as db:
            # Simulate the already-published release, before provenance existed.
            db.execute('UPDATE contacts SET grasi_origin=0 WHERE id=?',(moved,))
            db.execute('DELETE FROM crm_settings WHERE key=?',(ORIGIN_BACKFILL_KEY,))
            sales=[dict(r) for r in db.execute('SELECT * FROM sales')]
            audit=[dict(r) for r in db.execute('SELECT * FROM audit')]
        before=self.row(moved);lost_before=self.row(lost)
        self.restart()
        self.assertEqual(self.row(moved),{**before,'grasi_origin':1})
        self.assertEqual(self.row(lost),lost_before)
        with database(self.app) as db:
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM sales')],sales)
            self.assertEqual([dict(r) for r in db.execute('SELECT * FROM audit')],audit)
            self.assertEqual(db.execute('SELECT value FROM crm_settings WHERE key=?',(ORIGIN_BACKFILL_KEY,)).fetchone()[0],'grasi')
            # Once migrated, a restart does not scan the history again.
            db.execute('UPDATE contacts SET grasi_origin=0 WHERE id=?',(moved,))
        self.restart()
        self.assertEqual(self.row(moved)['grasi_origin'],0)
        self.assertEqual(self.sent,[])

    def test_historical_filter_includes_reassigned_and_current_cards_without_leaking_private_data(self):
        self.legacy()
        consumer=self.card('Consumidor Final');reseller=self.card('Revenda')
        lost=self.card('Revenda','Perdido');other=self.card('Consumidor Final',owner='maria')
        self.restart()
        def workspace(client=None,**filters):
            response=(client or self.client).get('/api/workspace',query_string={'view':'contacts','owner':'grasi',**filters})
            self.assertEqual(response.status_code,200,response.json)
            return response.json
        history=workspace()
        self.assertEqual({c['id'] for c in history['contacts']},{consumer,reseller,lost})
        self.assertEqual(history['stats']['total'],3)
        self.assertEqual({c['id']:c['grasi_origin'] for c in history['contacts']},{consumer:1,reseller:1,lost:0})
        self.assertEqual({c['id'] for c in workspace(owner='maria')['contacts']},{consumer,other})
        self.assertEqual({c['id'] for c in workspace(owner='chai')['contacts']},{reseller})
        self.assertEqual([c['id'] for c in workspace(profile='Revenda',filter_stage='Novo contato',q='Histórico')['contacts']],[reseller])
        self.assertEqual(workspace(view='map')['map_total'],2)
        self.assertEqual(workspace(view='map',filter_stage='Perdido')['map_total'],0)
        maria=self.login('maria');chai=self.login('chai')
        self.assertEqual([c['id'] for c in workspace(maria)['contacts']],[consumer])
        self.assertEqual([c['id'] for c in workspace(chai)['contacts']],[reseller])
        for client,foreign in ((maria,reseller),(maria,lost),(chai,consumer)):
            self.assertEqual(client.get('/api/contacts/'+foreign).status_code,404)
        c=self.row(consumer)
        self.assertEqual(self.post('/api/update',{'id':consumer,'revision':c['revision'],'owner_id':'chai'}).status_code,200)
        self.assertEqual(workspace(maria)['contacts'],[])
        self.assertEqual({c['id'] for c in workspace(chai)['contacts']},{consumer,reseller})

    def test_history_filter_paginates_and_combines_with_followup_dates(self):
        self.legacy()
        ids=[self.card('Revenda') for _ in range(34)]
        self.restart()
        result=self.post('/api/followups',{'id':ids[0],'version':0,'mode':'promised','next_on':'2027-01-11'})
        self.assertEqual(result.status_code,200,result.json)
        filters={'view':'contacts','owner':'grasi','profile':'Revenda'}
        first=self.client.get('/api/workspace',query_string=filters).json
        second=self.client.get('/api/workspace',query_string={**filters,'page':1}).json
        self.assertEqual(first['pages']['list']['total'],34)
        self.assertEqual(len(first['contacts']),30)
        self.assertEqual({c['id'] for c in first['contacts']+second['contacts']},set(ids))
        dated=self.client.get('/api/workspace',query_string={**filters,'date':'range','from':'2027-01-11','to':'2027-01-11'}).json
        self.assertEqual([c['id'] for c in dated['contacts']],[ids[0]])

    def test_future_update_and_claim_preserve_origin_even_for_explicitly_transferred_lost_cards(self):
        self.legacy()
        lost=self.card('Revenda','Perdido');claimed=self.card('Consumidor Final','Perdido')
        other=self.card('Revenda',owner='maria')
        self.restart()
        for path,cid,owner in (('/api/update',lost,'chai'),('/api/claim',claimed,'maria'),('/api/update',other,'chai')):
            row=self.row(cid)
            result=self.post(path,{'id':cid,'revision':row['revision'],'owner_id':owner,'grasi_origin':1})
            self.assertEqual(result.status_code,200,result.json)
        self.assertEqual(self.row(lost)['grasi_origin'],1)
        self.assertEqual(self.row(claimed)['grasi_origin'],1)
        self.assertEqual(self.row(other)['grasi_origin'],0)
        row=self.row(lost)
        self.assertEqual(self.post('/api/update',{'id':lost,'revision':row['revision'],'owner_id':'maria','grasi_origin':0}).status_code,200)
        self.restart()
        self.assertEqual(self.row(lost)['grasi_origin'],1)

    def test_legacy_assignment_evidence_uses_confirmed_ids_and_ignores_name_only_audits(self):
        ids=[self.card('Revenda',owner='maria') for _ in range(4)]
        self.legacy();self.restart()
        with database(self.app) as db:
            db.execute('DELETE FROM crm_settings WHERE key=?',(ORIGIN_BACKFILL_KEY,))
            db.execute("INSERT INTO audit(contact_id,actor,action,details,created) VALUES(?,'Willian','Oportunidade atualizada',?,1)",
                       (ids[0],json.dumps({'owner_id':{'antes':'grasi','depois':'maria'}})))
            db.execute("INSERT INTO notifications(user_id,contact_id,kind,event_key,created) VALUES('grasi',?,'new','old-fixture',1)",(ids[1],))
            db.execute("INSERT INTO audit(contact_id,user_id,actor,action,details,created) VALUES(?,'grasi','Grasi','Oportunidade criada manualmente','{}',1)",(ids[2],))
            db.execute("INSERT INTO audit(contact_id,actor,action,details,created) VALUES(?,'Grasi','Atendimento assumido',?,1)",
                       (ids[3],json.dumps({'responsável':'Grasi'})))
            db.execute("INSERT INTO audit(contact_id,actor,action,details,created) VALUES(?,'Grasi','Atendimento assumido','not-json',1)",(ids[3],))
        self.restart()
        self.assertEqual([self.row(cid)['grasi_origin'] for cid in ids],[1,1,1,0])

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
