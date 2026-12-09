"""Ad routing, Maria-only consumer routing and preservation of existing portfolios."""
import json
import unittest
from concurrent.futures import ThreadPoolExecutor

import test_qualification as fixtures
import qualification
from server import create_app, database


class DistributionTest(unittest.TestCase):
    setUp=fixtures.QualificationTest.setUp
    tearDown=fixtures.QualificationTest.tearDown
    post=fixtures.QualificationTest.post
    enable=fixtures.QualificationTest.enable
    payload=fixtures.QualificationTest.payload
    signed=fixtures.QualificationTest.signed
    receive=fixtures.QualificationTest.receive
    drain=fixtures.QualificationTest.drain
    contact=fixtures.QualificationTest.contact

    def lead(self, number, body='Para meu uso, moro em São Paulo SP'):
        self.receive(body,ad=True,number=number)
        return self.contact(number)

    def turn(self):
        with database(self.app) as db:
            row=db.execute("SELECT value FROM crm_settings WHERE key='qualification_consumer_turn'").fetchone()
            return row['value'] if row else None

    def config(self, **owners):
        return {'enabled':True,'assignment_mode':'regional',
                'regional_owners':{'chai':'chai','grasi':'grasi','maria':'maria',**owners}}

    def test_maria_only_routing_survives_restart_duplicates_and_other_profiles(self):
        self.enable()
        payload=self.payload('Para meu uso, moro em São Paulo SP',ad=True,number='5511999997001')
        self.signed(payload);self.signed(payload)
        self.assertEqual(self.contact('5511999997001')['owner_id'],'maria')
        self.assertIsNone(self.turn())
        self.assertEqual(self.lead('5511999997002','Quero revender, moro em São Paulo SP')['owner_id'],'chai')
        self.assertEqual(self.lead('5511999997003','Tenho loja, moro em Guaporé RS')['owner_id'],'chai')
        self.assertIsNone(self.turn())
        self.app=create_app(dict(self.app.config))
        self.assertEqual(self.lead('5511999997004')['owner_id'],'maria')
        self.assertEqual(self.lead('5511999997005')['owner_id'],'maria')
        self.assertTrue(all(c['stage']=='Novo contato' for c in self.client.get('/api/contacts').json['contacts']))

    def test_concurrent_qualified_consumers_all_go_to_maria(self):
        self.enable()
        payloads=[self.payload('Para meu uso, moro em São Paulo SP',ad=True,number=f'55119999971{i:02}') for i in range(6)]
        with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(self.signed,payloads))
        with database(self.app) as db:
            owners=[json.loads(row['details'])['responsável'] for row in db.execute("SELECT details FROM audit WHERE action='Responsável atribuído' ORDER BY id")]
        self.assertEqual(owners,['Maria']*6)
        self.assertIsNone(self.turn())

    def test_disabled_grasi_and_an_old_rotation_value_do_not_block_maria(self):
        self.enable()
        with database(self.app) as db:
            db.execute("UPDATE users SET active=0 WHERE id='grasi'")
            db.execute("INSERT INTO crm_settings VALUES('qualification_consumer_turn','grasi')")
        self.assertEqual(self.lead('5511999997110')['owner_id'],'maria')
        self.app=create_app(dict(self.app.config))
        self.assertEqual(self.lead('5511999997111')['owner_id'],'maria')
        self.assertEqual(self.turn(),'grasi')

    def test_legacy_config_resolves_unique_maria_without_read_writes_then_pins_id(self):
        with database(self.app) as db:
            old=self.config();old['regional_owners'].pop('maria')
            db.execute("INSERT INTO crm_settings VALUES('qualification',?)",(json.dumps(old),))
        self.assertEqual(self.client.get('/api/status').json['automation']['regional_owners']['maria'],'maria')
        with database(self.app) as db:
            self.assertNotIn('maria',json.loads(db.execute("SELECT value FROM crm_settings WHERE key='qualification'").fetchone()[0])['regional_owners'])
        self.lead('5511999997201')
        with database(self.app) as db:
            self.assertEqual(json.loads(db.execute("SELECT value FROM crm_settings WHERE key='qualification'").fetchone()[0])['regional_owners']['maria'],'maria')
            db.execute("UPDATE users SET name='Nome atualizado' WHERE id='maria'")
            db.execute("INSERT INTO users SELECT 'another-maria','another@example.test','Maria Silva',password_hash,'member',1,created FROM users WHERE id='maria'")
        lead=self.lead('5511999997202')
        self.assertEqual((lead['owner_id'],lead['owner']),('maria','Nome atualizado'))

    def test_namesakes_require_explicit_selection_and_do_not_spend_a_turn(self):
        with database(self.app) as db:
            old=self.config();old['regional_owners'].pop('maria')
            db.execute("INSERT INTO crm_settings VALUES('qualification',?)",(json.dumps(old),))
            db.execute("INSERT INTO users SELECT 'another-maria','another@example.test','Maria Silva',password_hash,'member',1,created FROM users WHERE id='maria'")
        self.assertEqual(self.client.get('/api/status').json['automation']['regional_owners']['maria'],'')
        pending=self.lead('5511999997301')
        self.assertEqual(pending['owner_id'],'');self.assertIsNone(self.turn())
        self.assertEqual(self.post('/api/automation',self.config()).status_code,200)
        self.assertEqual(self.lead('5511999997302')['owner_id'],'maria')
        self.assertEqual(self.contact('5511999997301')['owner_id'],'')

    def test_inactive_maria_does_not_redirect_to_another_account(self):
        self.enable()
        with database(self.app) as db:db.execute("UPDATE users SET active=0 WHERE id='maria'")
        self.assertEqual(self.lead('5511999997401')['owner_id'],'')
        self.assertIsNone(self.turn())
        with database(self.app) as db:db.execute("UPDATE users SET active=1 WHERE id='maria'")
        self.assertEqual(self.lead('5511999997402')['owner_id'],'maria')

    def test_saving_settings_rejects_invalid_destination_accounts_without_a_rotation(self):
        self.enable();self.lead('5511999997501')
        for invalid in (self.config(maria='chai'),self.config(maria='missing'),self.config(maria=42)):
            self.assertEqual(self.post('/api/automation',invalid).status_code,400)
        self.assertEqual(self.post('/api/automation',self.config()).status_code,200)
        self.assertEqual(self.lead('5511999997502')['owner_id'],'maria')
        manual=self.config();manual['assignment_mode']='manual'
        self.assertEqual(self.post('/api/automation',manual).status_code,200)
        self.assertEqual(self.lead('5511999997503')['owner_id'],'')
        self.assertIsNone(self.turn())

    def test_update_keeps_assignments_manual_opportunities_and_private_portfolios(self):
        self.enable()
        for i in range(3):self.lead(f'55119999976{i:02}')
        reseller=self.lead('5511999997610','Quero revender, moro em São Paulo SP')
        self.assertEqual(self.post('/api/update',{'id':reseller['id'],'revision':reseller['revision'],'owner_id':'grasi'}).status_code,200)
        original={c['id']:c['owner_id'] for c in self.client.get('/api/contacts').json['contacts']}
        self.app=create_app(dict(self.app.config));self.drain()
        self.assertEqual({c['id']:c['owner_id'] for c in self.client.get('/api/contacts').json['contacts']},original)
        maria=self.app.test_client()
        csrf=maria.post('/api/login',json={'email':'maria@example.test','password':'fixture-password-123'}).json['csrf']
        visible=maria.get('/api/contacts').json['contacts']
        self.assertEqual(len(visible),3);self.assertTrue(all(c['owner_id']=='maria' for c in visible))
        manual=maria.post('/api/contacts',json={'name':'Manual Maria','phone':'5511999997611','city_id':'3550308','lead_profile':'Consumidor Final'},headers={'X-CSRF-Token':csrf})
        self.assertEqual(manual.status_code,201)
        self.assertEqual(self.contact('5511999997611')['owner_id'],'maria')
        self.assertIsNone(self.turn())
        self.assertEqual(self.lead('5511999997612')['owner_id'],'maria')

    def test_assignment_is_rolled_back_atomically(self):
        self.enable();self.receive('Oi',ad=True,number='5511999997701')
        cid=self.contact('5511999997701')['id']
        with self.assertRaises(RuntimeError):
            with database(self.app) as db:
                db.execute('BEGIN IMMEDIATE')
                qualification.assign_qualified(db,cid,'',qualification.settings(db),'Consumidor Final',{'state':'SP'},lambda *a,**k:None)
                raise RuntimeError('Simulated transaction failure')
        self.assertIsNone(self.turn());self.assertEqual(self.contact('5511999997701')['owner_id'],'')
        self.receive('Para meu uso, moro em São Paulo SP',number='5511999997701')
        self.assertEqual(self.contact('5511999997701')['owner_id'],'maria')


if __name__=='__main__':unittest.main()
