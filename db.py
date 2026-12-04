
"""Conexão com o MongoDB e criação dos índices."""
import os
from pymongo import MongoClient

# Conexão com MongoDB Atlas
MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    raise ValueError(
        "MONGO_URI não configurada! "
        "Configure a variável nos Secrets do GitHub Codespaces."
    )

STATUS = ["aberto", "em_atendimento", "fechado"]
PRIORIDADES = ["baixa", "media", "alta"]
CATEGORIAS = ["rede", "hardware", "software"]
TECNICOS = ["Juliano", "Ana", "Carlos"]

# Campos específicos de cada categoria
CAMPOS_CATEGORIA = {
    "rede": ["switch", "vlan"],
    "hardware": ["patrimonio", "equipamento"],
    "software": ["sistema", "versao"],
}


def get_collection():
    client = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=10000
    )

    # Verifica a conexão
    client.admin.command("ping")

    col = client["helpdesk"]["chamados"]

    # Índice de texto
    col.create_index(
        [("titulo", "text"), ("descricao", "text")],
        default_language="portuguese",
        name="idx_texto"
    )

    # Índices para filtros
    col.create_index(
        [("status", 1), ("prioridade", 1)],
        name="idx_status_prioridade"
    )

    col.create_index([("categoria", 1)], name="idx_categoria")
    col.create_index([("tecnico", 1)], name="idx_tecnico")

    return col
