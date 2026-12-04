"""Help Desk com MongoDB + Streamlit. Execução: python -m streamlit run app.py"""
from datetime import datetime, timezone

import streamlit as st
from bson import ObjectId

from db import (CAMPOS_CATEGORIA, CATEGORIAS, PRIORIDADES, STATUS, TECNICOS,
                get_collection)


@st.cache_resource
def col():
    return get_collection()


def agora():
    return datetime.now(timezone.utc)


try:
    chamados = col()
    chamados.estimated_document_count()
except Exception:
    st.error("Não foi possível conectar ao MongoDB. Verifique a variável MONGO_URI.")
    st.stop()

pagina = st.sidebar.radio("Menu", ["Chamados", "Novo chamado"])


# ---------------------------------------------------------------- LISTAGEM
if pagina == "Chamados":
    st.title("Chamados")

    status = st.selectbox("Status", ["todos"] + STATUS)
    prioridade = st.selectbox("Prioridade", ["todas"] + PRIORIDADES)
    categoria = st.selectbox("Categoria", ["todas"] + CATEGORIAS)
    tecnico = st.selectbox("Técnico", ["todos"] + TECNICOS)
    busca = st.text_input("Busca (título e descrição)")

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
    st.write(f"{len(docs)} chamado(s) encontrado(s)")

    if docs:
        st.dataframe([{
            "título": d["titulo"], "categoria": d["categoria"],
            "prioridade": d["prioridade"], "status": d["status"],
            "técnico": d["tecnico"], "criado em": d["criado_em"],
        } for d in docs])

        opcoes = {str(d["_id"]): f"{d['titulo']} [{d['status']}]" for d in docs}
        sel = st.selectbox("Abrir chamado", list(opcoes), format_func=opcoes.get)
        d = chamados.find_one({"_id": ObjectId(sel)})

        st.subheader(d["titulo"])
        st.write(d["descricao"])
        st.write(f"Solicitante: {d['solicitante']['nome']} ({d['solicitante']['setor']})")
        st.write("Campos da categoria:", d.get("campos_categoria", {}))

        st.write("Histórico de status:")
        for h in d["historico_status"]:
            st.write(f"- {h['status']} em {h['data']:%d/%m/%Y %H:%M}")

        st.write("Comentários:")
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
        if st.button("Salvar status") and novo != d["status"]:
            chamados.update_one({"_id": d["_id"]}, {
                "$set": {"status": novo,
                         "fechado_em": agora() if novo == "fechado" else None},
                "$push": {"historico_status": {"status": novo, "data": agora()}}})
            st.rerun()

        if st.button("Excluir chamado"):
            chamados.delete_one({"_id": d["_id"]})
            st.rerun()


# ---------------------------------------------------------------- NOVO
else:
    st.title("Novo chamado")
    cat = st.selectbox("Categoria", CATEGORIAS)  # fora do form para atualizar os campos extras

    with st.form("novo", clear_on_submit=True):
        titulo = st.text_input("Título")
        descricao = st.text_area("Descrição")
        prioridade = st.selectbox("Prioridade", PRIORIDADES)
        tecnico = st.selectbox("Técnico", TECNICOS)
        nome = st.text_input("Solicitante")
        setor = st.text_input("Setor")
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