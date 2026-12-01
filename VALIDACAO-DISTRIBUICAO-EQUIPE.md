# Validação da distribuição — 2026.12.01.1

Todo Lojista e toda Revenda passam a ser atribuídos à conta configurada de Chai. Consumidores Finais alternam entre as contas configuradas de Grasi e Maria, começando por Grasi. PL/WL continua com o administrador original. A regra atua ao qualificar oportunidades de anúncio ainda sem responsável; não redistribui carteiras já atribuídas ou oportunidades manuais.

## Testes concluídos

- Suíte local: 225 testes, sem falhas, com dois casos exclusivos de Windows ignorados no Linux.
- [Código no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/46659425598): execução concluída com sucesso, incluindo 225 testes, compilação do aplicativo e verificação do service worker.
- Chromium: três seletores de contas em Integrações, configuração salva com Maria, duas consumidoras reais do cenário de teste destinadas respectivamente a Grasi e Maria. A suíte existente de privacidade, paginação, filtros, qualificação, lembretes e interface móvel também passou.
- Matriz existente atualizada: Lojista/Revenda com Chai em todas as UFs e Consumidor Final usando a alternância.
- Oito cenários novos: sequência preservada após reinício e duplicação de webhook; seis chegadas simultâneas alternadas; descoberta de Maria em configuração anterior sem gravação durante leitura; vínculo por ID após editar o nome; homônimas exigindo seleção explícita; conta inativa sem consumir vez; configurações preservando a sequência; carteira privada e cadastro manual; rollback da atribuição e da vez na mesma transação. Alguns cenários verificam mais de uma dessas condições.

A alternância usa uma chave própria em crm_settings, atualizada na mesma transação que atribui o card. O recebimento e o trabalhador já usam BEGIN IMMEDIATE. Não há contador em memória nem redistribuição baseada em contagem da carteira. Salvar o formulário, receber mensagens duplicadas ou criar uma oportunidade manual não reinicia a ordem.

## Pacote publicado

O manifesto público oferece **2026.12.01.1**, fixado no commit imutável `4344c8bd92225d0b0f1766a1aef639b490714ed6`, com SHA-256 `9055132c6598e808b38bc5179a7b3e7c6ff7cd43c6c9578a89da391daa56a33d`.

O ZIP público tem **3.798.406 bytes**. Os 157 arquivos rastreados do commit foram comparados byte a byte com o pacote. Não contém banco, .env, chave privada, diretório de execução ou a recuperação em lote cancelada. O manifesto remoto foi comparado com o local e seu hash foi conferido com o ZIP.

## Limites e aplicação

Os testes usam dados fictícios, Meta simulada e Windows isolado. O teste Windows do código foi concluído antes de ativar o novo manifesto; os casos que baixam o aplicativo nessa execução usaram o canal anterior. A ativação aciona uma nova execução automática do Windows. O resultado citado acima não comprova atualização do servidor da empresa.

Não houve acesso ao servidor ou aos leads reais. Textos do WhatsApp, roteiro, lembretes, portas, início do Windows, permissões de carteira e responsáveis existentes foram preservados. Maria é aproveitada do cadastro quando há uma única conta ativa de atendente com esse primeiro nome; em caso de homônimas, a conta deve ser selecionada em Integrações.

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM** e confirme **2026.12.01.1**. Recarregue os navegadores e confira as três contas em **Integrações → Primeiro atendimento automático**. Instruções completas em [DISTRIBUICAO-EQUIPE.md](DISTRIBUICAO-EQUIPE.md).
