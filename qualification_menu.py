"""Native WhatsApp profile list and its stable, recognized reply IDs."""
PROFILE_CHOICES=(
    ('saisblue:profile:store','Lojista','Tenho ou estou abrindo uma loja.'),
    ('saisblue:profile:reseller','Revenda','Revendo ou quero começar a revender.'),
    ('saisblue:profile:consumer','Consumidor Final','Quero comprar para meu uso.'),
)
PROFILE_REPLIES={choice_id:title for choice_id,title,_ in PROFILE_CHOICES}


def profile_menu(body):
    hint='\n\nToque em Selecionar perfil e escolha uma opção. Se preferir, pode escrever sua resposta.'
    return {'type':'interactive','interactive':{
        'type':'list','body':{'text':body[:1024-len(hint)]+hint},
        'action':{'button':'Selecionar perfil','sections':[{'title':'Perfil de compra','rows':[
            {'id':choice_id,'title':title,'description':description}
            for choice_id,title,description in PROFILE_CHOICES]}]}}}


def incoming_body(message):
    if message.get('type')=='interactive':
        interactive=message.get('interactive',{})
        kind=interactive.get('type') if isinstance(interactive,dict) else None
        reply=interactive.get(kind,{}) if kind in ('list_reply','button_reply') else {}
        choice=reply.get('id') if isinstance(reply,dict) else None
        if isinstance(choice,str) and choice in PROFILE_REPLIES:
            return PROFILE_REPLIES[choice]
    body=message.get('text',{}).get('body')
    return body or '['+message.get('type','mensagem')+': mídia recebida; visualização ainda indisponível]'
