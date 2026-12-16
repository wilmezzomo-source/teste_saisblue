# Distribuição e transferência da carteira — 2026.12.09.1

| Novo lead de anúncio, após qualificar | Responsável |
| --- | --- |
| Lojista ou Revenda, de qualquer estado | Chai |
| Consumidor Final | Maria |
| Consumidor Final em município com revendedor exclusivo | Orientação ao parceiro e Perdido |
| White Label / Private Label / PL / WL | Willian, administrador original |

A alternância entre Grasi e Maria foi encerrada. A distribuição de novos consumidores depende somente da conta selecionada para Maria estar ativa. A conta antiga da Grasi e o antigo contador de alternância não participam da escolha. As perguntas, menu, cidade/UF e demais regras do atendimento são preservados.

## Carteira anterior da Grasi

Ao iniciar a versão atualizada, o CRM usa o ID anteriormente salvo para Grasi e executa a transferência uma única vez, inclusive com o atendimento automático desativado:

- Cards da Grasi que **não estão em Perdido**, com perfil Lojista ou Revenda: passam para Chai.
- Os demais cards da Grasi que **não estão em Perdido**: passam para Maria, incluindo perfil ainda não identificado.
- **Todos os Perdidos permanecem exatamente como estavam**, com sua responsável anterior, etapa, histórico, valores e datas.
- Cards de outras responsáveis permanecem com elas. Etapas dos cards transferidos, números de telefone, conversas, observações e datas dos lembretes são preservados. A transferência abrange Ganhos, pois a exceção solicitada é somente Perdido. Cards na lixeira seguem a mesma regra de etapa e permanecem excluídos.

A conta anterior da Grasi é desativada e suas sessões são encerradas; as notificações do aparelho são desabilitadas. Nenhuma conta é escolhida por semelhança de nome ou e-mail. O administrador original e as contas de destino são protegidos contra uma configuração de origem incorreta.

A transferência gera auditoria por card. Perguntas automáticas ainda pendentes dos cards transferidos são pausadas, como em um encaminhamento humano. A operação não envia mensagens ou notificações em lote. Reiniciar novamente não reaplica a transferência nem desfaz escolhas posteriores do administrador.

O histórico de vendas e suas datas/valores são preservados. Conforme a regra financeira já adotada no CRM, as vendas são contabilizadas pela responsável **atual** do lead; portanto, as vendas dos cards transferidos passam a aparecer na carteira de Maria ou Chai.

Desde a versão **2026.12.16.1**, os repasses da carteira anterior recebem a tag **G**. O filtro **Grasi (inativo)** também encontra esses cards, mantendo a responsável atual e a carteira privada de cada atendente. Os Perdidos ainda atribuídos à Grasi continuam no filtro, sem tag de transferência. Veja [ORIGEM-GRASI.md](ORIGEM-GRASI.md).

## Configuração e conferência

Em **Integrações → Primeiro atendimento automático**, selecione as duas contas ativas: **Chai** e **Maria**. A tela do administrador mostra os totais da transferência ou a pendência para concluí-la. Atendentes continuam vendo somente sua carteira e não recebem acesso aos totais globais dessa operação.

Se alguma conta de destino estiver ausente ou inativa, a transferência aguarda a correção; não escolhe outra pessoa. O acesso identificado como Grasi já é bloqueado quando a origem está confirmada. Ativar a conta de destino em Equipe ou salvar as contas corretas em Integrações conclui a transferência pendente.

Em uma configuração antiga sem Maria selecionada, a identificação automática só funciona quando há uma única atendente ativa cujo primeiro nome é Maria; nomes ambíguos exigem a seleção do administrador. Instalações novas, sem ID anterior da Grasi, não desativam ou transferem contas apenas pelo nome.

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM**, confirme **2026.12.09.1** e recarregue os navegadores. A publicação do pacote não confirma que o servidor da empresa já aplicou a atualização.

## Validação

- Suíte local: 267 testes sem falhas; dois casos exclusivos de Windows ignorados no Linux.
- Transferência verificada com Consumidor Final, perfil pendente, marca própria, Lojista, Revenda, Ganho, Perdido e lixeira. Perdidos foram comparados campo a campo antes/depois e permaneceram idênticos.
- Conversas, observações, vendas, datas de compra e linhas de acompanhamento interno foram preservadas. A venda do card Ganho passou a compor os resultados da responsável atual.
- Sessões e notificações do aparelho da conta anterior foram desativadas; o acesso antigo foi recusado. Maria/Chai acessaram somente os cards das próprias carteiras. Totais da transferência ficaram restritos ao administrador.
- Conta de destino inativa, configuração de origem incorreta, reinício repetido, correção posterior pelo administrador e rollback da transação foram verificados. Contas de mesma aparência, sem ID anterior salvo, não foram alteradas.
- Chromium aprovou configuração com dois seletores, consumidores finais com Maria, menu, revendedor exclusivo, cadastro manual, lembretes, vendas e demais fluxos. Service worker e sintaxe conferidos.
- [Verificação no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/48316507410): concluída com sucesso, incluindo 267 testes, compilação do aplicativo, ciclo de atualização/reinício e service worker.
- Pacote imutável: `7e9b9d3f140f51224a772304e93c68aa848e632d`; 173 arquivos e 3.845.474 bytes. Conteúdo comparado com o código publicado, sem banco ou credenciais.
- SHA-256: `7d24f037ff4b9e05fce62b64741382306f5e9289c2eadb3939245e50a80d4350`.

A execução Windows acima antecedeu a ativação do manifesto 2026.12.09.1; a instalação pelo canal nesse teste ainda consultou a versão 2026.12.07.1. O pacote novo teve conteúdo e integridade conferidos separadamente.

Os dados e o transporte Meta usados nos testes são fictícios. A transferência não enviou mensagens para clientes reais nem acessou o banco da empresa.
