"""Help Desk com MongoDB + Streamlit. Execução: streamlit run app.py"""
from datetime import datetime, timezone

import pandas as pd
import streamlit as st
from bson import ObjectId

from db import (CAMPOS_CATEGORIA, CATEGORIAS, PRIORIDADES, STATUS, TECNICOS,
                get_collection)

st.set_page_config(page_title="Help Desk - MongoDB", layout="wide")


@st.cache_resource
def col():
    return get_collection()


def agora():
    return datetime.now(timezone.utc)


try:
    chamados = col()
    chamados.estimated_document_count()
except Exception:
    st.error("Não foi possível conectar ao MongoDB. Rode: docker compose up -d")
    st.stop()

pagina = st.sidebar.radio("Menu", ["Dashboard", "Chamados", "Novo chamado"])


# ---------------------------------------------------------------- DASHBOARD
if pagina == "Dashboard":
    st.title("Dashboard")

    p_status = [{"$group": {"_id": "$status", "total": {"$sum": 1}}},
                {"$sort": {"total": -1}}]
    p_tempo = [
        {"$match": {"status": "fechado", "fechado_em": {"$ne": None}}},
        {"$project": {"categoria": 1, "horas": {"$divide": [
            {"$subtract": ["$fechado_em", "$criado_em"]}, 3600000]}}},
        {"$group": {"_id": "$categoria", "horas_medias": {"$avg": "$horas"}}},
        {"$sort": {"horas_medias": -1}},
    ]
    p_tecnico = [{"$group": {"_id": "$tecnico", "chamados": {"$sum": 1}}},
                 {"$sort": {"chamados": -1}}]

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Chamados por status")
        df = pd.DataFrame(chamados.aggregate(p_status))
        if not df.empty:
            st.bar_chart(df.set_index("_id")["total"])
    with c2:
        st.subheader("Tempo médio de resolução (h)")
        df = pd.DataFrame(chamados.aggregate(p_tempo))
        if not df.empty:
            st.bar_chart(df.set_index("_id")["horas_medias"])
    with c3:
        st.subheader("Ranking por técnico")
        df = pd.DataFrame(chamados.aggregate(p_tecnico))
        if not df.empty:
            st.bar_chart(df.set_index("_id")["chamados"])

    with st.expander("Ver pipelines de agregação usadas (para a apresentação)"):
        st.code(f"Por status:\n{p_status}\n\nTempo médio:\n{p_tempo}\n\nPor técnico:\n{p_tecnico}")


# ---------------------------------------------------------------- LISTAGEM
elif pagina == "Chamados":
    st.title("Chamados")

    f1, f2, f3, f4 = st.columns(4)
    status = f1.selectbox("Status", ["todos"] + STATUS)
    prioridade = f2.selectbox("Prioridade", ["todas"] + PRIORIDADES)
    categoria = f3.selectbox("Categoria", ["todas"] + CATEGORIAS)
    tecnico = f4.selectbox("Técnico", ["todos"] + TECNICOS)
    busca = st.text_input("Busca textual (título e descrição)")

    filtro = {}
    if status != "todos":
        filtro["status"] = status
    if prioridade != "todas":
        filtro["prioridade"] = prioridade
    if categoria != "todas":
        filtro["categoria"] = categoria
    if tecnico != "todos":
        filtro["tecnico"] = tecnico
    if busca:
        filtro["$text"] = {"$search": busca}

    docs = list(chamados.find(filtro).sort("criado_em", -1).limit(200))
    st.caption(f"{len(docs)} chamado(s) encontrado(s)")
    st.code(str(filtro), language="python")  # mostra a query usada

    if docs:
        tabela = pd.DataFrame([{
            "título": d["titulo"], "categoria": d["categoria"],
            "prioridade": d["prioridade"], "status": d["status"],
            "técnico": d["tecnico"], "criado em": d["criado_em"],
        } for d in docs])
        st.dataframe(tabela, use_container_width=True)

        st.divider()
        opcoes = {str(d["_id"]): f"{d['titulo']} [{d['status']}]" for d in docs}
        sel = st.selectbox("Abrir chamado", list(opcoes), format_func=opcoes.get)
        d = chamados.find_one({"_id": ObjectId(sel)})

        a, b = st.columns(2)
        with a:
            st.subheader(d["titulo"])
            st.write(d["descricao"])
            st.write(f"**Solicitante:** {d['solicitante']['nome']} ({d['solicitante']['setor']})")
            st.write("**Campos da categoria:**", d.get("campos_categoria", {}))
            st.write("**Histórico de status:**")
            for h in d["historico_status"]:
                st.write(f"- {h['status']} em {h['data']:%d/%m/%Y %H:%M}")
        with b:
            st.write("**Comentários:**")
            for c in d["comentarios"]:
                st.write(f"- {c['autor']} ({c['data']:%d/%m %H:%M}): {c['texto']}")

            with st.form("comentar", clear_on_submit=True):
                autor = st.selectbox("Autor", TECNICOS)
                texto = st.text_input("Novo comentário")
                if st.form_submit_button("Comentar") and texto:
                    chamados.update_one({"_id": d["_id"]}, {"$push": {
                        "comentarios": {"autor": autor, "texto": texto, "data": agora()}}})
                    st.rerun()

            novo = st.selectbox("Alterar status", STATUS, index=STATUS.index(d["status"]))
            x, y = st.columns(2)
            if x.button("Salvar status") and novo != d["status"]:
                chamados.update_one({"_id": d["_id"]}, {
                    "$set": {"status": novo,
                             "fechado_em": agora() if novo == "fechado" else None},
                    "$push": {"historico_status": {"status": novo, "data": agora()}}})
                st.rerun()
            if y.button("Excluir chamado"):
                chamados.delete_one({"_id": d["_id"]})
                st.rerun()


# ---------------------------------------------------------------- NOVO
else:
    st.title("Novo chamado")
    cat = st.selectbox("Categoria", CATEGORIAS)  # fora do form para atualizar os campos extras

    with st.form("novo", clear_on_submit=True):
        titulo = st.text_input("Título")
        descricao = st.text_area("Descrição")
        c1, c2, c3 = st.columns(3)
        prioridade = c1.selectbox("Prioridade", PRIORIDADES)
        tecnico = c2.selectbox("Técnico", TECNICOS)
        nome = c3.text_input("Solicitante")
        setor = st.text_input("Setor")
        st.write(f"Campos específicos de **{cat}**:")
        extras = {campo: st.text_input(campo) for campo in CAMPOS_CATEGORIA[cat]}

        if st.form_submit_button("Abrir chamado"):
            if not titulo or not nome:
                st.warning("Preencha título e solicitante.")
            else:
                t = agora()
                chamados.insert_one({
                    "titulo": titulo, "descricao": descricao, "categoria": cat,
                    "prioridade": prioridade, "status": "aberto", "tecnico": tecnico,
                    "solicitante": {"nome": nome, "setor": setor},
                    "campos_categoria": extras, "comentarios": [],
                    "historico_status": [{"status": "aberto", "data": t}],
                    "criado_em": t, "fechado_em": None})
                st.success("Chamado criado!")
