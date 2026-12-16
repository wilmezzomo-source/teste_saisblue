# Origem Grasi — 2026.12.16.1

Os leads que eram da Grasi e foram repassados recebem uma tag **G** em tom âmbar no card, na ficha, em Contatos e na lixeira. O texto de apoio da tag é “Transferido da carteira da Grasi”. A responsável atual continua visível e permanece responsável pelo atendimento e pelas vendas.

No filtro de responsável do administrador, **Grasi (inativo)** reúne os leads transferidos e aqueles que ainda pertencem à conta anterior, incluindo os Perdidos que não foram repassados. Apenas os transferidos recebem G. O filtro combina com perfil, etapa, busca e próxima chamada; os totais e todas as páginas consideram o mesmo conjunto. Perdidos continuam fora do Mapa.

Filtrar por Maria ou Chai continua mostrando a carteira atual de cada uma. A tag não dá acesso à carteira de outra pessoa: atendentes acessam somente os leads que estão atribuídos a elas.

Na primeira inicialização da atualização, o CRM recupera a origem dos repasses antigos pela auditoria da transferência, alterações de responsável, criação pela antiga atendente e notificações de atribuição. A identificação usa o ID confirmado da conta anterior da Grasi, sem adivinhar pelo nome. Novos repasses dessa conta também guardam a origem, que permanece nas trocas posteriores de responsável.

Essa marcação não reaplica a transferência anterior, não altera etapas, lembretes, observações, conversas ou vendas e não envia mensagens no WhatsApp. Cards sem evidência registrada de vínculo anterior não recebem a marca por suposição.

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM**, confirme **2026.12.16.1** e recarregue o navegador. A publicação do pacote não confirma sua instalação no servidor da empresa.

## Validação

- Suíte local: 276 testes sem falhas, com dois casos exclusivos de Windows ignorados no Linux.
- Migração de repasses já concluídos, preservação de dados, manutenção da origem após novas transferências, histórico com IDs confirmados, paginação e combinação de filtros verificados com dados fictícios.
- Acesso por Maria/Chai e tentativa de usar o filtro histórico sem permissão verificados; nenhuma carteira de outra atendente foi exposta.
- Chromium aprovou G no card, na ficha e em Contatos; filtro Grasi (inativo), perfil combinado, responsável atual, carteira privada e tela de celular. Service worker e sintaxe conferidos.

Os testes não acessam o banco da empresa nem enviam mensagens para clientes reais.
