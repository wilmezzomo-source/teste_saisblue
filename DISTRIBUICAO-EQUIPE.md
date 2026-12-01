# Distribuição da equipe — 2026.12.01.1

Após a qualificação de um novo lead de anúncio, com distribuição automática ativada:

| Perfil | Responsável |
| --- | --- |
| Lojista, de qualquer estado | Chai |
| Revenda, de qualquer estado | Chai |
| Consumidor Final | Grasi e Maria, alternadamente |
| White Label / Private Label / PL / WL | Willian, administrador original |

O primeiro Consumidor Final da nova sequência vai para Grasi; o segundo, para Maria, e assim por diante. A vez fica gravada no banco na mesma transação que atribui o card. Reiniciar o servidor ou salvar as configurações não reinicia a ordem. Revendas, Lojistas, marca própria, cadastros manuais e mensagens duplicadas não consomem a vez do Consumidor Final.

Os leads já atribuídos permanecem com suas responsáveis. A atualização não redistribui a base anterior. O card qualificado permanece na coluna atual. Cada atendente continua acessando apenas sua carteira, e o administrador original mantém a visão global. Os textos do WhatsApp, perguntas, lembretes e demais regras não mudam.

## Contas da equipe

Em **Integrações → Primeiro atendimento automático**, a distribuição apresenta três seletores: Chai, Grasi e Maria. As contas existentes de Chai e Grasi são mantidas pelos seus identificadores. Em uma configuração anterior, Maria é identificada automaticamente quando existe uma única conta ativa de atendente cujo primeiro nome é Maria; após uma atribuição bem-sucedida, o identificador é salvo, preservando o vínculo mesmo se o nome for editado.

Se houver mais de uma Maria, selecione a conta correta e salve. Grasi e Maria precisam ser contas ativas diferentes. Se a dupla não estiver disponível, o lead fica sem responsável para o administrador conferir, com **Atribuição pendente** no histórico; a sequência não avança. Não há redirecionamento silencioso para outra pessoa. A escolha de distribuição manual continua disponível.

## Atualizar

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM** e confirme a versão **2026.12.01.1**. Recarregue os navegadores da equipe. Confira as três contas em Integrações. A atualização pelo canal público não significa que o servidor da empresa já aplicou o pacote.

Os testes usam dados fictícios e transporte Meta simulado. Cobrem a matriz por perfil/estado, alternância simultânea, mensagens duplicadas, reinício, preservação de carteiras, acesso privado de Maria, cadastro manual, conta inativa, homônimas, alteração de nome, configurações e rollback da atribuição junto da vez.

O código passou em 225 testes no Windows e na suíte Chromium. Pacote e manifesto público foram conferidos. As evidências e limites estão em [VALIDACAO-DISTRIBUICAO-EQUIPE.md](VALIDACAO-DISTRIBUICAO-EQUIPE.md).
