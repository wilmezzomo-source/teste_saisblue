# Cadastro manual com localização opcional — 2026.12.03.1

Em **Nova oportunidade**, cidade e estado são opcionais. Você pode cadastrar o contato sem os dois campos ou informar somente a UF. O nome e um WhatsApp válido continuam obrigatórios, e números já existentes continuam bloqueados, inclusive em outras carteiras e na lixeira.

O card mostra a localização pendente. Abra a ficha e preencha cidade/UF quando souber. Para aparecer como pin no Mapa, precisa de um município válido; até lá, permanece na lista de localização pendente, conforme os filtros e permissões. Perdidos continuam fora do Mapa.

Quando preenchidos, cidade e estado são validados pelo catálogo. Estado ou município inválido não é aceito. Atendentes continuam criando oportunidades para a própria carteira, e o cadastro manual não inicia o assistente do WhatsApp.

Use **Sais Blue CRM → Atualizar e abrir CRM** no servidor e confirme **2026.12.03.1**. Recarregue a página nos computadores da equipe. A atualização preserva dados, vendas, lembretes, distribuição e acessos existentes.

## Validação da atualização

- Suíte local: 244 testes sem falhas, com dois casos exclusivos de Windows ignorados no Linux.
- Chromium: atendente cadastra uma oportunidade sem cidade/UF, abre a ficha e completa a localização depois. Também foram verificados duplicidade de telefone, carteira privada, edição, lembretes e vendas.
- [Verificação no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/47191961685): concluída sem falhas, incluindo 244 testes, compilação do aplicativo, ciclo de atualização/reinício e service worker.
- Pacote: commit `49f6d3787d2b4b61e07cdad9a368eb78a7527229`, 166 arquivos, 3.825.731 bytes. Todos os arquivos comparados com o código publicado; sem banco, configuração privada ou credenciais.
- SHA-256: `20ee5306901508ff30c693147dffb3fc23361975df8b3484e3f7fb2daa2181ba`.

A execução Windows acima antecedeu a ativação do novo manifesto; a instalação pelo canal durante esse teste ainda consultou a versão 2026.12.02.1. O pacote novo teve todos os arquivos e a integridade comparados separadamente. As verificações usam dados fictícios e não acessam o banco da empresa. Aplicar a versão no servidor depende de executar o atualizador acima.
