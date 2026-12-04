"""Conexão com o MongoDB e criação dos índices."""
import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

STATUS = ["aberto", "em_atendimento", "fechado"]
PRIORIDADES = ["baixa", "media", "alta"]
CATEGORIAS = ["rede", "hardware", "software"]
TECNICOS = ["Juliano", "Ana", "Carlos"]

# Campos específicos de cada categoria (esquema flexível do MongoDB)
CAMPOS_CATEGORIA = {
    "rede": ["switch", "vlan"],
    "hardware": ["patrimonio", "equipamento"],
    "software": ["sistema", "versao"],
}


def get_collection():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    col = client["helpdesk"]["chamados"]
    # Índice de texto (busca em título e descrição)
    col.create_index([("titulo", "text"), ("descricao", "text")],
                     default_language="portuguese", name="idx_texto")
    # Índice composto para os filtros mais comuns
    col.create_index([("status", 1), ("prioridade", 1)], name="idx_status_prioridade")
    col.create_index([("categoria", 1)], name="idx_categoria")
    col.create_index([("tecnico", 1)], name="idx_tecnico")
    return col
