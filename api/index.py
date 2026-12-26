import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from src.agente import ATALHOS, Agente
from src.config import GLOBAL_POR_DIA, MAX_CARACTERES, POR_DIA, POR_MINUTO
from src.dados import carregar_cliente, carregar_produtos
from src.limite import Limitador
from src.servidor_mcp import servidor

RAIZ = Path(__file__).resolve().parent.parent
log = logging.getLogger("api")
limitador = Limitador(POR_MINUTO, POR_DIA, GLOBAL_POR_DIA)
agente = Agente(chave=os.environ.get("GEMINI_API_KEY"))
aplicacao_mcp = servidor.streamable_http_app()


@asynccontextmanager
async def ciclo_de_vida(_):
    async with servidor.session_manager.run():
        yield


app = FastAPI(
    title="Cabe no Mês",
    lifespan=ciclo_de_vida,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)


class Pergunta(BaseModel):
    pergunta: str = Field(max_length=MAX_CARACTERES)

    @field_validator("pergunta")
    @classmethod
    def sem_vazio(cls, valor):
        valor = " ".join(valor.split())
        if len(valor) < 2:
            raise ValueError("pergunta vazia")
        return valor


def visitante(request):
    encaminhado = request.headers.get("x-forwarded-for", "")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else "desconhecido"


@app.middleware("http")
async def limitar(request: Request, seguir):
    if request.method == "POST" and request.url.path in ("/api/chat", "/mcp"):
        motivo = limitador.bloqueio(visitante(request))
        if motivo:
            return JSONResponse(
                {"detail": motivo}, status_code=429, headers={"Retry-After": "60"}
            )
    return await seguir(request)


@app.get("/api/inicio")
def inicio():
    return {
        "produtos": [
            {"id": p["id"], "nome": p["nome"], "preco": float(p["preco"])}
            for p in carregar_produtos()
        ],
        "sugestoes": list(ATALHOS),
        "data_referencia": carregar_cliente()["data_referencia"].isoformat(),
        "ia_ligada": agente.usa_ia,
    }


@app.post("/api/chat")
async def chat(corpo: Pergunta):
    comeco = time.perf_counter()
    try:
        resposta = await agente.responder(corpo.pergunta)
    except Exception as erro:
        log.exception("falha ao responder")
        raise HTTPException(500, "Não consegui responder agora.") from erro
    return {**resposta, "segundos": round(time.perf_counter() - comeco, 2)}


app.router.routes.extend(aplicacao_mcp.routes)

if not os.environ.get("VERCEL"):
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=RAIZ / "public", html=True), name="public")
