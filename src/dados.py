import json
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "data"


def _ler(nome):
    texto = (PASTA / nome).read_text(encoding="utf-8")
    return json.loads(texto, parse_float=Decimal, parse_int=Decimal)


@lru_cache
def carregar_cliente():
    cliente = _ler("cliente.json")
    cliente["data_referencia"] = date.fromisoformat(cliente["data_referencia"])
    for transacao in cliente["transacoes"]:
        transacao["data"] = date.fromisoformat(transacao["data"])
    return cliente


@lru_cache
def carregar_produtos():
    return _ler("produtos.json")
