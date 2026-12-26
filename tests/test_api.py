import json
from types import SimpleNamespace

import anyio
import pytest
from fastapi.testclient import TestClient

from api import index
from src.agente import Agente
from src.limite import Limitador


@pytest.fixture(scope="module")
def cliente():
    index.limitador = Limitador(1000, 1000, 1000)
    with TestClient(index.app) as teste:
        yield teste


class IaFalsa:
    def __init__(self, nome=None, argumentos=None, erro=None):
        self.nome, self.argumentos, self.erro = nome, argumentos, erro
        self.chamadas = 0
        self.aio = SimpleNamespace(models=self)

    async def generate_content(self, **pedido):
        self.chamadas += 1
        self.pedido = pedido
        if self.erro:
            raise self.erro
        chamada = SimpleNamespace(name=self.nome, args=self.argumentos)
        return SimpleNamespace(function_calls=[chamada] if self.nome else None)


def responder(ia, pergunta):
    return anyio.run(Agente(cliente=ia, modelos=("a", "b")).responder, pergunta)


def perguntar(cliente, texto):
    return cliente.post("/api/chat", json={"pergunta": texto})


def mcp(cliente, metodo, parametros=None):
    retorno = cliente.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": metodo, "params": parametros or {}},
        headers={"Accept": "application/json, text/event-stream"},
    )
    assert retorno.status_code == 200, retorno.text
    return retorno.json()["result"]


def test_inicio(cliente):
    dados = cliente.get("/api/inicio").json()
    assert len(dados["produtos"]) == 6
    assert dados["ia_ligada"] is False


def test_todas_as_sugestoes_funcionam(cliente):
    for sugestao in cliente.get("/api/inicio").json()["sugestoes"]:
        corpo = perguntar(cliente, sugestao).json()
        assert corpo["ferramenta"] and corpo["escolha"] == "atalho"


def test_compra_sem_ia(cliente):
    corpo = perguntar(cliente, "Cafeteira de R$ 349,90 cabe no meu mês?").json()
    assert corpo["texto"].startswith("Cabe. Cafeteira de R$ 349,90 usa 26%")
    assert corpo["dados"]["origem"]["ate"] == "2026-11-30"


@pytest.mark.parametrize("texto", ["", "  ", "a" * 301])
def test_pergunta_invalida(cliente, texto):
    assert perguntar(cliente, texto).status_code == 422


def test_limite_por_minuto():
    relogio = [0]
    limite = Limitador(2, 10, 100, relogio=lambda: relogio[0])
    assert [bool(limite.bloqueio("a")) for _ in range(3)] == [False, False, True]
    assert limite.bloqueio("b") is None
    relogio[0] = 61
    assert limite.bloqueio("a") is None


def test_mcp_lista_ferramentas(cliente):
    nomes = {f["name"] for f in mcp(cliente, "tools/list")["tools"]}
    assert nomes == {
        "listar_contas",
        "listar_transacoes",
        "resumir_gastos",
        "simular_compra",
    }


def test_mcp_executa_ferramenta(cliente):
    retorno = mcp(
        cliente,
        "tools/call",
        {"name": "simular_compra", "arguments": {"valor": 899}},
    )
    assert json.loads(retorno["content"][0]["text"])["resultado"] == "aperta"


def test_mcp_recusa_argumento_invalido(cliente):
    retorno = mcp(
        cliente, "tools/call", {"name": "simular_compra", "arguments": {"valor": -5}}
    )
    assert retorno["isError"]


def test_ia_escolhe_ferramenta_oferecida_pelo_mcp():
    ia = IaFalsa("resumir_gastos", {"categoria": "Delivery"})
    corpo = responder(ia, "tô pedindo comida demais?")
    assert corpo["escolha"] == "ia"
    assert "R$ 720,00 com Delivery" in corpo["texto"]
    declaradas = ia.pedido["config"].tools[0].function_declarations
    assert len(declaradas) == 4


def test_ia_fora_do_ar_cai_nas_regras():
    ia = IaFalsa(erro=TimeoutError())
    corpo = responder(ia, "qual meu saldo?")
    assert (corpo["escolha"], corpo["ferramenta"]) == ("regras", "listar_contas")
    assert ia.chamadas == 2


def test_preco_inventado_pela_ia_e_recusado():
    ia = IaFalsa("simular_compra", {"valor": 1500, "descricao": "geladeira"})
    corpo = responder(ia, "uma geladeira cabe no meu mês?")
    assert corpo["ferramenta"] is None
    assert "Me diga o preço" in corpo["texto"]


def test_preco_trocado_pela_ia_e_corrigido():
    ia = IaFalsa("simular_compra", {"valor": 10, "descricao": "tv"})
    corpo = responder(ia, "a tv cabe no meu mês?")
    assert corpo["argumentos"]["valor"] == 2199


def test_pedido_de_pagamento_nao_chega_na_ia():
    ia = IaFalsa("listar_contas")
    assert "só consulto" in responder(ia, "faz um pix de 100")["texto"]
    assert ia.chamadas == 0


def test_ia_sem_ferramenta():
    assert "Não consegui ligar" in responder(IaFalsa(), "quem ganhou o jogo?")["texto"]
