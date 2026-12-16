"""Access boundaries must hold at the API, including guessed contact IDs."""
import tempfile
import time
import unittest

from server import create_app, database, password


class AccessControlTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.sent = []
        self.app = create_app({'TESTING':True,'DATABASE':self.temp.name+'/crm.db','APP_URL':'',
                               'META_APP_SECRET':'fixture-secret','META_PHONE_NUMBER_ID':'fixture-phone',
                               'META_ACCESS_TOKEN':'fixture-token','SECURE_COOKIE':False})
        with database(self.app) as db:
            hashed = password('fixture-password-123')
            for i,(uid,name,role) in enumerate((('willian','Willian','admin'),('grasi','Grasi','member'),('chai','Chai','member'))):
                db.execute('INSERT INTO users VALUES(?,?,?,?,?,1,?)',(uid,uid+'@example.test',name,hashed,role,time.time()+i))
        self.clients = {}
        for uid in ('willian','grasi','chai'):
            self.login(uid)
        self.serial = 0

    def tearDown(self):
        self.temp.cleanup()

    def login(self, uid):
        c = self.app.test_client()
        response = c.post('/api/login',json={'email':uid+'@example.test','password':'fixture-password-123'})
        self.assertEqual(response.status_code,200)
        self.clients[uid] = (c,response.json['csrf'])
        return response.json

    def post(self, uid, path, fields):
        client,csrf = self.clients[uid]
        return client.post(path,json=fields,headers={'X-CSRF-Token':csrf})

    def rows(self, uid):
        return self.clients[uid][0].get('/api/contacts').json['contacts']

    def create(self, owner, actor='willian'):
        self.serial += 1
        result = self.post(actor,'/api/contacts',{'name':'Oportunidade '+str(self.serial),'phone':'55549999'+str(1000+self.serial),
                                               'city_id':'4309407','owner_id':owner})
        self.assertEqual(result.status_code,201,result.json)
        return next(c for c in self.rows('willian') if c['id']==result.json['id'])

    def test_each_attendant_sees_only_own_data_and_admin_sees_unassigned(self):
        grasi,chai,unassigned = self.create('grasi'),self.create('chai'),self.create('')
        for c in (grasi,chai,unassigned):
            self.assertEqual(self.post('willian','/api/messages',{'id':c['id'],'body':'Privado: '+c['owner']}).status_code,200)
        self.assertEqual({c['id'] for c in self.rows('willian')},{grasi['id'],chai['id'],unassigned['id']})
        self.assertEqual([c['id'] for c in self.rows('grasi')],[grasi['id']])
        self.assertEqual([c['id'] for c in self.rows('chai')],[chai['id']])
        for uid in ('grasi','chai'):
            row = self.rows(uid)[0]
            self.assertEqual(row['messages'][0]['body'],'Privado: '+row['owner'])
            self.assertEqual(self.clients[uid][0].get('/api/team').json['users'][0]['id'],uid)
            self.assertEqual(len(self.clients[uid][0].get('/api/team').json['users']),1)
            self.assertTrue(self.clients[uid][0].get('/api/status').json['own_opportunities_only'])
        self.assertFalse(self.clients['willian'][0].get('/api/status').json['own_opportunities_only'])

    def test_guessed_ids_cannot_edit_claim_annotate_or_message_foreign_cards(self):
        foreign,unassigned = self.create('chai'),self.create('')
        for c in (foreign,unassigned):
            for path,fields in (
                ('/api/update',{'revision':c['revision'],'note':'Ataque','owner_id':'grasi'}),
                ('/api/claim',{'revision':c['revision'],'owner_id':'grasi'}),
                ('/api/messages',{'body':'Nota indevida'}),
                ('/api/send',{'body':'Envio indevido','request_id':'a'*32})):
                with self.subTest(path=path,owner=c['owner']):
                    self.assertEqual(self.post('grasi',path,{'id':c['id'],**fields}).status_code,404)
        for c in self.rows('willian'):
            self.assertEqual(c['messages'],[])
            self.assertEqual(c['note'],'')

    def test_missing_location_does_not_block_own_edits_or_bypass_assignment_and_revision(self):
        own,foreign,unassigned=self.create('grasi'),self.create('chai'),self.create('')
        with database(self.app) as db:
            db.execute("UPDATE contacts SET city_id='',city='',state=''")
        for row in (foreign,unassigned):
            result=self.post('grasi','/api/update',{'id':row['id'],'revision':row['revision'],'lead_profile':'Lojista','stage':'Ganho','city_id':''})
            self.assertEqual(result.status_code,404)
        for owner_id in ('chai',''):
            self.assertEqual(self.post('grasi','/api/update',{'id':own['id'],'revision':own['revision'],'owner_id':owner_id}).status_code,403)
        result=self.post('grasi','/api/update',{'id':own['id'],'revision':own['revision'],'lead_profile':'Consumidor Final',
                                             'stage':'Negociação','value':350,'note':'Aguardando endereço','city_id':''})
        self.assertEqual(result.status_code,200,result.json)
        self.assertEqual(self.post('grasi','/api/update',{'id':own['id'],'revision':own['revision'],'stage':'Perdido'}).status_code,409)
        row=self.rows('grasi')[0]
        self.assertEqual((row['stage'],row['lead_profile'],row['owner_id']),('Negociação','Consumidor Final','grasi'))
        self.assertTrue(row['location_pending'])

    def test_member_can_create_edit_own_but_cannot_transfer_unassign_or_elevate(self):
        c = self.create('grasi',actor='grasi')
        self.assertEqual(c['owner_id'],'grasi')
        self.assertEqual(c['qualification_state'],'human')
        for uid in ('chai',''):
            self.assertEqual(self.post('grasi','/api/update',{'id':c['id'],'revision':c['revision'],'owner_id':uid}).status_code,403)
            self.assertEqual(self.post('grasi','/api/claim',{'id':c['id'],'revision':c['revision'],'owner_id':uid}).status_code,403)
            self.assertEqual(self.post('grasi','/api/contacts',{'name':'Tentativa','phone':'5554999999999','city_id':'4309407','owner_id':uid}).status_code,403)
        self.assertEqual(self.post('grasi','/api/update',{'id':c['id'],'revision':c['revision'],'note':'Meu acompanhamento','value':120}).status_code,200)
        self.assertEqual(self.post('grasi','/api/messages',{'id':c['id'],'body':'Minha nota'}).status_code,200)
        self.assertEqual(self.post('grasi','/api/invites',{'email':'x@example.test','role':'admin'}).status_code,403)
        self.assertEqual(self.post('willian','/api/invites',{'email':'x@example.test','role':'admin'}).status_code,400)
        self.assertEqual(self.post('grasi','/api/team/update',{'id':'grasi','role':'admin','active':True}).status_code,403)
        self.assertEqual(self.post('grasi','/api/simulate',{'name':'Outro','phone':'5554999998888','body':'Oi'}).status_code,403)
        # Missing owner defaults to the logged-in member; it cannot create an unassigned card.
        result = self.post('grasi','/api/contacts',{'name':'Outra minha','phone':'5554999997777','city_id':'4309407'})
        self.assertEqual(result.status_code,201)
        self.assertEqual(len(self.rows('grasi')),2)

    def test_transfer_revokes_access_immediately_and_account_name_does_not_grant_access(self):
        c = self.create('grasi')
        with database(self.app) as db:
            db.execute('INSERT INTO users VALUES(?,?,?,?,?,1,?)',('impostor','impostor@example.test','Grasi',password('fixture-password-123'),'member',time.time()))
        self.login('impostor')
        self.assertEqual(self.rows('impostor'),[])
        result = self.post('willian','/api/update',{'id':c['id'],'revision':c['revision'],'owner_id':'chai'})
        self.assertEqual(result.status_code,200)
        self.assertEqual(self.rows('grasi'),[])
        self.assertEqual([row['id'] for row in self.rows('chai')],[c['id']])
        self.assertEqual(self.post('grasi','/api/messages',{'id':c['id'],'body':'Sem acesso'}).status_code,404)
        self.assertEqual(self.post('willian','/api/update',{'id':c['id'],'revision':1,'owner':'Grasi'}).status_code,400)

    def test_legacy_owner_migration_preserves_assignments_without_guessing_duplicate_names(self):
        c = self.create('grasi')
        ambiguous = self.create('chai')
        with database(self.app) as db:
            db.execute('INSERT INTO users VALUES(?,?,?,?,?,1,?)',('duplicate','duplicate@example.test','Chai',password('fixture-password-123'),'member',time.time()))
            # Reconstruct the old schema, before owner-dependent read indexes
            # and invalidation triggers existed.
            for trigger in db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'workspace_%'").fetchall():
                db.execute('DROP TRIGGER '+trigger['name'])
            db.execute('DROP TRIGGER grasi_origin_transfer')
            db.execute('DROP INDEX contacts_owner_updated')
            db.execute('DROP INDEX contacts_qualification')
            db.execute('ALTER TABLE contacts DROP COLUMN owner_id')
        create_app(dict(self.app.config))
        self.assertEqual([row['id'] for row in self.rows('grasi')],[c['id']])
        self.assertEqual(self.rows('chai'),[])
        old = next(row for row in self.rows('willian') if row['id']==ambiguous['id'])
        self.assertEqual(old['owner'],'Chai')
        self.assertEqual(old['owner_id'],'')

    def test_original_administrator_remains_the_only_global_account(self):
        self.create('')
        with database(self.app) as db:
            db.execute("UPDATE users SET role='admin' WHERE id='grasi'")
        response = self.login('grasi')
        self.assertEqual(response['user']['role'],'member')
        self.assertEqual(self.rows('grasi'),[])
        self.assertEqual(len(self.rows('willian')),1)

    def test_only_admin_can_delete_and_restore_preserving_history_and_assignment(self):
        c = self.create('grasi')
        self.post('willian','/api/messages',{'id':c['id'],'body':'Preservar esta nota'})
        self.assertEqual(self.clients['grasi'][0].get('/api/trash').status_code,403)
        for path in ('/api/contacts/delete','/api/contacts/restore'):
            self.assertEqual(self.post('grasi',path,{'id':c['id'],'revision':c['revision']}).status_code,403)
        self.post('willian','/api/update',{'id':c['id'],'revision':c['revision'],'value':1250})
        self.assertEqual(self.post('willian','/api/contacts/delete',{'id':c['id'],'revision':c['revision']}).status_code,409)
        current = self.rows('willian')[0]
        self.assertEqual(self.post('willian','/api/contacts/delete',{'id':c['id'],'revision':current['revision']}).status_code,200)
        self.assertEqual(self.rows('willian'),[])
        self.assertEqual(self.rows('grasi'),[])
        for uid in ('willian','grasi'):
            self.assertEqual(self.post(uid,'/api/messages',{'id':c['id'],'body':'Não gravar'}).status_code,404)
            self.assertEqual(self.post(uid,'/api/send',{'id':c['id'],'body':'Não enviar','request_id':'a'*32}).status_code,404)
        deleted = self.clients['willian'][0].get('/api/trash').json['contacts'][0]
        duplicate = self.post('willian','/api/contacts',{'name':'Duplicado','phone':c['phone'],'city_id':'4309407'})
        self.assertEqual(duplicate.status_code,409)
        self.assertIn('lixeira',duplicate.json['error'])
        self.assertEqual(self.post('willian','/api/contacts/restore',{'id':c['id'],'revision':-1}).status_code,409)
        self.assertEqual(self.post('willian','/api/contacts/restore',{'id':c['id'],'revision':deleted['revision']}).status_code,200)
        restored = self.rows('grasi')[0]
        self.assertEqual((restored['owner_id'],restored['value'],restored['qualification_state']),('grasi',1250,'human'))
        self.assertEqual(restored['messages'][0]['body'],'Preservar esta nota')
        self.assertEqual(self.clients['willian'][0].get('/api/trash').json['contacts'],[])
        self.assertEqual(restored['audit'][0]['action'],'Card restaurado da lixeira')

    def test_deleted_cards_stay_deleted_after_restart_and_never_become_visible_to_members(self):
        c = self.create('')
        self.post('willian','/api/contacts/delete',{'id':c['id'],'revision':c['revision']})
        create_app(dict(self.app.config))
        self.assertEqual(self.rows('willian'),[])
        self.assertEqual(self.rows('chai'),[])
        self.assertEqual(self.clients['chai'][0].get('/api/trash').status_code,403)
        self.assertEqual(self.clients['willian'][0].get('/api/trash').json['contacts'][0]['id'],c['id'])

    def test_name_edit_is_validated_audited_and_restricted_to_the_owner(self):
        c = self.create('grasi')
        self.assertEqual(self.post('chai','/api/update',{'id':c['id'],'revision':c['revision'],'name':'Sem permissão'}).status_code,404)
        self.assertEqual(self.post('grasi','/api/update',{'id':c['id'],'revision':c['revision'],'name':'   '}).status_code,400)
        result = self.post('grasi','/api/update',{'id':c['id'],'revision':c['revision'],'name':'  Nome confirmado do cliente  '})
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json['name'],'Nome confirmado do cliente')
        current = self.rows('grasi')[0]
        self.assertEqual(current['name'],'Nome confirmado do cliente')
        self.assertIn('name',current['audit'][0]['details'])
        self.assertEqual(self.post('grasi','/api/update',{'id':c['id'],'revision':c['revision'],'name':'Versão antiga'}).status_code,409)
        create_app(dict(self.app.config))
        self.assertEqual(self.rows('willian')[0]['name'],'Nome confirmado do cliente')

    def test_notifications_are_private_persistent_and_only_the_recipient_can_mark_read(self):
        c = self.create('grasi')
        endpoint = '/api/notifications'
        data = self.clients['grasi'][0].get(endpoint).json
        self.assertEqual(data['unread'],1)
        n = data['notifications'][0]
        self.assertEqual((n['contact_id'],n['name'],n['kind']),(c['id'],c['name'],'new'))
        self.assertEqual(self.clients['chai'][0].get(endpoint).json['notifications'],[])
        self.assertEqual(self.clients['willian'][0].get(endpoint).json['notifications'],[])
        self.assertEqual(self.post('chai',endpoint+'/read',{'ids':[n['id']]}).status_code,200)
        self.assertEqual(self.clients['grasi'][0].get(endpoint).json['unread'],1)
        create_app(dict(self.app.config))
        self.assertEqual(self.clients['grasi'][0].get(endpoint).json['unread'],1)
        self.assertEqual(self.post('grasi',endpoint+'/read',{'ids':[n['id']]}).status_code,200)
        self.assertEqual(self.clients['grasi'][0].get(endpoint).json['unread'],0)
        self.create('grasi')
        self.assertEqual(self.clients['grasi'][0].get(endpoint).json['unread'],1)
        self.assertEqual(self.post('grasi',endpoint+'/read',{'all':True}).status_code,200)
        self.assertEqual(self.clients['grasi'][0].get(endpoint).json['unread'],0)

    def test_transfers_deletion_and_restore_keep_alerts_with_current_responsible_only(self):
        c = self.create('grasi')
        endpoint = '/api/notifications'
        self.post('willian','/api/update',{'id':c['id'],'revision':c['revision'],'owner_id':'chai'})
        self.assertEqual(self.clients['grasi'][0].get(endpoint).json['notifications'],[])
        self.assertEqual(self.clients['chai'][0].get(endpoint).json['notifications'][0]['kind'],'assigned')
        current = self.rows('willian')[0]
        self.post('willian','/api/contacts/delete',{'id':c['id'],'revision':current['revision']})
        self.assertEqual(self.clients['chai'][0].get(endpoint).json['unread'],0)
        deleted = self.clients['willian'][0].get('/api/trash').json['contacts'][0]
        self.post('willian','/api/contacts/restore',{'id':c['id'],'revision':deleted['revision']})
        data = self.clients['chai'][0].get(endpoint).json
        self.assertEqual(data['unread'],1)
        self.assertEqual(data['notifications'][0]['kind'],'restored')

    def test_manual_self_creation_alerts_admin_but_does_not_alert_the_creator(self):
        self.create('grasi',actor='grasi')
        self.assertEqual(self.clients['grasi'][0].get('/api/notifications').json['notifications'],[])
        self.assertEqual(self.clients['chai'][0].get('/api/notifications').json['notifications'],[])
        self.assertEqual(self.clients['willian'][0].get('/api/notifications').json['unread'],1)
        with database(self.app) as db:
            db.execute('DELETE FROM notifications')
        create_app(dict(self.app.config))
        self.assertEqual(self.clients['willian'][0].get('/api/notifications').json['unread'],0)


if __name__ == '__main__':
    unittest.main()
