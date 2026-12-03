# Datas, retornos e vendas — 2026.12.02.1

## Marcar e desmarcar atendimentos

Marque a caixinha do atendimento que foi realizado hoje. A próxima data é calculada pelo intervalo do perfil, a partir da data real da tentativa. Datas internas são ajustadas para segunda a sexta-feira; uma data combinada expressamente com a cliente é preservada.

| Perfil | Sequência | Ao marcar a última tentativa sem venda |
| --- | --- | --- |
| Lojista | D0, D1, D3, D7, D14, D30 | Perdido |
| Revenda | D0, D2, D5, D10, D45 | Perdido |
| Consumidor Final | D0, D1, D3, D7, D15 | Perdido |

Exemplo: ao marcar D3, o próximo passo é D7, quatro dias após a tentativa registrada, com o ajuste de fim de semana. Se uma chamada vencer sem ser realizada, continua pendente e com destaque de atraso. Apenas passar a data não encerra o lead.

Caixinhas marcadas podem ser desmarcadas. O CRM preserva as outras tentativas e recalcula o próximo passo. Desfazer a primeira marcação feita por engano em um lead sem acompanhamento restaura o estado anterior, sem deixar uma chamada indevida.

Se a última caixinha moveu o card automaticamente para Perdido, desmarcá-la restaura a etapa e a Observação anteriores, desde que o card não tenha sido alterado depois pela equipe. Alterações posteriores são preservadas; nesse caso a marcação é desfeita, mas a etapa deve ser revista manualmente. Encerramentos manuais e vendas não são reabertos por essa ação.

Retorno em data combinada e negociação ativa bloqueiam novas marcações da cadência até a atendente revisar ou reiniciar a sequência nas opções de acompanhamento. Uma resposta nova da cliente impede o encerramento automático daquela marcação final. Ganho e Não contatar também são protegidos. Sequências já concluídas em versões anteriores não são encerradas em lote na atualização.

## Perdidos fora do Mapa

O Mapa exclui todos os cards em Perdido: pins, contagens, lista por município, popup e contatos sem localização. A opção Perdido continua em Contatos e no funil, com as permissões habituais. Ao alternar de Contatos filtrados por Perdido para o Mapa, o seletor volta a Todas as etapas permitidas no Mapa.

## Vendas e datas separadas

O seletor **Próxima chamada** organiza atendimentos. O seletor **Vendas** calcula os resultados pela data do fechamento: Este mês, Mês anterior, Este ano, Período escolhido ou Todo o histórico. Em Indicadores, o filtro de próxima chamada fica oculto para evitar confusão. O histórico não é zerado na virada do mês: muda apenas o recorte do indicador.

Cada compra é um registro dentro da ficha do cliente, sem criar outro cadastro/card para o mesmo telefone. Use **Registrar venda**, preencha valor e data e salve. O card passa para Ganho. A responsável pelo lead é a responsável por todas as vendas dele; ao transferir um lead, o histórico comercial passa a ser consultado e contabilizado na carteira da nova responsável.

Arrastar um card para Ganho abre o registro da venda. Ao mudar para Ganho na ficha ou no cadastro manual, aparece o campo Data da venda. Apenas corrigir um nome, valor de oportunidade ou observação de um card que já estava em Ganho não cria outra venda nem reescreve o valor histórico. Para uma nova compra, registre outra venda na mesma ficha.

O botão **Corrigir venda** permite corrigir data, valor e observação do registro. **Cancelar venda** retira o valor dos resultados, mas mantém o registro no histórico e permite restaurá-lo. Corrigir/cancelar um registro histórico não muda a etapa comercial atual por conta própria. O valor do card representa a oportunidade atual; os valores efetivamente vendidos estão no histórico.

Vendas já registradas são preservadas nos resultados se o card for colocado na lixeira. O histórico da ficha fica acessível novamente quando o administrador restaura o card. Acesso da equipe e filtros por perfil/responsável são aplicados a todas as consultas de vendas.

## Vendas antigas e recompra

Cards ativos que já estavam em Ganho recebem um registro histórico com o valor existente e a data pendente de confirmação. Não são colocados artificialmente no mês da atualização. Escolha Todo o histórico para ver o acumulado, e use Corrigir venda para preencher a data real. Cards que já estavam na lixeira não são importados como novas vendas.

As datas das vendas registradas também alimentam a referência de recompra, junto da última compra informada manualmente para compras anteriores. O ciclo continua ajustável por cliente. Datas combinadas, negociação ativa e Não contatar permanecem preservados ao registrar uma venda.

## Atualizar

Use **Sais Blue CRM → Atualizar e abrir CRM** no servidor e confirme **2026.12.02.1**. Recarregue os navegadores da equipe. A atualização é interna ao CRM: não muda o roteiro ou a distribuição do WhatsApp, não envia retomadas em lote e não altera portas ou o início do Windows.

Os testes usam dados fictícios. A publicação do pacote não significa que o servidor da empresa já o aplicou. Confira as vendas antigas sem data antes de usar o resultado mensal para comparar períodos.

O código passou em 243 testes no Windows e na suíte Chromium. Pacote e manifesto público foram conferidos. Evidências em [VALIDACAO-DATAS-E-VENDAS.md](VALIDACAO-DATAS-E-VENDAS.md).
