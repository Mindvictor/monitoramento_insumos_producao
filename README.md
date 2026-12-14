# Monitor de Consumo de Insumos por Lote

Aplicação web full-stack desenvolvida para controlar o saldo de lotes de insumos/materiais, registrar consumos por etapa operacional, calcular percentuais de rendimento/consumo e gerar alertas automáticos de nível crítico.

---

##  Funcionalidades

- **Cadastro de Lotes:** Registro de código único do lote, nome do insumo, unidade de medida (`kg`, `L`, `un`, `m`), quantidade inicial e percentual mínimo para alerta.
- **Baixa de Consumo por Etapa:** Registro de consumo vinculado ao lote com validação de saldo no back-end (impede retiradas maiores que o saldo disponível ou valores inválidos).
- **Cálculo Automático de Métricas:** Atualização em tempo real do total consumido, saldo atual, percentual consumido e percentual restante.
- **Sistema de Alertas:** Classificação automática do status de cada lote (`NORMAL`, `ALERTA` e `ESGOTADO`) conforme o limite configurado.
- **Filtros e Rastreabilidade:** Busca por código do lote ou insumo, filtro rápido para lotes em alerta e histórico detalhado de movimentações por lote, etapa e operador.

---

## 🛠️ Tecnologias Utilizadas

- **Back-end:** Python 3, Flask
- **Banco de Dados:** SQLite3 (com integridade referencial via `FOREIGN KEY`)
- **Front-end:** HTML5, CSS3, JavaScript (Fetch API)

---

##  Estrutura do Projeto


Monitor_consumos/
├── backend/
│   ├── app.py          # Rotas da API REST e servidor Flask
│   └── database.py     # Modelagem SQLite, regras de negócio e cálculos
├── frontend/
│   ├── index.html      # Interface principal e formulários
│   ├── style.css       # Estilização moderna e responsiva
│   └── app.js          # Integração com a API e atualização dinâmica da DOM
├── .gitignore
├── requirements.txt
└── README.md 


# COMO EXECUTAR LOCALMENTE

git clone [https://github.com/mindvictor/monitor-consumo-lotes.git](https://github.com/mindvictor/monitor-consumo-lotes.git)
cd monitor-consumo-lotes

Instale as dependências:

pip install -r requirements.txt

Inicie o servidor Flask:

python backend/app.py

Acesse no navegador:

[http://127.0.0.1:5000](http://127.0.0.1:5000)
