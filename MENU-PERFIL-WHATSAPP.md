# Menu de perfil no WhatsApp — 2026.12.07.1

Quando o perfil ainda é desconhecido, o primeiro atendimento automático envia uma lista nativa do WhatsApp. O cliente toca em **Selecionar perfil**, escolhe **Lojista**, **Revenda** ou **Consumidor Final** e confirma a resposta. Cada opção tem uma descrição curta; Consumidor Final explica “Quero comprar para meu uso”.

A seleção é salva no perfil do card e no histórico como texto legível. O assistente segue para a cidade/UF que ainda faltar. Se a localização já estiver confirmada, conclui a qualificação sem perguntar novamente. O cliente também pode escrever livremente: **Uso**, uso próprio, para mim, loja e revenda continuam válidos.

## Correção da conversa com “Uso”

O reconhecedor aceitava “para uso”, mas não a resposta isolada “Uso”. Isso deixava o perfil vazio e fazia perguntas repetidas. Agora a palavra isolada, com variações de caixa, pontuação ou emoji, identifica Consumidor Final. Negativas e uso comercial não recebem essa classificação só por conterem a palavra “uso”.

Antes de uma retomada que já estava agendada para um lead de anúncio, o assistente confere até 32 respostas recentes daquele contato. Se já houver um perfil compreensível, aproveita a resposta e pergunta somente o dado que falta. A retomada usa o limite restante da sequência; não cria uma rotina de contato em lote, não inicia conversas sem lembrete agendado e não amplia a janela de 24 horas. Uma negativa mais recente impede recuperar um perfil antigo.

O menu é enviado apenas enquanto falta o perfil. Perguntas de localização, conclusão e a última mensagem de encerramento continuam em texto. A resposta do menu é identificada pelo ID da opção, não por um título arbitrário recebido no webhook. Respostas duplicadas não repetem a qualificação.

## Regras preservadas

- Somente anúncios admitem novos leads automaticamente; oportunidades manuais continuam humanas.
- Lojistas e revendas seguem para Chai. Consumidores finais seguem na alternância Grasi/Maria, com a exceção dos 11 municípios de revendedor exclusivo: orientação ao parceiro e Perdido.
- Marca própria continua com Willian e aceita informações escritas. Não exige API de IA, nova chave ou modelo aprovado para o menu dentro da janela da Meta.
- Envios sem confirmação não são repetidos automaticamente. Credenciais, acesso externo e início do Windows não foram alterados.

Use **Sais Blue CRM → Atualizar e abrir CRM** no servidor, confirme **2026.12.07.1** e recarregue os navegadores. Mensagens antigas já entregues não são transformadas em menus.

## Validação

- Suíte local: 259 testes sem falhas; dois casos exclusivos de Windows ignorados no Linux.
- Payload nativo de lista conferido: três opções, IDs estáveis, limite do corpo, título do botão e descrições. Os testes usam o formato real de resposta `list_reply`, também aceitam `button_reply` com os IDs reconhecidos e recusam IDs desconhecidos ou malformados.
- Conversa reproduzida com “Uso” repetido no mesmo minuto e no dia seguinte: salva Consumidor Final, pede somente a cidade e conclui com a distribuição correta. Retomada já agendada aproveita “Uso” recebido antes da correção sem aumentar o limite da sequência.
- Reinício, webhook duplicado, conversa comum fora do CRM, intervenção humana, janela expirada, envio incerto, negativa recente e revendedor exclusivo foram verificados.
- Chromium: escolha de Revenda por webhook de menu entra no card e segue para a cidade; os demais fluxos do CRM também passaram. Sintaxe JavaScript e service worker conferidos.
- [Verificação no Windows](https://github.com/wilmezzomo-source/teste_saisblue/actions/runs/47820100016): concluída com sucesso, incluindo 259 testes, compilação do aplicativo, ciclo de atualização/reinício e service worker.
- Pacote imutável: `e33638f12c3d8269432bbf231db979563081b965`; 171 arquivos e 3.839.022 bytes. Todos os arquivos foram comparados com o código publicado, sem banco ou credenciais.
- SHA-256: `269197597e7a5833b3e07727cdae2521864fd69992384accfd3614bf92c7afd9`.

A execução Windows acima antecedeu a ativação do manifesto 2026.12.07.1; o teste de instalação pelo canal ainda consultou a versão 2026.12.03.2. O pacote novo teve conteúdo e integridade conferidos separadamente.

As verificações usam dados fictícios e o envio Meta é simulado. O formato e o processamento foram testados; a exibição do menu no aparelho e a entrega pelo número oficial precisam ser observadas depois de atualizar o servidor. Nenhuma mensagem foi enviada a clientes reais durante os testes.
