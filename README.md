# Sais Blue CRM — equipe e WhatsApp

## Aplicativo único para atualizar — 2026.12.18.1

**Site na última mensagem:** a confirmação do atendimento, a orientação ao parceiro exclusivo e a última retomada sem resposta incluem um convite para ver as peças e comprar em https://saisblue.com.br. O encaminhamento atual é preservado. Veja [SITE-NAS-MENSAGENS.md](SITE-NAS-MENSAGENS.md).

**Origem Grasi:** leads transferidos da antiga carteira recebem a tag **G**, ao lado da responsável atual. O filtro **Grasi (inativo)** inclui esses repasses e os cards que ainda pertencem à conta anterior. A origem é recuperada do histórico confirmado, sem redistribuir a carteira nem alterar etapas, valores ou datas. Veja [ORIGEM-GRASI.md](ORIGEM-GRASI.md).

**Data manual e acompanhamento:** agendar uma chamada mantém as caixinhas D0/D1/D3 disponíveis. Ao marcar um atendimento, o CRM retoma a sequência do perfil e calcula a próxima chamada pela data real do registro. Desmarcar uma retomada por engano restaura o combinado anterior quando não restam novos atendimentos marcados. Veja [DATAS-VENDAS-E-RETORNOS.md](DATAS-VENDAS-E-RETORNOS.md).

**Menu de perfil no WhatsApp:** o cliente toca em Selecionar perfil e escolhe Lojista, Revenda ou Consumidor Final. A escolha é salva no card e o atendimento segue para a localização. Respostas escritas continuam aceitas, incluindo “Uso” isolado, corrigindo a pergunta repetida da conversa relatada. Retomadas já agendadas conferem o histórico antes de perguntar um perfil informado. Veja [MENU-PERFIL-WHATSAPP.md](MENU-PERFIL-WHATSAPP.md).

**Revendedor exclusivo por cidade:** consumidores finais de 11 municípios confirmados no RS/SC são orientados a comprar diretamente com o revendedor parceiro local. O card vai para Perdido com o motivo nas Observações, sem distribuição para Grasi/Maria nem novas retomadas. Lojistas e revendas mantêm Chai. Lista e detalhes em [REVENDEDORES-EXCLUSIVOS.md](REVENDEDORES-EXCLUSIVOS.md).

**Cadastro manual sem localização obrigatória:** cidade e estado são opcionais em Nova oportunidade. O card pode ser criado sem localização ou apenas com a UF e completado depois. Nome, WhatsApp, carteira privada e proteção contra telefones duplicados continuam validados. Veja [CADASTRO-SEM-LOCALIZACAO.md](CADASTRO-SEM-LOCALIZACAO.md).

**Retornos e vendas por data:** marque o atendimento realizado para calcular a próxima chamada pelo perfil; desmarque para corrigir um registro por engano. A última tentativa sem venda move o card para Perdido (D30 Lojista, D45 Revenda, D15 Consumidor), preservando negociação ativa e respostas novas da cliente. A data manual vale até a atendente marcar a retomada. Perdidos ficam fora do Mapa. O período de vendas é independente da próxima chamada e usa um histórico de compras dentro do mesmo cadastro. Veja [DATAS-VENDAS-E-RETORNOS.md](DATAS-VENDAS-E-RETORNOS.md).

**Filtrar por etapa:** em **Mapa** e **Contatos**, o seletor Todas as etapas fica no topo, junto de perfil, responsável e próxima chamada. O filtro combina com os demais, considera todas as páginas e atualiza os totais; no mapa, também filtra contatos sem localização. Perdidos não aparecem no Mapa. Veja [FILTRO-POR-ETAPA.md](FILTRO-POR-ETAPA.md).

**Desempenho:** o funil carrega 30 cards por coluna e o histórico é buscado ao abrir a ficha, em páginas de 100 mensagens. Atualizações sem mudanças não baixam cards nem refazem a tela; no funil, cards inalterados permanecem no lugar. Filtros e totais consideram toda a base autorizada. No teste com 5.000 contatos, a lista passou de 71 MB para cerca de 229 KB. Veja [DESEMPENHO-CRM.md](DESEMPENHO-CRM.md).

**Nome da equipe:** a atualização corrige o e-mail exibido como nome na conta selecionada como Maria para **Maria Bresolin**. Em **Equipe → Editar nome**, o administrador também pode corrigir o nome de qualquer integrante, sem trocar e-mail, senha, carteira ou regra de distribuição. Veja [NOME-MARIA-E-EQUIPE.md](NOME-MARIA-E-EQUIPE.md).

**Distribuição e saída da Grasi:** novos consumidores finais vão somente para Maria, com a exceção dos municípios de revendedor exclusivo. Lojistas e revendas seguem com Chai; marca própria continua com Willian. A atualização transfere os cards da Grasi que não estão em Perdido: Lojistas/Revendas para Chai e os demais para Maria. Perdidos ficam intactos. O acesso da Grasi é desativado, e etapas, histórico, valores e datas de lembretes são preservados. Veja [DISTRIBUICAO-EQUIPE.md](DISTRIBUICAO-EQUIPE.md).

**Sino e próxima chamada no card:** marque a caixinha do atendimento realizado, como D3, e a próxima data é calculada automaticamente. Chamadas vencidas recebem destaque vermelho e continuam na fila. O filtro de data foi simplificado para Hoje, Atrasados, Amanhã, 7 dias ou período. Ao marcar D14, D10 ou D7, o lembrete final fica em D30 para Lojista, D45 para Revenda ou D15 para Consumidor Final. Marcar o último retorno sem venda move o card para Perdido; desmarcar permite corrigir o registro e reabre apenas um encerramento automático ainda não alterado pela equipe. Leads de anúncio sem resposta ao assistente por 24h passam diretamente a Perdido com Sem Resposta; falhas de envio e atendimentos humanos são preservados. Acesso externo e WhatsApp preservados. Leia [RETORNOS-E-LEMBRETES.md](RETORNOS-E-LEMBRETES.md).

**Loja e contexto da conversa:** reconhece “loja”, “para loja” e abertura de uma loja como Lojista; “para uso” e “para uso próprio” como Consumidor Final. Não confunde a preposição “para” com a UF Pará. Aproveita localização já informada e respostas anteriores recebidas na conversa para perguntar só o dado faltante. Veja [CORRECAO-LOJA-E-CONTEXTO.md](CORRECAO-LOJA-E-CONTEXTO.md). A retomada em lote cancelada e o código de início do Windows permanecem sem alterações.

**Cadastro sem telefones duplicados:** o cadastro manual verifica todas as oportunidades, inclusive de outras atendentes e na lixeira, e recusa variações do mesmo número. A comparação considera formatação, DDI brasileiro e celular com/sem nono dígito, preservando o cadastro existente. O formulário mantém o preenchimento e mostra o erro junto ao WhatsApp. Esta correção mantém a reversão das alterações canceladas de 16/11. Leia [NUMEROS-SEM-DUPLICACAO.md](NUMEROS-SEM-DUPLICACAO.md).

**Novo atendimento com contexto, sem API paga:** interpreta intenção e dados da conversa, reconhece uso próprio e início de revenda e faz apenas as perguntas pendentes. White Label, Private Label, PL e WL recebem o perfil Marca própria e são encaminhados ao administrador original (Willian), com marca e volume nas Observações; esses dados são opcionais. Após 24 horas sem resposta a uma pergunta enviada pelo assistente, leads ainda não assumidos podem ser marcados como Perdido com Sem Resposta, inclusive quando o servidor ficou indisponível e não completou as retomadas. Fluxos humanos e falhas de envio são preservados. Veja [ATENDIMENTO-CONTEXTO-E-MARCA-PROPRIA.md](ATENDIMENTO-CONTEXTO-E-MARCA-PROPRIA.md).

**Edição sem bloqueio de localização:** perfil, responsável, valor, observação, Instagram e etapa do funil podem ser alterados mesmo sem cidade/UF. A ficha aceita salvar só a UF e completar a cidade depois. Cards pendentes continuam visíveis; o pin no mapa depende de um município válido. Permissões por responsável e proteção contra alterações simultâneas são preservadas.

**Atendimento:** “comprar para mim”, “pra mim” e variações de uso próprio identificam Consumidor Final. A finalidade explícita da compra prevalece sobre a profissão declarada; finalidades conflitantes exigem esclarecimento. A confirmação final apenas informa que o atendimento foi registrado e uma consultora entrará em contato, sem nome. A responsável continua registrada internamente no CRM.

Código da versão 2026.12.14.1 validado em **271 testes no Windows** e no Chromium, incluindo marcação após data manual, recálculo pelo dia real do atendimento, restauração do combinado ao desmarcar, preservação de registros posteriores, proteção de respostas novas, rascunhos intactos, distribuição, menu e demais fluxos. A integridade do pacote foi conferida. Evidências e limites em [DATAS-VENDAS-E-RETORNOS.md](DATAS-VENDAS-E-RETORNOS.md); distribuição em [DISTRIBUICAO-EQUIPE.md](DISTRIBUICAO-EQUIPE.md), simulação Meta em [MENU-PERFIL-WHATSAPP.md](MENU-PERFIL-WHATSAPP.md), parceiros em [REVENDEDORES-EXCLUSIVOS.md](REVENDEDORES-EXCLUSIVOS.md), cadastro em [CADASTRO-SEM-LOCALIZACAO.md](CADASTRO-SEM-LOCALIZACAO.md) e desempenho em [DESEMPENHO-CRM.md](DESEMPENHO-CRM.md). Depois de atualizar o servidor, recarregue a página do CRM nos computadores da equipe.

No Windows, use **SaisBlue-Atualizador.exe**: detecta a instalação, baixa e confere o pacote, para somente os processos do CRM, faz backup, atualiza e reinicia em segundo plano. Cria um atalho com opções de abrir, iniciar/reconectar e parar. Veja [ATUALIZAR-COM-UM-APLICATIVO.md](ATUALIZAR-COM-UM-APLICATIVO.md). O aplicativo usa o Python e o banco já instalados, sem extrair ZIP manualmente. Inclui os ajustes de qualificação e tags da versão anterior.

**Novo:** início automático com o Windows e monitor de recuperação do CRM/ngrok. Ao aplicar, autorize o pedido local de administrador do Windows; a tarefa executa com a conta original e direitos limitados, sem gravar senha. Não exige manter uma sessão aberta. Respeita a parada manual e aguarda o backup/atualização. O túnel continua publicando apenas o webhook. A causa da indisponibilidade relatada na empresa ainda não foi confirmada; publicar esta correção não comprova recuperação daquele servidor.

O início automático da versão 2026.11.11.1 foi aprovado em **120 testes no Windows**, incluindo tarefa automática, recuperação e atualização pelo canal público. Evidências e limites em [VALIDACAO-INICIO-AUTOMATICO.md](VALIDACAO-INICIO-AUTOMATICO.md).

[Baixar o aplicativo para Windows](https://github.com/wilmezzomo-source/teste_saisblue/raw/refs/heads/crm-windows/desktop/SaisBlue-Atualizador.exe). O canal `windows-release.json` fixa um commit imutável e a integridade SHA-256 conferida. Não confundir publicação do pacote com teste no servidor da empresa; a aplicação no servidor da empresa é feita pelo próprio aplicativo, sob a conta Windows que opera o CRM.

Versão própria para funil comercial e atendimento. O administrador original vê todos os cards, inclusive os sem responsável. Atendentes veem e editam apenas os atribuídos às próprias contas e podem cadastrar oportunidades manuais para si. O administrador gerencia acessos e transferências. Dados centralizados em SQLite, com autenticação Flask e execução por Waitress em Windows ou Linux.

**Estado real:** o usuário confirmou recebimento e resposta no WhatsApp oficial, além do primeiro atendimento automático de leads de anúncio no servidor. A versão **2026.11.10.1** entrega o app instalável no iPhone, Web Push e o assistente de HTTPS; precisa ser aplicada pelo atualizador no Windows. O DNS, a rede da empresa e a entrega real na tela bloqueada ainda dependem de ativação e validação com Telium/TI. Veja [VALIDACAO-IPHONE.md](VALIDACAO-IPHONE.md) para os testes concluídos e os limites.

## Qualificação e retomadas — 2026.11.10.1

Sem opção ATENDENTE ou limite de duas respostas. Perfil, cidade e UF são acumulados entre mensagens, mantendo o card na coluna atual ao qualificar, atribuir ou assumir. Cidade Ocidental/GO e nomes que começam com Cidade são preservados. A UF é preenchida quando o nome do município tem uma única correspondência no Brasil; homônimos exigem confirmação de estado. Dados válidos do catálogo alimentam a localização e o perfil. Todo Lojista e toda Revenda vão para Chai. Consumidores Finais vão somente para Maria, exceto municípios de revendedor exclusivo.

Até quatro retomadas: 20 minutos, 3 horas, 8 horas e 23h50 após a última mensagem do cliente, com textos diferentes e apenas o dado pendente. A apresentação não é repetida em mensagens de continuação. O prazo usa o horário assinado da mensagem recebida; sair/reiniciar o servidor não zera os registros. Sem template ou envio após 24h. Leia [QUALIFICACAO-E-RETOMADAS.md](QUALIFICACAO-E-RETOMADAS.md) e [VALIDACAO-ATENDIMENTO.md](VALIDACAO-ATENDIMENTO.md).

## iPhone e notificações na tela bloqueada — 2026.11.10.1

App instalável pelo Safari, com ícone da Sais Blue. **Avisos → Ativar notificações do aparelho** permite Web Push, inclusive com o app fechado. Requer HTTPS público, iOS 16.4+, instalação na tela inicial e permissão concedida no próprio iPhone. Cada dispositivo é vinculado à conta autenticada; o envio e a abertura conferem a atribuição atual da oportunidade. O aviso bloqueado contém apenas texto genérico, sem nome ou telefone do cliente. Existe teste agendado para 10 segundos. O serviço de envio faz parte do processo iniciado por `launch.py`; iniciar apenas o Flask de desenvolvimento não executa esse serviço.

No aplicativo Windows, **Configurar iPhone e acesso externo** abre o assistente: preparar chave local e solicitação à Telium/TI, ativar Caddy/HTTPS após DNS e roteador, e diagnosticar. O código não possui acesso administrativo à Telium ou ao roteador da empresa. O acesso externo só estará confirmado depois de abrir o domínio em 4G/5G e realizar o teste no aparelho. Consulte [IPHONE-E-ACESSO-EXTERNO.md](IPHONE-E-ACESSO-EXTERNO.md).

## Nomes e avisos — 2026.11.10.1

A ficha oferece **Editar nome**, inclusive antes de completar cidade/UF. A correção fica no histórico e não é substituída pelo nome de perfil nas mensagens seguintes do WhatsApp. Os avisos de novas oportunidades ficam em **Avisos**. O administrador recebe novas entradas; cada atendente recebe apenas contatos atribuídos à própria conta. **Ativar avisos com som** libera um toque neste navegador; o CRM precisa permanecer aberto. Consulte [NOMES-E-AVISOS.md](NOMES-E-AVISOS.md).

## Atalho WhatsApp, filtros e cards — 2026.11.10.1

A ficha oferece **Chamar no WhatsApp** para abrir a conversa pelo número cadastrado, no aplicativo ou Web conforme o aparelho. O administrador pode combinar **Responsável** e **Perfil** no topo do CRM. A seleção vale no funil, contatos, atendimento, mapa e indicadores. **Todos os responsáveis** remove apenas o filtro de responsável; **Sem responsável** mostra as oportunidades ainda sem conta atribuída. O filtro de perfil continua independente. Atendentes mantêm acesso apenas às próprias oportunidades. Os previews mostram somente as etiquetas de perfil e responsável, sem origem ou situação da qualificação. O administrador também pode excluir um card da ficha e recuperá-lo pela Lixeira.

## Anúncios, qualificação, tags e distribuição — 2026.11.06.4

Consulte [ATUALIZACAO-ANUNCIOS-E-QUALIFICACAO.md](ATUALIZACAO-ANUNCIOS-E-QUALIFICACAO.md) para atualizar sem reinstalar, dar acesso à equipe e ativar o roteiro.

- Novos contatos somente com origem de anúncio identificada pela Meta; continuações dos leads admitidos permanecem no histórico. Cadastros anteriores são preservados. Nova oportunidade permite inclusão manual explícita, com origem Manual e sem iniciar o robô. Apenas as próximas mensagens desse telefone são admitidas, além dos leads de anúncios.
- Roteiro fixo opcional no WhatsApp para Lojista/Revenda/Consumidor Final e cidade/UF, com respostas persistidas, fila durável e pausa para atendimento humano. Ativar em Integrações após escolher as contas ativas da equipe.
- Todo Lojista e toda Revenda → Chai. Consumidores Finais → Maria, exceto municípios de revendedor exclusivo.
- Tag de perfil, filtro compartilhado entre as visões e resultados separados por perfil. Assumir/encaminhar atendimento pausa o roteiro.
- Etapa Proposta enviada removida; cards antigos nela migram para Negociação com auditoria.


## Política de privacidade para publicação do app

Páginas estáticas em `docs/`, com o contato confirmado da empresa, política específica do CRM e instruções de exclusão. Consulte `PUBLICAR-POLITICA-META.md`: revisar o texto, ativar GitHub Pages na branch `crm-windows` e pasta `/docs`, verificar as URLs públicas e então cadastrar na Meta. O commit não ativa Pages nem publica o app Meta automaticamente. Não exige atualizar o servidor Windows.

## Piloto de webhook HTTPS — 2026.11.06.3

Veja `CONECTAR-WHATSAPP-HOJE.md`: conector ngrok autorizado para teste, com gateway somente para o callback, verificação do número/app e validação de desafio e isolamento. Novos comandos usam o Python existente; o atualizador também não depende do launcher `py`. Não foi executado com a conta ngrok/Meta real, e não é uma implantação persistente de produção.

## Correção de mapa 2026.11.06.2

O mapa inicia com cartografia local e pins, sem depender de tiles externos. Ruas OpenStreetMap são opcionais, com política de Referer apropriada e retorno ao mapa local em falha. Veja `CORRECAO-MAPA.md` para aplicar sem reinstalar ou alterar banco/configuração.

## Localização e mapa

Cidade/UF obrigatórias nos cadastros manuais, Instagram e aba Mapa com pins por município e filtros por UF/etapa. A migração preserva o banco; contatos antigos e mensagens WhatsApp sem cidade ficam sinalizados como pendentes. Confira `AJUSTES-LOCALIZACAO.md` para o fluxo, atualização Windows, fontes cartográficas e limites. A versão em preparação usa a logo original e as fontes Montserrat/Instrument Serif do site oficial; incluída na versão 2026.11.06.1.

## Entrada em uso

Siga `ENTRAR-EM-USO-HOJE.md` por etapas: atualizar com backup, validar o acesso da equipe, consultar o número oficial na Meta e só então configurar HTTPS/webhook e validar envio/recebimento reais. `VALIDAR-INSTALACAO.cmd` faz a checagem local; `DIAGNOSTICAR-WHATSAPP.cmd` consulta o número oficial sem enviar ou registrar nada. Os relatórios gerados não contêm tokens e não entram no Git. Erros recebidos da Meta agora ficam com código e orientação no histórico da mensagem.

## Funcionalidades

- Login individual, senha com scrypt, sessão de 12 horas com cookie HttpOnly e CSRF; Secure em produção.
- Convites de uso único, validade de 48h; redefinição de senha por link de 1h; desativação de usuários e revogação de sessões.
- Atendentes podem alterar etapa, valor, perfil e observações e adicionar notas somente nas próprias oportunidades. Apenas o administrador original altera responsáveis e acessa cards de toda a equipe ou sem responsável.
- Verificação de versão para impedir sobrescrita por edições simultâneas; sincronização do funil a cada 5 segundos; histórico com autor e alterações.
- Cadastro automático por telefone no webhook, verificação HMAC, filtro do número receptor, deduplicação de eventos e dados do anúncio quando enviados pela Meta.
- Adaptador oficial para responder texto na janela de 24h, identificador de pedido contra reenvio duplicado, estados de envio e atualizações de entrega/leitura.
- Backup consistente do SQLite e kit de instalação Windows com tarefas de aplicação, HTTPS e backup diário.

## Acesso na rede interna e configuração da Meta

Para atualizar uma instalação que já está funcionando, veja `REDE-E-WHATSAPP.txt`. O novo assistente `ATIVAR-REDE-E-WHATSAPP.cmd` configura o IP privado e uma regra de firewall restrita à sub-rede, preservando banco e credenciais. Usa HTTP para validação na rede local; HTTPS continua necessário para proteger o acesso em operação. Execute na pasta original do CRM, como administrador para a regra do Windows. O assistente também verifica as credenciais diretamente na Meta e confere o número +55 54 3443-6405 antes de salvá-las. Não substitui a publicação/assinatura de um webhook HTTPS.

Para manter o CRM restrito à rede interna e receber eventos reais da Meta, há o modelo `deploy/Caddyfile-whatsapp-only`, que expõe apenas `/webhooks/whatsapp`. DNS, certificado, proxy e conta Meta ainda precisam ser configurados no ambiente real. O comando Windows `Proxy` usa esse modelo quando `APP_ENV=lan`.

## Instalar no servidor Windows

Para um primeiro teste no próprio Windows, extraia o pacote e abra `INICIAR-NO-WINDOWS.cmd`: o assistente instala as dependências, solicita nome/e-mail/senha e abre o CRM local. Requer Python 3.12+ com launcher `py`. Não configura domínio ou WhatsApp e não instala acesso remoto. Veja `COMECE-AQUI.txt`.

Para publicação e início automático, siga [deploy/INSTALAR-WINDOWS.md](deploy/INSTALAR-WINDOWS.md). O documento inclui os comandos, requisitos de DNS/HTTPS, cadastro do administrador, acesso da equipe, conexão Meta e um pedido pronto para encaminhar à Telium/TI.

Ainda é necessário acesso autorizado ao servidor, domínio/HTTPS e credenciais oficiais da Meta. O telefone informado (+55 54 3443-6405) é apenas referência de negócio, não uma credencial ou identificador da API. Não foram feitas mudanças no site, e-mails ou DNS.

## Atualizar e acessar a instalação existente

Não é necessário reinstalar o CRM a cada versão. Veja `COMO-ATUALIZAR-E-ACESSAR.txt`. Nesta versão, `ATUALIZAR-NO-WINDOWS.cmd` poderá ser executado da pasta nova extraída para selecionar a instalação antiga, fazer backup e atualizar somente o código/dependências. Usuários usam o navegador; somente o servidor Windows executa o programa. Logo/fontes e o atualizador foram testados localmente e incluídos na versão 2026.11.06.1; a execução no Windows da empresa ainda deve ser validada.

## Desenvolvimento local

Python 3.12+:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Crie `.env` a partir de `.env.example` e, para testar localmente, use `APP_ENV=development`, `APP_URL=http://127.0.0.1:3000`, `CRM_DB=data/crm.sqlite3` e, se desejar simulações, `ALLOW_SIMULATION=1`. No Windows use `.venv\Scripts\python.exe`.

```bash
.venv/bin/python launch.py check
.venv/bin/python launch.py admin --email EMAIL_REAL --name NOME_REAL
.venv/bin/python launch.py serve
```

O comando de administrador solicita a senha sem exibi-la. Abra http://127.0.0.1:3000. Convide membros em **Equipe**. Não há envio automático de convites por e-mail. Os dados do protótipo anterior são migrados por adição de colunas, sem apagar contatos ou mensagens; faça backup antes de atualizar. A configuração de exemplo usa um banco novo em `data/`; para migrar um banco anterior, copie-o consistentemente e configure `CRM_DB` para esse arquivo.

## Testes

```bash
.venv/bin/python -m unittest -v
node --check public/app.js
node --check public/auth.js
node test_ui.cjs
```

O teste de navegador requer Playwright e Chromium (disponíveis no ambiente de desenvolvimento). Ele sobe sua própria instância temporária em loopback na porta 3001, com contas e senhas efêmeras, e apaga o banco ao terminar; não cria contas na aplicação principal. Verifica dois usuários, convite, edição por membro, conflito entre fichas abertas, histórico, notas, persistência, navegação, logout e viewport de celular. Usa `.venv/bin/python` e `/usr/bin/chromium`; para outro ambiente ajuste o executável Python do teste e/ou `CHROMIUM_PATH`.

Os testes do servidor cobrem autenticação, CSRF, autorização, convites, bloqueio de acesso, limitação de login, conflito concorrente, migração, webhook, idempotência de envio e timeout. As imagens `preview*.png` são capturas dessa instância temporária de testes.

## Limites e operação

Uma única instância de aplicação/banco em disco local. Não usar SQLite em compartilhamento de rede nem escalar para múltiplos servidores sem migrar para um banco adequado. O polling e a consulta de histórico completa são apropriados para validação/equipe pequena; volume alto requer paginação, processamento em fila e monitoramento. O pacote não configura infraestrutura sozinho e não foi certificado no Windows da empresa. Definir políticas de retenção/LGPD e testar recuperação de backup antes de usar dados reais.

WhatsApp: sem templates fora da janela de 24h e sem download/exibição de mídia nesta versão. Configuração de credenciais não comprova conexão. É necessário testar recebimento, resposta e entrega com a conta real após publicação. Simulação não abre janela de envio. A distribuição por perfil e estado e o roteiro fixo de qualificação estão disponíveis. Não há IA generativa, importação de histórico antigo ou sincronização dos envios feitos no aplicativo por eventos de eco.

## Referência DeskcommCRM

Análise inicial do README, licença e manifesto de https://github.com/melgarafael/DeskcommCRM no commit `3f16949cabb69222da9356b2a453d5eb67d9b0f1`. Licença MIT, com suporte documentado a Meta Cloud API, Next.js e Supabase. A cópia está em `/workspace/deskcomm-reference`. Esta aplicação foi escrita de forma independente e não é um fork nem uma auditoria do projeto original.
