# Prompt do protótipo na Lovable

Este foi o pedido usado para gerar a primeira versão da tela, antes de o projeto passar para código próprio. A versão final não usa a Plaid: os dados ficam em `data/cliente.json`.

---

Crie o app web "Cabe no Mês", em português do Brasil. É a página de uma loja fictícia, a Aurora Casa, com um assistente de chat que responde se uma compra cabe no mês do cliente e tira dúvidas sobre contas, saldos e gastos. Os dados vêm de um banco de teste da Plaid (Sandbox). É um projeto de estudo: não há venda, pagamento nem login.

## Tela
- Uma página só. No computador, produtos à esquerda e chat à direita. No celular, o chat vem primeiro, com campo fixo embaixo, e os produtos em uma faixa horizontal acima dele.
- Seis produtos, cada um com ícone simples, nome, preço e o botão "Cabe no meu mês?": Fone sem fio R$ 189,90; Cafeteira R$ 349,90; Fritadeira elétrica R$ 459,00; Cadeira de escritório R$ 899,00; Smart TV 43" R$ 2.199,00; Notebook R$ 3.499,00. O botão envia a pergunta ao chat.
- Selo sempre visível: "Demonstração com dados fictícios".
- Saudação inicial e cinco sugestões clicáveis: "Quais são minhas contas?", "Quanto tenho disponível?", "Quanto gastei por categoria?", "Mostre as últimas transações", "Uma compra de R$ 600 cabe no meu mês?".
- Enter envia, Shift+Enter quebra linha, mensagem vazia não envia. Estados de carregando, erro com botão de tentar de novo, e vazio. Botão "Nova conversa". Histórico só na memória da página.
- Cada resposta tem um texto curto e, quando fizer sentido, um cartão ou tabela. Embaixo, um item recolhido "De onde veio este dado" com: ferramenta MCP chamada, endpoint da Plaid, período e quantidade de registros.
- Visual sóbrio: fundo claro, verde escuro como cor principal, um tom quente de apoio, cantos discretos, sem gradiente e sem emoji. Contraste AA, foco visível no teclado, textos com no mínimo 16 px, rótulos para leitor de tela e aria-live nas respostas.

## Backend
Use o backend da Lovable com dois segredos que eu mesmo vou preencher: PLAID_CLIENT_ID e PLAID_SECRET. Nunca envie segredo, access_token ou public_token ao navegador, aos logs ou às respostas. Só use https://sandbox.plaid.com.

1. Função "mcp-financeiro": um servidor MCP real, Streamable HTTP, JSON-RPC 2.0, com initialize, tools/list e tools/call. Só leitura. Ferramentas:
   - listar_contas: chama /accounts/get.
   - listar_transacoes (dias, limite, conta): chama /transactions/get e percorre todas as páginas.
   - resumir_gastos (dias): total por categoria.
   - simular_compra (valor, descricao): aplica a regra da compra.
   Valide as entradas: dias de 1 a 90, limite de 1 a 50, valor maior que 0 e até 100000.
2. Função "chat": recebe a pergunta, escolhe a ferramenta e a chama pelo protocolo MCP na função "mcp-financeiro", como cliente MCP. Primeiro tente reconhecer a pergunta por regras simples de palavras e valores em reais. Só se não reconhecer, use a IA da Lovable para escolher a ferramenta e os parâmetros. Se a IA falhar ou faltar crédito, responda com a lista do que o assistente sabe fazer. A IA nunca escreve números: todos os valores e o texto da resposta saem de modelos no código, com os dados da ferramenta. Mensagens com até 500 caracteres e limite de 20 perguntas por minuto por visitante.

## Cliente fictício na Plaid
Crie o Item com /sandbox/public_token/create, institution_id "ins_109508", initial_products ["transactions"], options.override_username "user_custom" e options.override_password com o JSON da configuração em texto. Troque o public_token em /item/public_token/exchange. Guarde o access_token em uma tabela sem nenhum acesso público, lida só pelo backend, e recrie o Item se ele tiver mais de 5 dias. Se vier PRODUCT_NOT_READY, espere 2 segundos e tente até 5 vezes.

Todas as contas e transações em BRL. Gere as datas em relação ao dia da criação, em três ciclos de 30 dias, com deslocamentos entre 6 e 84 dias atrás. date_posted é um dia depois de date_transacted. Na Plaid, valor positivo é saída e negativo é entrada.
- Conta corrente (depository, checking), saldo atual 2300 e disponível 2150. Em cada ciclo: Salario Empresa Horizonte -4200; Aluguel Residencial Ipe 1200; Energia Luz do Vale 160; Internet Fibra Clara 110; Celular Linha Sul 55; Supermercado Bom Dia 220, 235 e 195; Farmacia Vida 70; Academia Movimento 100; Pagamento fatura cartao 505; Transferencia para poupanca 300.
- Poupança (depository, savings), saldo e disponível 3000. Em cada ciclo: Transferencia recebida da corrente -300.
- Cartão de crédito (credit, credit card), saldo devedor 640, limite 4000, disponível 3360. Em cada ciclo: Transporte Rota Urbana 110 e 110; Delivery Sabor em Casa 80, 75 e 85; Streaming Cine Lar 45; Pagamento recebido -505. Mais duas transações pendentes no cartão, com date_posted no futuro: Delivery Sabor em Casa 62 e Transporte Rota Urbana 28.

## Regras de cálculo, todas no código
- Categoria pela primeira palavra da descrição: Aluguel, Energia, Internet e Celular = Moradia e contas; Supermercado = Mercado; Delivery = Delivery; Transporte = Transporte; Farmacia e Academia = Saúde; Streaming = Lazer; Salario = Renda. Transferencia e Pagamento = Movimentação entre contas. O resto = Outros.
- Movimentação entre contas não é gasto nem renda. Pendentes aparecem separadas e ficam fora dos totais.
- Saldo devedor do cartão é dívida, nunca dinheiro disponível. Limite do cartão também não é dinheiro disponível.
- Renda média = entradas de Renda dos últimos 90 dias dividido por 3. Gasto médio = gastos confirmados dos últimos 90 dias dividido por 3. Sobra do mês = renda média menos gasto médio.
- Compra à vista: "Cabe" se o valor for até 50% da sobra e até o disponível da conta corrente. "Aperta" se passar de 50% mas for até 100% da sobra e até o disponível da conta corrente. Nos outros casos, "Não cabe".
- Se não der "Cabe", mostre o menor número de parcelas iguais, de 2 a 12, em que a parcela fica em até 50% da sobra, avisando que a conta é sem juros. Se nem em 12 vezes couber, diga isso.
- A resposta da compra mostra renda média, gasto médio, sobra, valor e o resultado, com a frase "Simulação com dados fictícios, não é recomendação financeira."
- Valores no formato R$ 1.234,56. Campo ausente aparece como "Não informado". Nunca invente dado.
- Se pedirem pagamento, transferência, empréstimo ou outro assunto, diga em uma frase que o assistente só consulta e simula.

## Código
TypeScript. Não escreva nenhum comentário no código. Crie testes automáticos para as regras de categoria, totais e compra. Enquanto os segredos não existirem, o app deve mostrar "Banco de teste não configurado", sem usar dados locais no lugar.
