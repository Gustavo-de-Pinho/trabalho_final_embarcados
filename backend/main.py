import os
import sqlite3
from contextlib import asynccontextmanager, closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


CAMINHO_BANCO = Path(
    os.environ.get("ALARME_DB_PATH", Path(__file__).with_name("alarme.sqlite3"))
)
ORIGENS_WEB = os.environ.get(
    "ALARME_WEB_ORIGINS", "http://localhost:8081,http://127.0.0.1:8081"
)
ValorSensor = Annotated[int, Field(strict=True, ge=0, le=1023)]


class Controle(BaseModel):
    limite: ValorSensor


class NovaLeitura(BaseModel):
    luminosidade: ValorSensor


class Leitura(NovaLeitura):
    id: int
    limite: ValorSensor
    alarmeAtivo: bool
    data: datetime


def conectar_banco():
    conexao = sqlite3.connect(CAMINHO_BANCO, timeout=10)
    conexao.row_factory = sqlite3.Row
    return closing(conexao)


@asynccontextmanager
async def lifespan(app: FastAPI):
    with conectar_banco() as banco:
        banco.executescript("""
            CREATE TABLE IF NOT EXISTS controle (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                limite INTEGER NOT NULL CHECK (limite BETWEEN 0 AND 1023)
            );

            INSERT OR IGNORE INTO controle (id, limite) VALUES (1, 400);

            CREATE TABLE IF NOT EXISTS leituras (
                id INTEGER PRIMARY KEY,
                luminosidade INTEGER NOT NULL CHECK (luminosidade BETWEEN 0 AND 1023),
                limite INTEGER NOT NULL CHECK (limite BETWEEN 0 AND 1023),
                alarme_ativo INTEGER NOT NULL CHECK (alarme_ativo IN (0, 1)),
                data TEXT NOT NULL
            );
        """)
    yield


app = FastAPI(title="Alarme de Luminosidade", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origem.strip() for origem in ORIGENS_WEB.split(",") if origem.strip()],
    allow_methods=["GET", "PUT", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/controle", response_model=Controle)
def consultar_limite():
    with conectar_banco() as banco:
        controle = banco.execute("SELECT limite FROM controle WHERE id = 1").fetchone()
    return dict(controle)


@app.put("/controle")
def atualizar_limite(controle: Controle) -> Controle:
    with conectar_banco() as banco, banco:
        banco.execute("UPDATE controle SET limite = ? WHERE id = 1", (controle.limite,))
    return controle


@app.post("/logging", response_model=Leitura, status_code=status.HTTP_201_CREATED)
def registrar_leitura(leitura: NovaLeitura):
    with conectar_banco() as banco, banco:
        registro = banco.execute(
            """
            INSERT INTO leituras (luminosidade, limite, alarme_ativo, data)
            SELECT :luminosidade, limite, :luminosidade < limite, :data
            FROM controle WHERE id = 1
            RETURNING id, luminosidade, limite, alarme_ativo AS alarmeAtivo, data
            """,
            {"luminosidade": leitura.luminosidade, "data": datetime.now(UTC).isoformat()},
        ).fetchall()
    return dict(registro[0])


@app.get("/logging", response_model=list[Leitura])
def consultar_leituras(quantidade: Annotated[int, Query(ge=1, le=1000)] = 100):
    with conectar_banco() as banco:
        leituras = banco.execute(
            """
            SELECT id, luminosidade, limite, alarme_ativo AS alarmeAtivo, data
            FROM leituras ORDER BY id DESC LIMIT ?
            """,
            (quantidade,),
        ).fetchall()
    return [dict(leitura) for leitura in leituras]
