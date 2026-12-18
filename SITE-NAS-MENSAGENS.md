# Site nas mensagens de conclusão — 2026.12.18.1

O atendimento automático de leads de anúncio acrescenta este parágrafo à própria última mensagem:

> Se quiser, você também pode ver as peças e comprar direto pelo site: https://saisblue.com.br

O convite aparece na confirmação “Seu atendimento foi registrado”, para todos os perfis, na orientação ao revendedor parceiro exclusivo e na última tentativa sem resposta, antes do limite de 24 horas. As perguntas intermediárias continuam com os textos atuais.

O encaminhamento por perfil, as cidades com parceiro exclusivo, a atribuição de responsável, as etapas e os prazos permanecem como estavam. A marcação como Perdido não dispara outra mensagem. Pedidos para interromper o contato continuam encerrando as abordagens.

Mensagens de conclusão já na fila e ainda não enviadas recebem o mesmo acréscimo uma única vez. Mensagens enviadas e atendimentos já encerrados não são reenviados; o histórico é preservado.

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM** e confirme **2026.12.18.1**. A publicação do pacote não confirma a instalação no servidor da empresa nem a conexão de produção com a Meta.

## Validação

- Suíte local: 276 testes sem falhas; dois casos exclusivos de Windows ignorados no Linux.
- Confirmado o link uma única vez na conclusão dos perfis, no encaminhamento aos 11 municípios com parceiro exclusivo e na última retomada; as perguntas anteriores não repetem o link. Responsáveis, etapas, encerramento em 24 horas, pedidos para parar e proteção contra envios duplicados preservados. Confirmações antigas ainda na fila também conferidas.
- [Verificação Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/50350596137): concluída com sucesso, incluindo compilação, suíte de testes, instalação/reinício e service worker.
- Pacote imutável: `f8d9cdef0c2615344e4dd1487a9e11b8c38e04c9`; 175 arquivos e 3854575 bytes. Conteúdo comparado arquivo por arquivo com o código publicado, sem banco ou credenciais.
- SHA-256: `0e48173e68885e7ea9b24d90de9b1ff9052952f8571807934eb7add942da55a9`.

A execução Windows acima antecedeu a ativação do manifesto 2026.12.18.1; a instalação pelo canal nesse teste ainda consultou a versão 2026.12.16.1. O pacote novo teve conteúdo e integridade conferidos separadamente. Os testes usam dados fictícios e não enviam mensagens a clientes reais.
