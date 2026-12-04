# Help Desk com MongoDB (Python + Streamlit)

## Como rodar
```bash
docker compose up -d          # sobe o MongoDB
pip install -r requirements.txt
python seed.py                # cria 60 chamados de exemplo
streamlit run app.py          # abre em http://localhost:8501
```
Sem Docker: use MongoDB Atlas (gratuito) e defina a variável `MONGO_URI`.

1. Cenário e por que NoSQL documental
2. Modelagem: um chamado = um documento (comentários e histórico embutidos, campos por categoria)
3. Demo CRUD: criar chamado, comentar, mudar status, excluir
4. Filtros e busca textual; mostrar a query exibida na tela e os índices (db.py)
5. Dashboard e Aggregation Framework (expander com as pipelines)
6. Comparação com relacional e conclusão
