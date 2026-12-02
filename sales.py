"""Sales history within the existing unique contact; dates never mean call dates."""
import secrets
import time
from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import followups


def init(db):
    db.executescript('''CREATE TABLE IF NOT EXISTS sales(
      id TEXT PRIMARY KEY,contact_id TEXT NOT NULL REFERENCES contacts(id),request_key TEXT NOT NULL UNIQUE,
      sold_on TEXT NOT NULL DEFAULT '',amount_cents INTEGER NOT NULL CHECK(amount_cents>=0),
      note TEXT NOT NULL DEFAULT '',state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','void')),
      version INTEGER NOT NULL DEFAULT 0,created REAL NOT NULL,updated REAL NOT NULL,
      created_by TEXT NOT NULL DEFAULT '',origin TEXT NOT NULL DEFAULT 'manual');
      CREATE INDEX IF NOT EXISTS sales_contact_date ON sales(contact_id,state,sold_on DESC);
      CREATE INDEX IF NOT EXISTS sales_period ON sales(state,sold_on,contact_id);''')
    key='sales_history_initial_v1'
    if not db.execute('SELECT 1 FROM crm_settings WHERE key=?',(key,)).fetchone():
        # Existing won cards establish a value, not a trustworthy sale date.
        db.execute("""INSERT OR IGNORE INTO sales(id,contact_id,request_key,amount_cents,created,updated,origin)
          SELECT 'legacy:'||id,id,'legacy:'||id,CAST(ROUND(value*100) AS INTEGER),?,?,'legacy'
          FROM contacts WHERE stage='Ganho' AND deleted_at=0""",(time.time(),time.time()))
        db.execute('INSERT OR IGNORE INTO crm_settings VALUES(?,?)',(key,'done'))


def cents(value):
    if isinstance(value,bool):raise ValueError('Informe um valor de venda válido.')
    try:
        amount=Decimal(str(value))
        if not amount.is_finite() or not 0<=amount<=Decimal('1000000000000'):raise ValueError()
        return int((amount*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    except (InvalidOperation,ValueError,TypeError,OverflowError):raise ValueError('Informe um valor de venda válido.') from None


def sold_day(value):
    result=followups.day(value)
    if result>followups.local_day(followups.clock()):raise ValueError('A data da venda não pode estar no futuro.')
    return result.isoformat()


def public(row):
    result=dict(row);result['value']=result.pop('amount_cents')/100
    result.pop('request_key',None)
    return result


def record(db,cid,value,on,key,actor,origin='manual',note=''):
    amount=cents(value);on=sold_day(on)
    if not isinstance(key,str) or not 1<=len(key)<=160:raise ValueError('Identificador da venda inválido. Recarregue a ficha.')
    if not isinstance(note,str) or len(note)>2000:raise ValueError('A observação da venda deve ter até 2000 caracteres.')
    previous=db.execute('SELECT * FROM sales WHERE request_key=?',(key,)).fetchone()
    if previous:
        if previous['contact_id']!=cid or previous['amount_cents']!=amount or previous['sold_on']!=on:
            raise ValueError('Esse registro de venda já foi utilizado com outros dados.')
        return previous
    uid=secrets.token_hex(16);current=time.time()
    db.execute('INSERT INTO sales(id,contact_id,request_key,sold_on,amount_cents,note,created,updated,created_by,origin) VALUES(?,?,?,?,?,?,?,?,?,?)',
               (uid,cid,key,on,amount,note.strip(),current,current,actor,origin))
    return db.execute('SELECT * FROM sales WHERE id=?',(uid,)).fetchone()


def change(db,cid,uid,version,data):
    row=db.execute('SELECT * FROM sales WHERE id=? AND contact_id=?',(uid,cid)).fetchone()
    if not row:raise ValueError('Venda não encontrada neste cliente.')
    if type(version) is not int or version!=row['version']:raise RuntimeError('A venda foi atualizada. Recarregue o histórico antes de corrigir.')
    action=data.get('action','edit')
    if action in ('void','restore'):
        state='void' if action=='void' else 'active'
        db.execute('UPDATE sales SET state=?,version=version+1,updated=? WHERE id=?',(state,time.time(),uid))
    elif action=='edit':
        if not isinstance(data.get('note',''),str) or len(data.get('note',''))>2000:raise ValueError('Observação da venda inválida.')
        db.execute('UPDATE sales SET sold_on=?,amount_cents=?,note=?,version=version+1,updated=? WHERE id=?',
                   (sold_day(data.get('sold_on')),cents(data.get('value')),data.get('note','').strip(),time.time(),uid))
    else:raise ValueError('Ação de venda inválida.')
    return db.execute('SELECT * FROM sales WHERE id=?',(uid,)).fetchone()


def latest_purchase(db,cid):
    return db.execute("SELECT COALESCE(MAX(sold_on),'') FROM sales WHERE contact_id=? AND state='active'",(cid,)).fetchone()[0]


def history(db,cid,page=0):
    try:page=max(0,min(1000000,int(page)))
    except (TypeError,ValueError):raise ValueError('Página de vendas inválida.') from None
    total=db.execute('SELECT COUNT(*) FROM sales WHERE contact_id=?',(cid,)).fetchone()[0]
    size=20;page=min(page,max(0,(total-1)//size))
    rows=db.execute('SELECT * FROM sales WHERE contact_id=? ORDER BY created DESC,id DESC LIMIT ? OFFSET ?',(cid,size,page*size))
    return {'rows':[public(r) for r in rows],'page':page,'size':size,'total':total}


def period(args):
    today=followups.local_day(followups.clock());kind=args.get('sales_period','month')
    if kind=='all':return '', '', 'Todo o histórico'
    if kind=='year':return today.replace(month=1,day=1).isoformat(),today.replace(month=12,day=31).isoformat(),'Este ano'
    if kind in ('month','previous'):
        start=today.replace(day=1)
        if kind=='previous':start=(start-timedelta(days=1)).replace(day=1)
        end=(start.replace(day=28)+timedelta(days=4)).replace(day=1)-timedelta(days=1)
        return start.isoformat(),end.isoformat(),start.strftime('%m/%Y')
    if kind=='range':
        start=followups.day(args.get('sales_from'));end=followups.day(args.get('sales_to'))
        if start>end:raise ValueError('A data final das vendas deve ser igual ou posterior à inicial.')
        return start.isoformat(),end.isoformat(),'Período escolhido'
    raise ValueError('Selecione um período de vendas válido.')


def summary(db,user,args):
    start,end,label=period(args);where=["s.state='active'"];values=[]
    if user['role']!='admin':where.append('c.owner_id=?');values.append(user['id'])
    if args.get('owner'):
        where.append('c.owner_id=?');values.append('' if args['owner']=='__unassigned__' else args['owner'])
    if args.get('profile'):
        where.append('c.lead_profile=?');values.append('' if args['profile']=='__pending__' else args['profile'])
    base=' FROM sales s JOIN contacts c ON c.id=s.contact_id WHERE '+' AND '.join(where)
    all_time=dict(db.execute("SELECT COUNT(*) AS count,COALESCE(SUM(s.amount_cents),0) AS cents,COALESCE(SUM(s.sold_on=''),0) AS undated_count,COALESCE(SUM(CASE WHEN s.sold_on='' THEN s.amount_cents ELSE 0 END),0) AS undated_cents"+base,values).fetchone())
    selected=base;params=list(values)
    if start:selected+=' AND s.sold_on BETWEEN ? AND ?';params.extend((start,end))
    result=dict(db.execute('SELECT COUNT(*) AS count,COALESCE(SUM(s.amount_cents),0) AS cents'+selected,params).fetchone())
    result.update(value=result.pop('cents')/100,label=label,start=start,end=end,all_value=all_time['cents']/100,
                  all_count=all_time['count'],undated_count=all_time['undated_count'],undated_value=all_time['undated_cents']/100)
    result['profiles']=[{'profile':r['profile'],'count':r['count'],'value':r['cents']/100} for r in db.execute('SELECT c.lead_profile AS profile,COUNT(*) AS count,SUM(s.amount_cents) AS cents'+selected+' GROUP BY c.lead_profile',params)]
    return result
