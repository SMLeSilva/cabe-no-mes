# Cabe no Mês

Chat dentro de uma loja fictícia que responde, na hora da compra: **isso cabe no meu mês?**

**[Abrir o site](https://cabe-no-mes-three.vercel.app)**

![Tela da loja com o chat respondendo que a cadeira aperta o mês](docs/tela.png)

O preço sozinho não diz se dá para comprar, e o saldo engana, porque ainda faltam aluguel, mercado e fatura. O chat compara o preço com o que sobra por mês e mostra a conta.

> A loja, a cliente e todos os valores são inventados. O projeto é de estudo, não faz pagamento e não é recomendação financeira.

## O que ele responde

| Pergunta | Ferramenta | Resposta |
| --- | --- | --- |
| A cafeteira de R$ 349,90 cabe? | `simular_compra` | Cabe: usa 26% da sobra do mês |
| Quais são minhas contas? | `listar_contas` | Saldos e fatura em aberto |
| Gastei muito com delivery? | `resumir_gastos` | R$ 720,00 em 3 meses, mês a mês |
| Mostre as últimas transações | `listar_transacoes` | As cinco mais recentes |

## O caminho de uma pergunta

```mermaid
flowchart LR
    T["Tela<br/>public/"] -- "POST /api/chat" --> A["API<br/>FastAPI"]
    A --> G["Agente"]
    G -- "qual ferramenta?" --> I["Gemini"]
    G -- "protocolo MCP" --> M["Servidor MCP"]
    M --> R["Regras<br/>src/regras.py"]
    R --> D[("data/cliente.json")]
    X["Outra IA compatível"] -. "POST /mcp" .-> M
```

1. A tela manda a mensagem para a API.
2. O agente pede ao servidor MCP a lista de ferramentas e a entrega ao Gemini, que escolhe uma.
3. O servidor MCP lê os dados e o código faz a conta.
4. A frase da resposta é montada pelo código. Em "De onde veio este dado", a tela mostra a ferramenta, o arquivo e o período.

É um monolito modular: um repositório e um deploy, com cada parte no seu módulo.

## Decisões

- **A IA não calcula nem escreve valores.** Ela só escolhe a ferramenta. Se devolver um preço que não está na pergunta nem no catálogo, o chat pede o preço.
- **Sem a IA, o chat continua.** As perguntas prontas chamam a ferramenta direto, e uma leitura por palavras-chave assume quando o Gemini falha.
- **Só leitura.** Pedidos de Pix, pagamento ou empréstimo são recusados antes de chegar à IA.
- **Limite de uso** por minuto e por dia. Ele fica na memória de cada instância, então é aproximado.

### Como a conta é feita

- Sobra do mês = renda média menos gasto médio dos três meses do arquivo.
- Livre na conta = disponível da conta corrente menos a fatura em aberto. Limite do cartão não conta.
- **Cabe:** até 50% da sobra. **Aperta:** até 100% da sobra. **Não cabe à vista:** acima disso. Nos dois primeiros casos, o valor também precisa estar livre na conta.
- Transferências entre contas, pagamento de fatura e transações pendentes ficam fora dos totais.

O corte de 50% é uma escolha deste projeto, não uma regra oficial.

## Servidor MCP

O servidor fica em `/mcp`, no formato Streamable HTTP, sem login, porque os dados são fictícios e só há leitura. Para usar em outra IA compatível, adicione um servidor MCP do tipo HTTP com o endereço `https://cabe-no-mes-three.vercel.app/mcp`.

O chat fala com o mesmo servidor pelo protocolo MCP, mas em memória, sem sair para a internet.

## De onde vêm os dados

De [`data/cliente.json`](data/cliente.json), com três contas e as transações de setembro a novembro de 2026. O desafio original usa a Plaid e a Pluggy. Aqui, a escolha foi por dados locais: o projeto abre sem conta nem chave de banco, e o esforço foi para o servidor MCP e as regras.

Para trocar a fonte, basta mudar `src/dados.py`. Os dois servidores MCP do desafio são configurados assim, na IA de sua preferência:

| Servidor | Tipo | Configuração |
| --- | --- | --- |
| Pluggy (documentação) | HTTP | `https://mcp.pluggy.ai/mcp`, sem chave |
| Plaid (banco de teste) | STDIO | comando `uvx`, argumento `mcp-server-plaid`, variáveis `PLAID_CLIENT_ID` e `PLAID_SECRET` do Sandbox |

A Plaid serve como laboratório. No Brasil, dados reais dependem do consentimento do cliente no Open Finance.

## Como o projeto foi feito

- O primeiro protótipo da tela saiu da Lovable, com [este prompt](docs/prototipo-lovable.md). Depois, o projeto passou para código próprio.
- A API e o limite de uso partiram do meu [pipeline de crédito com IA](https://github.com/SMLeSilva/pipeline-credito-ia-generativa).
- São novos o servidor MCP, as regras da compra, os dados, a tela e os testes.

## Publicar

1. Importe o repositório na Vercel.
2. Crie a variável `GEMINI_API_KEY`. Sem ela, o site funciona com as perguntas prontas e as palavras-chave.

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

Eles cobrem as contas, a leitura de valores em reais, o servidor MCP e os casos em que a IA falha ou inventa um preço. Nenhum teste chama o Gemini.

## Stack

Python, FastAPI, MCP Python SDK, Gemini, HTML, CSS e JavaScript.

---

Projeto final do bootcamp Bradesco, Agentes de IA do Zero à Prática, da DIO.
