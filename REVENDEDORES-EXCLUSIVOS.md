# Consumidor final em cidade com revendedor exclusivo — 2026.12.03.2

No primeiro atendimento automático de leads de anúncio, quando o perfil for **Consumidor Final** e o município/UF estiver confirmado, o assistente orienta a compra diretamente com o revendedor parceiro da cidade. O card vai para **Perdido**, mantém perfil e localização, e registra o motivo nas **Observações**. Não é distribuído para Grasi/Maria e não consome a vez da alternância. As retomadas automáticas desse atendimento são encerradas.

| Cidade | UF |
| --- | --- |
| Bento Gonçalves | RS |
| Caçapava do Sul | RS |
| Sarandi | RS |
| Dois Irmãos | RS |
| Ipê | RS |
| São Jorge | RS |
| São Miguel do Oeste | SC |
| Serafina Corrêa | RS |
| Tapejara | RS |
| Tenente Portela | RS |
| Três Passos | RS |

As UFs foram confirmadas pelo usuário. A correspondência usa o município do catálogo, incluindo a UF. Sarandi/PR e Tapejara/PR continuam na distribuição normal. Quando há homônimas e falta a UF, o assistente pergunta o estado antes de decidir.

Exemplo de resposta: “Em Bento Gonçalves/RS, a Sais Blue tem um revendedor parceiro exclusivo. Para comprar peças para seu uso, procure o revendedor parceiro da sua cidade e faça a compra diretamente com ele. Obrigado pelo interesse na Sais Blue!”

Nomes, telefones e endereços dos parceiros não foram fornecidos; a mensagem não inventa esses dados. Lojistas e revendas continuam com Chai. Consumidores de outras cidades continuam alternando entre Grasi e Maria. Marca própria segue com Willian.

A regra acompanha a qualificação automática. Não faz varredura retroativa de carteiras já atribuídas, cadastros manuais ou vendas concluídas. Conversas comuns continuam fora do CRM. A mensagem usa a mesma fila e janela de 24 horas da Meta; falhas e envios sem confirmação ficam visíveis na ficha e não são reenviados cegamente. O encerramento pelo parceiro não é identificado como “Sem Resposta”.

No servidor, use **Sais Blue CRM → Atualizar e abrir CRM**, confirme **2026.12.03.2** e recarregue os navegadores da equipe.

## Validação

- 251 testes locais sem falhas; dois casos exclusivos de Windows ignorados no Linux. Os novos cenários cobrem as 11 cidades, homônimas, UF em mensagem separada, preservação de notas, alternância da equipe, reinício, duplicidade de webhook, falha de envio e janela expirada.
- Chromium: consumidor de Serafina Corrêa/RS recebe a orientação simulada; a ficha mostra Perdido, motivo e ausência de novas retomadas. Atendente não recebe acesso ao card sem responsável. Cadastro manual sem localização, retornos, vendas e demais fluxos continuam aprovados.
- Service worker e sintaxe JavaScript conferidos. As verificações usam somente dados fictícios e não enviam mensagens a clientes reais.
