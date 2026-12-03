# Validação de datas, retornos e vendas — 2026.12.02.1

Marcar a tentativa agenda o próximo passo pelo perfil e pela data real do registro. O último retorno sem venda move para Perdido: D30 Lojista, D45 Revenda e D15 Consumidor. Marcações podem ser desfeitas; a primeira marcação acidental restaura o estado anterior, sem criar um lembrete residual. Uma perda automática ainda não alterada pela equipe pode ser desfeita junto da última caixinha. Retorno combinado, negociação ativa, resposta nova, Ganho e Não contatar são protegidos.

Perdidos são excluídos do Mapa, das contagens, dos pendentes de localização e dos contatos dos popups. Continuam no funil e em Contatos. A exclusão é aplicada no servidor; o popup usa a mesma condição.

Vendas são registros no cadastro único do cliente, com valor em centavos e data de fechamento. O período de vendas é independente da próxima chamada. Todas as vendas são consultadas/contabilizadas pela responsável atual do lead. Transferência de responsável transfere a carteira inteira, conforme a regra definida pelo usuário. O responsável que opera o registro fica na auditoria.

## Verificações concluídas

- Suíte local: **243 testes**, sem falhas; dois casos exclusivos de Windows ignorados no Linux.
- [Código no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/46953165327): execução concluída com sucesso, incluindo os 243 testes, compilação do aplicativo e verificação do service worker.
- [Canal publicado no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/46955269376): execução concluída com sucesso após a ativação do manifesto 2026.12.02.1, incluindo os 243 testes e a instalação pelo aplicativo a partir do canal público em Windows isolado.
- Chromium: próximo retorno automático; marcação e desmarcação do último passo, mudando entre Novo contato e Perdido; preservação de rascunho; retornos combinados protegidos; Mapa sem Perdidos; registro de duas vendas dentro de um só cadastro, correção de data, cancelamento e restauração, atualização de resultados, período personalizado e interface de 390px.
- Novos testes de acompanhamento: desfazer sem apagar outras tentativas; restauração de etapa/Observação após perda automática; preservação de alteração posterior feita pela equipe; primeira marcação feita no lead errado; proteção de retorno combinado, negociação ativa e nova resposta.
- Nove testes de vendas: mês atual, anterior, ano, período e acumulado; virada do mês no horário de Brasília; independência da próxima chamada e da etapa atual; responsável atual e carteira privada; repetição idempotente; valores/datas/revisões; transição para Ganho; correção sem reescrever venda por edição comum do card; migração sem data inventada; cancelamento/restauração; referência de recompra; Não contatar e datas combinadas; arquivamento e paginação.
- Teste de Mapa verifica Perdidos com e sem localização, contagens e popup, mantendo a consulta em Contatos.

A suíte existente de autenticação, administração original, distribuição, anúncios, qualificação, duplicação de telefones, paginação, cache privado, histórico e atualização Windows também passou. As leituras sem alterações continuam com ETag/304, sem gravações; consultas e dados do histórico permanecem limitados por página. Não foi repetido o benchmark sintético da versão anterior.

## Preservação de dados

O schema é aditivo. Estados internos para desfazer uma marcação ficam no banco e não são incluídos em todos os cards. A edição usa versões para evitar alterações concorrentes. Desfazer o último passo só restaura a perda automática se a revisão do card ainda corresponde ao encerramento; uma alteração posterior não é sobrescrita.

Cards ativos que já estavam em Ganho são importados uma vez, com o valor existente e data vazia. Não contam como vendas do mês da instalação; ficam disponíveis em Todo o histórico e para confirmação de data. Cards que já estavam na lixeira são excluídos dessa importação. Uma venda já registrada no módulo novo permanece nos resultados se o card for arquivado.

Vendas repetidas usam identificador idempotente. Cancelar muda a situação do registro sem removê-lo; restaurar o inclui novamente nos resultados. Não há cadastro/card duplicado por telefone, exclusão do histórico financeiro ou reinício mensal dos dados. Não foi implementada integração de faturamento ou recebimentos.

## Publicação

O canal oferece **2026.12.02.1**, com o commit imutável `9f91afcff1366ebb9cc8309b99dd7a54c1531130`, SHA-256 `0be8172a1bb9090cdf1aa61d585d914a3372300a4cd7a69272bb0ac2a68fd645` e ZIP de **3.821.375 bytes**.

Os 164 arquivos rastreados foram comparados byte a byte com o ZIP público, incluindo sales.py e public/sales.js. Não há banco, .env, chave privada ou dados de execução no pacote. Manifesto remoto e hash foram conferidos com o arquivo validado.

Os testes usam dados fictícios, Meta simulada e Windows isolado. A primeira execução verificou o código antes da ativação; a segunda verificou o canal já ativado com a versão 2026.12.02.1. Em 03/12/2026, o manifesto público e o SHA-256 foram conferidos novamente e continuavam correspondendo ao pacote validado. Essas verificações não comprovam que o servidor da empresa já aplicou a nova versão.

O roteiro/distribuição do WhatsApp, portas, início do Windows e credenciais não foram modificados. Não há retomada em lote ou envio de WhatsApp por esta atualização. Para aplicar: **Sais Blue CRM → Atualizar e abrir CRM**, confirmar **2026.12.02.1** e recarregar os navegadores. Instruções em [DATAS-VENDAS-E-RETORNOS.md](DATAS-VENDAS-E-RETORNOS.md).
