# Nome da Maria e da equipe — 2026.12.01.2

A conta de Maria deve aparecer como **Maria Bresolin** na equipe, nos seletores de responsável e nos cards atribuídos a ela. O e-mail continua aparecendo na coluna E-mail e sendo usado para entrar; a senha e os acessos continuam os mesmos.

Ao atualizar, o CRM confere a conta selecionada como Maria em **Integrações → Primeiro atendimento automático**. Se essa conta ativa de atendente tiver o próprio e-mail salvo como nome, corrige para Maria Bresolin. Usa o identificador já selecionado pelo administrador; não procura uma pessoa por e-mail presumido nem altera outra Maria. A correção automática ocorre uma vez e não desfaz edições posteriores.

Se a conta ainda não estiver selecionada como Maria, você pode selecioná-la em Integrações e salvar, ou corrigir diretamente pela nova opção:

1. Entre como administrador e abra **Equipe**.
2. Na linha da conta correta, clique em **Editar nome**.
3. Preencha **Maria Bresolin** e clique em **Salvar nome da equipe**.

O mesmo botão permite corrigir outros nomes da equipe, sem nova atualização do aplicativo. Atendentes não podem alterar contas por esse recurso.

A alteração atualiza o nome da conta e o rótulo nos cards vinculados ao mesmo identificador, inclusive na lixeira. Não transfere leads, reinicia a alternância Grasi/Maria, troca senha/e-mail ou encerra sessões. Datas da oportunidade, etapas, observações e mensagens são preservadas. O histórico registra a alteração de nome; formulários antigos de um card afetado devem recarregá-lo antes de salvar.

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM** e confirme **2026.12.01.2**. Recarregue os navegadores da equipe. Publicar a atualização não comprova sua aplicação no servidor da empresa; os testes usam contas e leads fictícios.

O código passou em 229 testes no Windows e no Chromium. O manifesto e o pacote público foram conferidos. Evidências e limites em [VALIDACAO-NOME-EQUIPE.md](VALIDACAO-NOME-EQUIPE.md).
