# Datas, retornos e vendas — 2026.12.14.1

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

Uma data de retorno combinada manualmente mantém o lembrete para o dia escolhido, com as caixinhas de acompanhamento disponíveis. Ao marcar um atendimento, como D1 ou D3, a data manual cede lugar à sequência do perfil. O próximo passo é calculado a partir do dia em que o atendimento foi registrado, preservando as tentativas anteriores. Essa retomada limpa a data manual e eventuais revisões antigas que interfeririam no novo cálculo. Não é necessário abrir as opções avançadas ou reiniciar do D0.

Se a retomada foi marcada por engano, desmarcar restaura a data combinada e seu motivo quando todos os novos registros dessa retomada forem desfeitos. Atendimentos posteriores continuam preservados enquanto permanecerem marcados. Uma nova data manual escolhida depois não é substituída pela data antiga ao desmarcar uma caixinha.

Negociação ativa nas opções de acompanhamento continua protegida até revisão do próximo passo ou reinício da sequência. Uma resposta nova da cliente impede o encerramento automático daquela marcação final, inclusive ao retomar de uma data manual. Ganho e Não contatar também são protegidos. Sequências já concluídas em versões anteriores não são encerradas em lote na atualização.

## Validação da retomada após data manual — 2026.12.14.1

- 271 testes locais sem falhas; dois casos exclusivos de Windows ignorados no Linux.
- Datas manuais mantidas até uma marcação explícita; sequência retomada pelo dia real do registro nos três perfis. Marcação inicial sem histórico, preservação de atendimentos anteriores, revisões antigas, conflito de versão e ajuste de fim de semana verificados.
- Desmarcar restaura o combinado anterior quando não restam novos passos da retomada. Registros posteriores e uma data manual mais recente são preservados. Último retorno, desfazer encerramento automático e proteção de negociação ativa/resposta nova também passaram.
- Chromium: data agendada pelo sino; caixinha habilitada no card e na ficha; marcação substitui a data manual; desmarcação restaura o combinado; rascunho da ficha permanece intacto. Os demais fluxos e o service worker também foram conferidos.
- [Verificação final no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/49340426692): concluída com sucesso, incluindo 271 testes, compilação do aplicativo, ciclo de atualização/reinício e service worker.
- Pacote imutável: `a318ba9ab936ba8247219168d794cbf1ba627174`; 173 arquivos e 3.847.780 bytes. Conteúdo comparado com o código publicado, sem banco ou credenciais.
- SHA-256: `7deb8d467d8b2d5467eba99a990e1259621aa1dd30651d77caa9e6f629cff7cd`.

A execução Windows acima antecedeu a ativação do manifesto 2026.12.14.1; a instalação pelo canal nesse teste ainda consultou a versão 2026.12.09.1. O pacote novo teve conteúdo e integridade conferidos separadamente.

Testes usam dados fictícios. O ajuste é interno e não modifica o atendimento ou os textos do WhatsApp. No servidor, use **Atualizar e abrir CRM**, confirme **2026.12.14.1** e recarregue as páginas da equipe.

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
