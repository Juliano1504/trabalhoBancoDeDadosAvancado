"""Popula o banco com chamados de exemplo: python seed.py"""
import random
from datetime import datetime, timedelta, timezone
from db import get_collection, CAMPOS_CATEGORIA, TECNICOS

random.seed(42)
col = get_collection()
col.delete_many({})

MODELOS = {
    "rede": [("Sem acesso à rede no setor", "Computadores não obtêm IP via DHCP."),
             ("Wi-Fi lento na sala de reunião", "Conexão instável e com muita latência."),
             ("VPN não conecta", "Erro de autenticação ao conectar na VPN.")],
    "hardware": [("Impressora não imprime", "Fila de impressão travada."),
                 ("Monitor sem imagem", "Monitor liga mas não exibe sinal."),
                 ("Computador não liga", "Sem sinal de energia ao apertar o botão.")],
    "software": [("Erro ao abrir o sistema ERP", "Mensagem de erro 500 ao fazer login."),
                 ("Instalação do Office", "Solicitação de instalação do pacote Office."),
                 ("Antivírus desatualizado", "Base de vírus sem atualizar há dias.")],
}
EXTRAS = {
    "switch": lambda: f"SW-{random.randint(1, 9):02d}",
    "vlan": lambda: random.choice([10, 20, 30, 40]),
    "patrimonio": lambda: f"PAT-{random.randint(1000, 9999)}",
    "equipamento": lambda: random.choice(["Notebook", "Desktop", "Impressora", "Monitor"]),
    "sistema": lambda: random.choice(["ERP", "Office", "Antivírus", "CRM"]),
    "versao": lambda: f"{random.randint(1, 5)}.{random.randint(0, 9)}",
}
SOLICITANTES = [("Maria Souza", "Financeiro"), ("João Lima", "RH"),
                ("Paula Dias", "Vendas"), ("Rafael Costa", "Logística")]

agora = datetime.now(timezone.utc)
docs = []
for _ in range(60):
    cat = random.choice(list(MODELOS))
    titulo, desc = random.choice(MODELOS[cat])
    criado = agora - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23))
    status = random.choices(["aberto", "em_atendimento", "fechado"], [2, 2, 6])[0]
    tecnico = random.choice(TECNICOS)
    nome, setor = random.choice(SOLICITANTES)

    historico = [{"status": "aberto", "data": criado}]
    comentarios = []
    fechado_em = None
    if status in ("em_atendimento", "fechado"):
        t1 = criado + timedelta(minutes=random.randint(5, 90))
        historico.append({"status": "em_atendimento", "data": t1})
        comentarios.append({"autor": tecnico, "texto": "Analisando o problema.", "data": t1})
    if status == "fechado":
        fechado_em = criado + timedelta(hours=random.randint(1, 72))
        historico.append({"status": "fechado", "data": fechado_em})
        comentarios.append({"autor": tecnico, "texto": "Problema resolvido.", "data": fechado_em})

    docs.append({
        "titulo": titulo, "descricao": desc, "categoria": cat,
        "prioridade": random.choice(["baixa", "media", "alta"]),
        "status": status, "tecnico": tecnico,
        "solicitante": {"nome": nome, "setor": setor},
        "campos_categoria": {c: EXTRAS[c]() for c in CAMPOS_CATEGORIA[cat]},
        "comentarios": comentarios, "historico_status": historico,
        "criado_em": criado, "fechado_em": fechado_em,
    })

col.insert_many(docs)
print(f"{len(docs)} chamados inseridos.")
