# Validação do nome da Maria e da equipe — 2026.12.01.2

O administrador pode corrigir nomes em **Equipe → Editar nome**. A alteração atualiza a conta e os rótulos de responsável dos cards vinculados ao mesmo identificador. Não altera e-mail, senha, sessões, atribuições, etapa ou datas da oportunidade. A sequência Grasi/Maria continua gravada no mesmo contador.

Na atualização, a conta ativa de atendente já selecionada como Maria em Integrações recebe o nome **Maria Bresolin** se o próprio e-mail estiver salvo como nome. A correção usa exclusivamente esse identificador, é registrada uma vez e preserva edições posteriores. Sem uma conta selecionada, não tenta adivinhar qual pessoa alterar; o administrador pode corrigir a linha desejada na Equipe ou selecionar a conta em Integrações.

## Testes concluídos

- Suíte local: 229 testes, sem falhas; dois casos exclusivos de Windows ignorados no Linux.
- [Código no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/46691342972): execução concluída com sucesso, incluindo 229 testes, compilação e verificação do service worker.
- Chromium: conta fictícia exibida pelo e-mail foi renomeada para Maria Bresolin pelo formulário, mantendo o e-mail e o identificador. O recurso não aparece para a atendente. A suíte existente de distribuição, carteira privada, filtros, paginação, histórico, lembretes e interface móvel também passou.
- Quatro testes novos de API/migração: preservação de credenciais, sessão, carteira, contador e dados do card; invalidação do resumo/ETag; gravação repetida sem alteração extra; autorização/validação; correção de atualização uma única vez; ausência de escolha automática de outra conta.

A atualização de rótulos incrementa a revisão do card para impedir que um formulário antigo salve por cima da correção. Não altera a data da oportunidade nem reescreve mensagens e autores históricos. A alteração do nome fica na auditoria interna.

## Pacote publicado

O canal público oferece **2026.12.01.2**, fixado no commit `9194b06bf8fe5e6d0d17f0529d24da39740c9646`, com SHA-256 `2e7b93eadde70e2610b47c8aa1b13f60c06d5983b99dca43774e07572402915d`.

O ZIP tem **3.803.970 bytes**. Os 159 arquivos rastreados do commit foram comparados byte a byte com o pacote público. Não contém banco, .env, chave privada ou dados de execução. O manifesto remoto foi comparado com o local e o hash foi conferido com o ZIP.

Os testes usam contas e leads fictícios. A execução Windows citada foi concluída antes da ativação do novo manifesto; os testes que baixam uma instalação nessa execução usaram o canal anterior. A ativação aciona outra execução automática. Nenhuma dessas verificações comprova que o servidor da empresa já aplicou a atualização ou que a conta real já mudou de nome.

Para aplicar, use **Sais Blue CRM → Atualizar e abrir CRM**, confirme **2026.12.01.2** e recarregue os navegadores. Se a conta ainda não estiver selecionada como Maria, use **Equipe → Editar nome** na linha correta. Instruções em [NOME-MARIA-E-EQUIPE.md](NOME-MARIA-E-EQUIPE.md).
