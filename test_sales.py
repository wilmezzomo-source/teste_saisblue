"""Closing dates, monthly reporting and sales within the unique private contact."""
import secrets
import unittest
from datetime import datetime
from unittest.mock import patch

import followups
import server
import test_access_control as fixtures


class SalesTest(unittest.TestCase):
    login=fixtures.AccessControlTest.login
    post=fixtures.AccessControlTest.post
    rows=fixtures.AccessControlTest.rows
    create=fixtures.AccessControlTest.create

    def setUp(self):
        fixtures.AccessControlTest.setUp(self)
        self.current=datetime(2026,12,2,10,tzinfo=followups.LOCAL).timestamp()
        self.timer=patch('followups.clock',side_effect=lambda:self.current);self.timer.start()

    def tearDown(self):
        self.timer.stop();fixtures.AccessControlTest.tearDown(self)

    def row(self,cid):return next(c for c in self.rows('willian') if c['id']==cid)

    def report(self,uid='willian',**params):
        return self.clients[uid][0].get('/api/workspace',query_string={'view':'reports',**params})

    def record(self,c,value,on,uid='grasi',**extra):
        return self.post(uid,'/api/sales',{'id':c['id'],'revision':self.row(c['id'])['revision'],
                         'request_id':secrets.token_hex(16),'value':value,'sold_on':on,**extra})

    def history(self,c,uid='grasi',page=0):return self.clients[uid][0].get('/api/sales',query_string={'contact_id':c['id'],'page':page})

    def test_month_previous_year_and_all_use_sale_date_not_call_date_or_current_stage(self):
        c=self.create('grasi');self.record(c,'100.10','2026-11-28');self.record(c,'200.20','2026-12-02')
        self.assertEqual(len(self.rows('grasi')),1)
        month=self.report('grasi').json['stats']['sales'];self.assertEqual((month['count'],month['value'],month['all_value']),(1,200.2,300.3))
        self.assertEqual(self.report('grasi',sales_period='previous').json['stats']['sales']['value'],100.1)
        self.assertEqual(self.report('grasi',sales_period='all').json['stats']['sales']['value'],300.3)
        self.assertEqual(self.report('grasi',sales_period='year').json['stats']['sales']['count'],2)
        self.assertEqual(self.report('grasi',sales_period='range',sales_from='2026-11-28',sales_to='2026-11-28').json['stats']['sales']['value'],100.1)
        self.assertEqual(self.row(c['id'])['followup']['due_on'],'2027-01-04')
        empty_calls=self.report('grasi',date='range',**{'from':'2050-01-01','to':'2050-01-02'}).json
        self.assertEqual(empty_calls['stats']['total'],0);self.assertEqual(empty_calls['stats']['sales']['value'],200.2)
        row=self.row(c['id']);self.post('grasi','/api/update',{'id':c['id'],'revision':row['revision'],'stage':'Negociação'})
        self.assertEqual(self.report('grasi').json['stats']['sales']['value'],200.2)
        self.current=datetime(2027,1,1,0,1,tzinfo=followups.LOCAL).timestamp()
        self.assertEqual(self.report('grasi').json['stats']['sales']['value'],0)
        self.assertEqual(self.report('grasi',sales_period='previous').json['stats']['sales']['value'],200.2)

    def test_all_sales_follow_current_lead_owner_and_private_access(self):
        c=self.create('grasi');self.record(c,300,'2026-12-01')
        self.assertEqual(self.report('chai').json['stats']['sales']['value'],0)
        self.assertEqual(self.history(c,'chai').status_code,404)
        self.assertEqual(self.record(c,500,'2026-12-02',uid='chai').status_code,404)
        row=self.row(c['id']);self.post('willian','/api/update',{'id':c['id'],'revision':row['revision'],'owner_id':'chai'})
        self.assertEqual(self.report('grasi').json['stats']['sales']['value'],0)
        self.assertEqual(self.report('chai').json['stats']['sales']['value'],300)
        self.assertEqual(self.history(c,'grasi').status_code,404)
        self.assertEqual(self.history(c,'chai').json['rows'][0]['value'],300)
        self.assertEqual(self.report('willian',owner='chai').json['stats']['sales']['value'],300)

    def test_sale_retries_are_idempotent_and_dates_values_and_revisions_are_validated(self):
        c=self.create('grasi');key=secrets.token_hex(16)
        first=self.record(c,123.45,'2026-12-02',request_id=key)
        self.assertEqual(first.status_code,200,first.json)
        again=self.record(c,123.45,'2026-12-02',request_id=key,revision=c['revision'])
        self.assertEqual(again.json['sale']['id'],first.json['sale']['id']);self.assertEqual(self.history(c).json['total'],1)
        self.assertEqual(self.record(c,999,'2026-12-02',request_id=key).status_code,400)
        for value,on in ((True,'2026-12-02'),('NaN','2026-12-02'),(-1,'2026-12-02'),(5,'2027-01-01'),(5,'invalid')):
            self.assertEqual(self.record(c,value,on).status_code,400)
        self.assertEqual(self.record(c,5,'2026-12-02',revision=c['revision']).status_code,409)
        self.assertEqual(self.report(sales_period='range',sales_from='2026-12-03',sales_to='2026-12-01').status_code,400)
        self.assertEqual(self.history(c).json['total'],1)

    def test_won_transition_records_once_and_plain_card_edits_do_not_rewrite_sales(self):
        c=self.create('grasi')
        result=self.post('grasi','/api/update',{'id':c['id'],'revision':c['revision'],'stage':'Ganho','value':450,'sold_on':'2026-11-30'})
        self.assertEqual(result.status_code,200,result.json)
        row=self.row(c['id']);self.post('grasi','/api/update',{'id':c['id'],'revision':row['revision'],'value':999,'note':'Uma observação'})
        history=self.history(c).json;self.assertEqual(history['total'],1)
        self.assertEqual((history['rows'][0]['value'],history['rows'][0]['sold_on']),(450,'2026-11-30'))

    def test_legacy_wins_remain_undated_until_confirmed_and_are_not_imported_twice(self):
        c=self.create('grasi');archived=self.create('grasi')
        with server.database(self.app) as db:
            db.execute("UPDATE contacts SET stage='Ganho',value=800 WHERE id=?",(c['id'],))
            db.execute("UPDATE contacts SET stage='Ganho',value=900,deleted_at=1 WHERE id=?",(archived['id'],))
            db.execute("DELETE FROM crm_settings WHERE key='sales_history_initial_v1'")
        server.create_app(dict(self.app.config))
        totals=self.report('grasi').json['stats']['sales']
        self.assertEqual((totals['value'],totals['all_value'],totals['undated_count']),(0,800,1))
        old=self.history(c).json['rows'][0];self.assertEqual(old['sold_on'],'')
        edited=self.post('grasi','/api/sales',{'id':c['id'],'sale_id':old['id'],'version':old['version'],'value':800,'sold_on':'2026-11-25'})
        self.assertEqual(edited.status_code,200,edited.json)
        server.create_app(dict(self.app.config));self.assertEqual(self.history(c).json['total'],1)
        self.assertEqual(self.report('grasi',sales_period='previous').json['stats']['sales']['value'],800)
        self.assertEqual(self.row(c['id'])['followup']['purchase_reference_on'],'2026-11-25')

    def test_recording_sales_preserves_do_not_contact_and_agreed_dates(self):
        for mode in ('blocked','promised','negotiation'):
            c=self.create('grasi')
            response=self.post('grasi','/api/followups',{'id':c['id'],'version':0,'mode':mode,'next_on':'2026-12-15','next_step':'Data combinada'})
            self.assertEqual(response.status_code,200,response.json)
            self.assertEqual(self.record(c,200,'2026-12-01').status_code,200)
            state=self.row(c['id'])['followup'];self.assertEqual(state['mode'],mode)
            if mode=='blocked':self.assertEqual(state['queue'],'blocked')
            else:self.assertEqual(state['due_on'],'2026-12-15')

    def test_corrections_cancellation_restore_and_purchase_reference(self):
        c=self.create('grasi');sale=self.record(c,500,'2026-12-02').json['sale']
        self.assertEqual(self.row(c['id'])['followup']['purchase_reference_on'],'2026-12-02')
        edited=self.post('grasi','/api/sales',{'id':c['id'],'sale_id':sale['id'],'version':0,'value':450,'sold_on':'2026-11-28'})
        self.assertEqual(edited.status_code,200);self.assertEqual(self.report('grasi').json['stats']['sales']['value'],0)
        self.assertEqual(self.row(c['id'])['followup']['purchase_reference_on'],'2026-11-28')
        self.assertEqual(self.post('grasi','/api/sales',{'id':c['id'],'sale_id':sale['id'],'version':0,'action':'void'}).status_code,409)
        self.post('grasi','/api/sales',{'id':c['id'],'sale_id':sale['id'],'version':1,'action':'void'})
        self.assertEqual(self.report('grasi',sales_period='all').json['stats']['sales']['value'],0)
        self.assertEqual(self.history(c).json['rows'][0]['state'],'void')
        self.post('grasi','/api/sales',{'id':c['id'],'sale_id':sale['id'],'version':2,'action':'restore'})
        self.assertEqual(self.report('grasi',sales_period='all').json['stats']['sales']['value'],450)

    def test_archiving_a_card_does_not_erase_registered_sales(self):
        c=self.create('grasi');self.record(c,200,'2026-12-01');row=self.row(c['id'])
        self.assertEqual(self.post('willian','/api/contacts/delete',{'id':c['id'],'revision':row['revision']}).status_code,200)
        self.assertEqual(self.report('grasi').json['stats']['sales']['value'],200)
        self.assertEqual(self.history(c).status_code,404)

    def test_sales_history_is_paginated_and_profile_filter_combines_with_owner(self):
        import sales
        c=self.create('grasi')
        with server.database(self.app) as db:
            db.execute("UPDATE contacts SET lead_profile='Revenda' WHERE id=?",(c['id'],))
            for i in range(23):sales.record(db,c['id'],i+1,'2026-12-01',secrets.token_hex(16),'grasi')
        first=self.history(c).json;second=self.history(c,page=1).json
        self.assertEqual((len(first['rows']),len(second['rows']),first['total']),(20,3,23))
        self.assertFalse({r['id'] for r in first['rows']} & {r['id'] for r in second['rows']})
        self.assertEqual(self.report('willian',owner='grasi',profile='Revenda').json['stats']['sales']['count'],23)
        self.assertEqual(self.report('willian',owner='grasi',profile='Lojista').json['stats']['sales']['count'],0)


if __name__=='__main__':unittest.main()
