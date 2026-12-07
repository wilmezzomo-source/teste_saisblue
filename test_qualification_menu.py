"""Native Meta menus, text alternatives and the repeated 'Uso' conversation."""
import time
import unittest
from unittest.mock import patch

import test_qualification as fixtures
from qualification import parse_profile, COMPLETION, WINDOW
from qualification_location import normalize
from qualification_menu import PROFILE_CHOICES, profile_menu
from server import database, create_app


class ProfileMenuTest(unittest.TestCase):
    setUp=fixtures.QualificationTest.setUp
    tearDown=fixtures.QualificationTest.tearDown
    post=fixtures.QualificationTest.post
    enable=fixtures.QualificationTest.enable
    payload=fixtures.QualificationTest.payload
    signed=fixtures.QualificationTest.signed
    receive=fixtures.QualificationTest.receive
    drain=fixtures.QualificationTest.drain
    contact=fixtures.QualificationTest.contact

    def selection(self, choice_id, number='5554999991111', kind='list_reply', title='Perfil selecionado'):
        payload=self.payload(number=number)
        message=payload['entry'][0]['changes'][0]['value']['messages'][0]
        message.pop('text');message['type']='interactive'
        message['interactive']={'type':kind,kind:{'id':choice_id,'title':title}}
        return payload

    def send_at(self,at,body,**kwargs):
        with patch('qualification.time.time',return_value=at):
            self.receive(body,timestamp=at,**kwargs);self.drain()

    def test_native_list_payload_and_each_selection_follow_the_existing_routing(self):
        self.enable()
        for i,(choice_id,profile,_) in enumerate(PROFILE_CHOICES):
            number=f'5554999984{i:03}'
            self.receive('Olá',ad=True,number=number);self.drain()
            menu=self.sent[-1]
            self.assertEqual((menu['type'],menu['to']),('interactive',number))
            self.assertNotIn('text',menu)
            interactive=menu['interactive']
            self.assertEqual(interactive['type'],'list')
            self.assertEqual(interactive['action']['button'],'Selecionar perfil')
            rows=interactive['action']['sections'][0]['rows']
            self.assertEqual([row['title'] for row in rows],['Lojista','Revenda','Consumidor Final'])
            self.assertEqual([row['id'] for row in rows],[c[0] for c in PROFILE_CHOICES])
            self.signed(self.selection(choice_id,number));self.drain()
            c=self.contact(number)
            self.assertEqual((c['lead_profile'],c['qualification_state']),(profile,'waiting_city'))
            self.assertEqual(self.sent[-1]['type'],'text')
            self.assertIn('cidade',fixtures.sent_text(self.sent[-1]))
            self.assertEqual([m for m in c['messages'] if m['direction']=='in'][-1]['body'],profile)
            self.receive('Guaporé RS',number=number);self.drain()
            c=self.contact(number)
            self.assertEqual((c['stage'],c['owner_id']),('Novo contato','grasi' if profile=='Consumidor Final' else 'chai'))
            self.assertEqual(fixtures.sent_text(self.sent[-1]),COMPLETION)

    def test_known_button_id_is_understood_and_consumer_exclusivity_is_preserved(self):
        self.enable();self.receive('Serafina Corrêa RS',ad=True);self.drain()
        self.signed(self.selection('saisblue:profile:consumer',kind='button_reply'));self.drain()
        c=self.contact()
        self.assertEqual((c['lead_profile'],c['stage'],c['owner_id']),('Consumidor Final','Perdido',''))
        self.assertIn('revendedor parceiro exclusivo',fixtures.sent_text(self.sent[-1]))

    def test_screenshot_repeated_uso_never_asks_the_profile_again(self):
        self.enable();anchor=time.time()+1
        self.send_at(anchor,'Olá',ad=True)
        self.assertEqual(self.sent[-1]['type'],'interactive')
        self.send_at(anchor+22*60,'Uso')
        self.assertEqual(self.contact()['lead_profile'],'Consumidor Final')
        first=len(self.sent)
        for offset in (1,2,3,4):self.send_at(anchor+22*60+offset,'Uso')
        self.assertEqual(len(self.sent),first)
        self.send_at(anchor+19*3600,'Uso')
        self.assertTrue(all(m['type']=='text' for m in self.sent[1:]))
        self.assertTrue(all('cidade' in fixtures.sent_text(m) for m in self.sent[1:]))
        self.send_at(anchor+19*3600+60,'Curitiba PR')
        c=self.contact()
        self.assertEqual((c['lead_profile'],c['city'],c['state'],c['owner_id']),('Consumidor Final','Curitiba','PR','grasi'))
        self.assertEqual(fixtures.sent_text(self.sent[-1]),COMPLETION)

    def test_old_unrecognized_uso_is_used_only_when_its_existing_reminder_is_due(self):
        self.enable();anchor=time.time()+1
        self.send_at(anchor,'Olá',ad=True)
        with patch('qualification.parse_profile',side_effect=lambda body:None if normalize(body)=='uso' else parse_profile(body)):
            self.send_at(anchor+60,'Uso')
        c=self.contact();self.assertEqual(c['lead_profile'],'')
        with database(self.app) as db:
            db.execute('UPDATE qualification_progress SET reminders_sent=2,next_due=? WHERE contact_id=?',(anchor+20*60,c['id']))
        before=len(self.sent)
        with patch('qualification.time.time',return_value=anchor+10*60):self.drain()
        self.assertEqual(len(self.sent),before)
        with patch('qualification.time.time',return_value=anchor+20*60):self.drain()
        c=self.contact()
        self.assertEqual((c['lead_profile'],c['qualification_state']),('Consumidor Final','waiting_city'))
        self.assertEqual(len(self.sent),before+1)
        self.assertEqual(self.sent[-1]['type'],'text')
        self.assertIn('cidade',fixtures.sent_text(self.sent[-1]))
        self.assertEqual(c['qualification_reminders']['reminders_sent'],3)

    def test_latest_denial_blocks_reusing_an_older_profile_and_unscheduled_contacts_stay_unscheduled(self):
        self.enable();anchor=time.time()+1
        self.send_at(anchor,'Olá',ad=True)
        with patch('qualification.parse_profile',return_value=None):self.send_at(anchor+30,'Uso')
        self.send_at(anchor+60,'Não é para uso próprio')
        c=self.contact()
        with database(self.app) as db:
            db.execute('UPDATE qualification_progress SET next_due=? WHERE contact_id=?',(anchor+20*60,c['id']))
        with patch('qualification.time.time',return_value=anchor+20*60):self.drain()
        self.assertEqual(self.contact()['lead_profile'],'')
        self.assertEqual(self.sent[-1]['type'],'interactive')
        number='5554999985001'
        self.send_at(anchor,'Olá',ad=True,number=number)
        with patch('qualification.parse_profile',return_value=None):self.send_at(anchor+30,'Uso',number=number)
        c=self.contact(number)
        with database(self.app) as db:db.execute('UPDATE qualification_progress SET next_due=0 WHERE contact_id=?',(c['id'],))
        before=len(self.sent)
        with patch('qualification.time.time',return_value=anchor+25*60):self.drain()
        self.assertEqual(self.contact(number)['lead_profile'],'');self.assertEqual(len(self.sent),before)

    def test_native_replies_are_idempotent_across_restart_and_do_not_admit_organic_contacts(self):
        self.enable();self.receive('Olá',ad=True);self.drain()
        payload=self.selection('saisblue:profile:consumer')
        self.signed(payload);self.signed(payload);self.drain()
        count=len(self.sent);self.app=create_app(dict(self.app.config))
        self.signed(payload);self.drain();self.assertEqual(len(self.sent),count)
        self.assertEqual(self.contact()['lead_profile'],'Consumidor Final')
        self.signed(self.selection('saisblue:profile:consumer','5554999985002'));self.drain()
        self.assertFalse(any(c['phone']=='5554999985002' for c in self.client.get('/api/contacts').json['contacts']))

    def test_unknown_or_malformed_menu_ids_do_not_infer_profile_from_display_title(self):
        self.enable();self.receive('Olá',ad=True);self.drain()
        for choice_id in ('other-business-choice',['not','an','id'],None):
            self.signed(self.selection(choice_id,title='Consumidor Final'));self.drain()
            self.assertEqual(self.contact()['lead_profile'],'')

    def test_menu_limits_expiration_human_intervention_and_ambiguous_failure(self):
        menu=profile_menu('x'*2000)['interactive']
        self.assertLessEqual(len(menu['body']['text']),1024)
        self.assertLessEqual(len(menu['action']['button']),20)
        self.assertTrue(all(len(r['title'])<=24 and len(r['description'])<=72 for r in menu['action']['sections'][0]['rows']))
        self.enable();self.receive('Olá',ad=True)
        with patch('qualification.time.time',return_value=time.time()+WINDOW+1):self.drain()
        self.assertEqual(self.sent,[])
        self.receive('Olá',ad=True,number='5554999985003')
        c=self.contact('5554999985003')
        self.post('/api/claim',{'id':c['id'],'revision':c['revision'],'owner_id':'admin'});self.drain()
        self.assertEqual(self.sent,[])
        self.receive('Olá',ad=True,number='5554999985004')
        def timeout(req,timeout):self.sent.append('timeout');raise TimeoutError()
        self.app.config['META_SENDER']=timeout
        self.drain();self.drain()
        self.assertEqual(self.sent,['timeout'])
        self.assertEqual(self.contact('5554999985004')['qualification_last_send']['status'],'uncertain')


if __name__=='__main__':unittest.main()
