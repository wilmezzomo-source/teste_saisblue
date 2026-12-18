"""Ad qualification in municipalities with an exclusive retail partner."""
import json
import time
import unittest
from unittest.mock import patch

import test_qualification as fixtures
from qualification import COMPLETION, EXCLUSIVE_PARTNER_STEP, WINDOW
from server import create_app, database


AREAS=(('Bento Gonçalves','RS'),('Caçapava do Sul','RS'),('Sarandi','RS'),
       ('Dois Irmãos','RS'),('Ipê','RS'),('São Jorge','RS'),('São Miguel do Oeste','SC'),
       ('Serafina Corrêa','RS'),('Tapejara','RS'),('Tenente Portela','RS'),('Três Passos','RS'))


class ExclusivePartnerTest(unittest.TestCase):
    setUp=fixtures.QualificationTest.setUp
    tearDown=fixtures.QualificationTest.tearDown
    post=fixtures.QualificationTest.post
    enable=fixtures.QualificationTest.enable
    payload=fixtures.QualificationTest.payload
    signed=fixtures.QualificationTest.signed
    receive=fixtures.QualificationTest.receive
    drain=fixtures.QualificationTest.drain
    contact=fixtures.QualificationTest.contact

    def test_all_eleven_cities_refer_consumers_close_lost_and_do_not_spend_a_distribution_turn(self):
        self.enable()
        with database(self.app) as db:
            db.execute("INSERT INTO crm_settings VALUES('qualification_consumer_turn','maria')")
        for i,(city,state) in enumerate(AREAS):
            with self.subTest(city=city):
                number=f'5554999998{i:03}'
                self.receive(f'Para meu uso, moro em {city} {state}',ad=True,number=number);self.drain()
                c=self.contact(number)
                self.assertEqual((c['lead_profile'],c['city'],c['state'],c['stage'],c['owner_id']),
                                 ('Consumidor Final',city,state,'Perdido',''))
                self.assertEqual(c['qualification_state'],EXCLUSIVE_PARTNER_STEP)
                self.assertIn(f'{city}/{state}',c['note']);self.assertNotIn('Sem Resposta',c['note'])
                sent=[m for m in c['messages'] if m['automation']]
                self.assertEqual(len(sent),1);self.assertEqual(sent[0]['status'],'accepted')
                self.assertIn('revendedor parceiro exclusivo',sent[0]['body'])
                self.assertIn('compra diretamente com ele',sent[0]['body'])
                self.assertEqual(sent[0]['body'].count('https://saisblue.com.br'),1)
                self.assertIn(f'{city}/{state}',sent[0]['body'])
                self.assertNotIn('consultora',sent[0]['body'])
                self.assertEqual(c['followup']['queue'],'closed')
                self.assertEqual(c['qualification_reminders']['next_due'],0)
                self.assertEqual(c['qualification_reminders']['closed_reason'],EXCLUSIVE_PARTNER_STEP)
        with database(self.app) as db:
            self.assertEqual(db.execute("SELECT value FROM crm_settings WHERE key='qualification_consumer_turn'").fetchone()[0],'maria')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM audit WHERE action='Responsável atribuído'").fetchone()[0],0)

    def test_store_and_reseller_profiles_keep_chai_in_every_exclusive_city(self):
        self.enable()
        for i,(city,state) in enumerate(AREAS):
            for j,(phrase,profile) in enumerate((('Tenho uma loja','Lojista'),('Quero revender','Revenda'))):
                with self.subTest(city=city,profile=profile):
                    number=f'5554999999{i:02}{j}'
                    self.receive(f'{phrase}, moro em {city} {state}',ad=True,number=number);self.drain()
                    c=self.contact(number)
                    self.assertEqual((c['lead_profile'],c['owner_id'],c['stage']),(profile,'chai','Novo contato'))
                    self.assertEqual(fixtures.sent_text(self.sent[-1]),COMPLETION)
                    self.assertNotIn('revendedor parceiro exclusivo',c['note'])

    def test_homonymous_pr_cities_and_other_cities_keep_normal_consumer_rotation(self):
        self.enable()
        for i,(city,state,owner) in enumerate((('Sarandi','PR','maria'),('Tapejara','PR','maria'),('Guaporé','RS','maria'))):
            number=f'5554999980{i:03}'
            self.receive(f'Para meu uso, sou de {city} {state}',ad=True,number=number);self.drain()
            c=self.contact(number)
            self.assertEqual((c['city'],c['state'],c['owner_id'],c['stage']),(city,state,owner,'Novo contato'))
            self.assertEqual(fixtures.sent_text(self.sent[-1]),COMPLETION)

    def test_split_location_waits_for_uf_and_preserves_existing_notes(self):
        self.enable();self.receive('Para meu uso',ad=True);self.drain()
        self.receive('Sarandi');self.drain()
        c=self.contact()
        self.assertEqual((c['qualification_state'],c['stage'],c['owner_id']),('waiting_city','Novo contato',''))
        with database(self.app) as db:
            db.execute('UPDATE contacts SET note=? WHERE id=?',('Dúvida sobre tamanho',c['id']))
        self.receive('RS');self.drain()
        c=self.contact()
        self.assertEqual((c['city'],c['state'],c['stage']),('Sarandi','RS','Perdido'))
        self.assertTrue(c['note'].startswith('Dúvida sobre tamanho\n\n'))
        self.assertIn('revendedor parceiro exclusivo',fixtures.sent_text(self.sent[-1]))
        number='5554999981001'
        self.receive('sao miguel do oeste',ad=True,number=number);self.drain()
        self.assertEqual(self.contact(number)['stage'],'Novo contato')
        self.receive('Pra mim',number=number);self.drain()
        self.assertEqual((self.contact(number)['city'],self.contact(number)['state'],self.contact(number)['stage']),
                         ('São Miguel do Oeste','SC','Perdido'))

    def test_duplicate_webhooks_restart_and_later_replies_do_not_resend_or_reopen(self):
        self.enable()
        payload=self.payload('Para meu uso, sou de Bento Gonçalves RS',ad=True)
        self.signed(payload);self.signed(payload);self.drain()
        first=self.contact();self.assertEqual(len(self.sent),1)
        self.app=create_app(dict(self.app.config))
        self.signed(payload);self.receive('Obrigada!');self.drain()
        with patch('qualification.time.time',return_value=time.time()+WINDOW+1):self.drain()
        c=self.contact()
        self.assertEqual((c['stage'],c['qualification_state']),('Perdido',EXCLUSIVE_PARTNER_STEP))
        self.assertEqual(c['note'],first['note']);self.assertEqual(len(self.sent),1)
        self.assertEqual(len([a for a in c['audit'] if a['action']=='Consumidor final direcionado ao revendedor parceiro']),1)

    def test_manual_existing_human_disabled_and_organic_conversations_are_not_closed(self):
        self.enable()
        self.post('/api/contacts',{'name':'Manual','phone':'5554999982001','city_id':'4302105','lead_profile':'Consumidor Final'})
        self.receive('Para meu uso em Bento Gonçalves RS',number='5554999982001');self.drain()
        self.assertEqual((self.contact('5554999982001')['stage'],self.contact('5554999982001')['qualification_state']),('Novo contato','human'))
        self.receive('Para meu uso em Guaporé RS',ad=True,number='5554999982002');self.drain()
        old=self.contact('5554999982002');count=len(self.sent)
        self.receive('Agora moro em Bento Gonçalves RS',number='5554999982002');self.drain()
        self.assertEqual((self.contact('5554999982002')['stage'],self.contact('5554999982002')['owner_id']),('Novo contato',old['owner_id']))
        self.assertEqual(len(self.sent),count)
        self.receive('Para meu uso em Bento Gonçalves RS',number='5554999982003');self.drain()
        self.assertFalse(any(c['phone']=='5554999982003' for c in self.client.get('/api/contacts').json['contacts']))
        with database(self.app) as db:
            config=json.loads(db.execute("SELECT value FROM crm_settings WHERE key='qualification'").fetchone()[0])
            config['enabled']=False
            db.execute("UPDATE crm_settings SET value=? WHERE key='qualification'",(json.dumps(config),))
        self.receive('Para meu uso em Bento Gonçalves RS',ad=True,number='5554999982004');self.drain()
        self.assertEqual(self.contact('5554999982004')['stage'],'Novo contato')

    def test_uncertain_or_expired_partner_message_never_retries_or_becomes_no_response(self):
        self.enable()
        def timeout(req,timeout):
            self.sent.append('timeout');raise TimeoutError()
        self.app.config['META_SENDER']=timeout
        self.receive('Para meu uso, sou de Ipê RS',ad=True);self.drain();self.drain()
        c=self.contact()
        self.assertEqual(c['stage'],'Perdido')
        self.assertEqual(c['qualification_last_send']['status'],'uncertain')
        self.assertNotIn('Sem Resposta',c['note']);self.assertEqual(self.sent,['timeout'])
        self.receive('Para meu uso, sou de São Jorge RS',ad=True,number='5554999983001')
        with patch('qualification.time.time',return_value=time.time()+WINDOW+1):self.drain()
        c=self.contact('5554999983001')
        self.assertEqual(c['stage'],'Perdido')
        self.assertTrue(all(m['status']=='cancelled' for m in c['messages'] if m['automation']))
        self.assertEqual(self.sent,['timeout'])


if __name__=='__main__':unittest.main()
