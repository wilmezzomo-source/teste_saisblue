/* A single client card retains every sale, independently of follow-up dates. */
let salesPeriod='month',salesFrom='',salesTo='',saleContext=null;
function saleDateField(form,previousStage='') {
  if(!form.elements.stage)return;
  let label=form.querySelector('.sale-closing-date');
  if(!label){label=document.createElement('label');label.className='sale-closing-date';label.innerHTML='Data da venda<input type="date" name="sold_on" required>';form.elements.stage.closest('label').after(label);}
  const input=label.querySelector('input');input.max=followupToday();
  if(!input.value)input.value=followupToday();
  const sync=()=>{const show=form.elements.stage.value==='Ganho'&&previousStage!=='Ganho';label.hidden=!show;input.disabled=!show;};
  form.elements.stage.onchange=sync;sync();
}
function salesDetail(c) {
  return `<section class="sales-detail"><div class="toolbar"><h3>Vendas deste cliente</h3><button type="button" class="primary" id="record-sale">Registrar venda</button></div><p>Um cadastro, várias compras. Todas as vendas pertencem à responsável pelo lead. A data da venda é independente da próxima chamada.</p><div id="sales-history">Carregando vendas…</div></section>`;
}
async function bindSalesDetail(c,page=0) {
  const holder=$('#sales-history');if(!holder)return;
  $('#record-sale').onclick=()=>openSaleDialog(c);
  try {
    const data=await api('/api/sales?contact_id='+encodeURIComponent(c.id)+'&page='+page);
    if(currentDetailId!==c.id||holder!==$('#sales-history'))return;
    holder.innerHTML=data.rows.length?`<div class="table-wrap"><table><thead><tr><th>DATA DA VENDA</th><th>VALOR</th><th>SITUAÇÃO</th><th>AÇÕES</th></tr></thead><tbody>${data.rows.map(row=>`<tr><td>${row.sold_on?shortDay(row.sold_on):'<strong class="field-error">Confirmar data</strong>'}</td><td>${money(row.value)}</td><td>${row.state==='void'?'Cancelada':row.origin==='legacy'&&!row.sold_on?'Histórico sem data':'Registrada'}</td><td><button type="button" class="secondary" data-edit-sale="${esc(row.id)}">Corrigir venda</button> <button type="button" class="secondary" data-sale-state="${esc(row.id)}">${row.state==='void'?'Restaurar':'Cancelar venda'}</button></td></tr>`).join('')}</tbody></table></div>`:'<p>Nenhuma venda registrada. Ao concluir uma venda, informe o valor e a data do fechamento.</p>';
    if(data.total>data.size)holder.insertAdjacentHTML('beforeend',`<div class="workspace-pager"><button type="button" class="secondary" id="sales-previous" ${page===0?'disabled':''}>‹ Anteriores</button><small>${page*data.size+1}–${Math.min(data.total,(page+1)*data.size)} de ${data.total}</small><button type="button" class="secondary" id="sales-next" ${(page+1)*data.size>=data.total?'disabled':''}>Próximas ›</button></div>`);
    holder.querySelector('#sales-previous')?.addEventListener('click',()=>bindSalesDetail(c,page-1));
    holder.querySelector('#sales-next')?.addEventListener('click',()=>bindSalesDetail(c,page+1));
    holder.querySelectorAll('[data-edit-sale]').forEach(button=>button.onclick=()=>openSaleDialog(c,data.rows.find(r=>r.id===button.dataset.editSale)));
    holder.querySelectorAll('[data-sale-state]').forEach(button=>button.onclick=async()=>{
      const row=data.rows.find(r=>r.id===button.dataset.saleState),action=row.state==='void'?'restore':'void';
      if(action==='void'&&!confirm('Cancelar esta venda nos resultados? O registro continuará no histórico e poderá ser restaurado.'))return;
      button.disabled=true;
      try {await api('/api/sales',{id:c.id,sale_id:row.id,version:row.version,action});await load();await bindSalesDetail(c,page);await refreshFollowupDetail(c.id);toast(action==='void'?'Venda cancelada nos resultados.':'Venda restaurada.');}
      catch(error){toast(error.message);await bindSalesDetail(c,page);}
    });
  }catch(error){if(holder=== $('#sales-history'))holder.textContent=error.message;}
}
function openSaleDialog(c,row=null) {
  saleContext={c,row,key:requestKey()};
  const form=$('#sale-form');form.reset();
  $('#sale-title').textContent=row?'Corrigir venda':'Registrar venda';
  $('#sale-client').textContent=c.name+' · '+(c.owner||'Sem responsável');
  form.elements.sale_value.value=row?row.value:c.value||'';
  form.elements.sale_on.value=row?row.sold_on:followupToday();form.elements.sale_on.max=followupToday();
  form.elements.sale_note.value=row?.note||'';$('#sale-error').hidden=true;
  $('#sale-dialog').showModal();form.elements.sale_value.focus();
}
function initSalesUI() {
$('#sale-form').onsubmit=async event=>{
  event.preventDefault();const form=event.target,context=saleContext,{c,row}=context;
  const button=form.querySelector('[type=submit]');button.disabled=true;$('#sale-error').hidden=true;
  try {
    const payload={id:c.id,value:form.elements.sale_value.value,sold_on:form.elements.sale_on.value,note:form.elements.sale_note.value};
    if(row)Object.assign(payload,{sale_id:row.id,version:row.version,action:'edit'});
    else Object.assign(payload,{request_id:context.key,revision:c.revision});
    const result=await api('/api/sales',payload);
    const oldValue=c.value;c.revision=result.revision;
    if(!row){c.stage='Ganho';c.value=result.sale.value;}
    $('#sale-dialog').close();await load();
    if($('#detail-dialog').open&&currentDetailId===c.id){
      if(detailData?.id===c.id)Object.assign(detailData,{revision:c.revision,stage:c.stage,value:c.value});
      const detailForm=$('#detail-form');
      if(!row&&detailForm){detailForm.elements.stage.value='Ganho';if(Number(detailForm.elements.value.value)===Number(oldValue))detailForm.elements.value.value=c.value;saleDateField(detailForm,'Ganho');}
      await bindSalesDetail(detailData||c);await refreshFollowupDetail(c.id);
    }
    toast(row?'Venda corrigida.':'Venda registrada.');
  }catch(error){$('#sale-error').textContent=error.message;$('#sale-error').hidden=false;if(error.status===409)await load();}
  finally{button.disabled=false;}
};
function updateSalesPeriod() {
  const selected=$('#sales-period').value;
  $('#custom-sales-period').hidden=selected!=='range';
  if(selected==='range'){
    if(!$('#sales-from').value)$('#sales-from').value=followupToday();
    if(!$('#sales-to').value)$('#sales-to').value=followupToday();
    $('#sales-to').setCustomValidity($('#sales-from').value>$('#sales-to').value?'A data final deve ser igual ou posterior à inicial.':'');
    if(!$('#sales-to').reportValidity())return;
    salesFrom=$('#sales-from').value;salesTo=$('#sales-to').value;
  }
  salesPeriod=selected;
  render();
}
$('#sales-period').onchange=updateSalesPeriod;
$('#sales-from').onchange=updateSalesPeriod;$('#sales-to').onchange=updateSalesPeriod;

}
