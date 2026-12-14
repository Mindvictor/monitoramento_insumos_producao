import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).with_name("insumos.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_lote TEXT NOT NULL UNIQUE,
                insumo TEXT NOT NULL,
                unidade TEXT NOT NULL,
                qtd_inicial REAL NOT NULL,
                saldo_atual REAL NOT NULL,
                alerta_pct REAL NOT NULL DEFAULT 20.0,
                criado_em TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS consumos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lote_id INTEGER NOT NULL,
                etapa TEXT NOT NULL,
                quantidade REAL NOT NULL,
                operador TEXT NOT NULL,
                observacao TEXT DEFAULT '',
                registrado_em TEXT NOT NULL,
                FOREIGN KEY (lote_id) REFERENCES lotes(id) ON DELETE CASCADE
            )
        """)

        existente = conn.execute("SELECT COUNT(*) AS total FROM lotes").fetchone()["total"]
        if existente == 0:
            agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            lotes_iniciais = [
                ("LT-2026-01", "Resina Base Acrílica", "kg", 500.0, 340.0, 25.0, agora),
                ("LT-2026-02", "Solvente Industrial", "L", 200.0, 32.0, 20.0, agora),
                ("LT-2026-03", "Pigmento Branco TiO2", "kg", 150.0, 150.0, 15.0, agora),
            ]
            conn.executemany("""
                INSERT INTO lotes (codigo_lote, insumo, unidade, qtd_inicial, saldo_atual, alerta_pct, criado_em)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, lotes_iniciais)

            consumos_iniciais = [
                (1, "Mistura", 100.0, "Victor M.", "Lote piloto turno B", agora),
                (1, "Ajuste Viscosidade", 60.0, "Victor M.", "Correção padrão", agora),
                (2, "Limpeza Linha", 168.0, "Fábio A.", "Consumo elevado na lavagem", agora),
            ]
            conn.executemany("""
                INSERT INTO consumos (lote_id, etapa, quantidade, operador, observacao, registrado_em)
                VALUES (?, ?, ?, ?, ?, ?)
            """, consumos_iniciais)

        conn.commit()


def formatar_lote(row: sqlite3.Row) -> dict:
    item = dict(row)
    qtd_ini = float(item["qtd_inicial"])
    saldo = float(item["saldo_atual"])
    alerta_pct = float(item["alerta_pct"])

    consumido = round(max(0.0, qtd_ini - saldo), 3)
    pct_consumido = round((consumido / qtd_ini) * 100, 1) if qtd_ini > 0 else 0.0
    pct_restante = round((saldo / qtd_ini) * 100, 1) if qtd_ini > 0 else 0.0

    if saldo <= 0:
        status = "ESGOTADO"
    elif pct_restante <= alerta_pct:
        status = "ALERTA"
    else:
        status = "NORMAL"

    item["consumido_total"] = consumido
    item["pct_consumido"] = pct_consumido
    item["pct_restante"] = pct_restante
    item["status"] = status
    return item


def listar_lotes(busca: str = "", apenas_alerta: bool = False):
    query = """
        SELECT
            l.*,
            COUNT(c.id) AS total_movimentos
        FROM lotes l
        LEFT JOIN consumos c ON c.lote_id = l.id
        WHERE 1 = 1
    """
    params = []

    if busca.strip():
        termo = f"%{busca.strip()}%"
        query += " AND (l.codigo_lote LIKE ? OR l.insumo LIKE ?)"
        params.extend([termo, termo])

    query += " GROUP BY l.id ORDER BY l.id DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        lotes = [formatar_lote(r) for r in rows]

    if apenas_alerta:
        lotes = [l for l in lotes if l["status"] in ("ALERTA", "ESGOTADO")]

    return lotes


def criar_lote(codigo_lote: str, insumo: str, unidade: str, qtd_inicial: float, alerta_pct: float):
    codigo = codigo_lote.strip().upper()
    insumo_limpo = insumo.strip()
    unidade_limpa = unidade.strip()

    if not codigo or not insumo_limpo or not unidade_limpa:
        return False, "Preencha código do lote, insumo e unidade."

    if qtd_inicial <= 0:
        return False, "A quantidade inicial deve ser maior que zero."

    if alerta_pct < 0 or alerta_pct > 100:
        return False, "O percentual de alerta deve ficar entre 0% e 100%."

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO lotes (codigo_lote, insumo, unidade, qtd_inicial, saldo_atual, alerta_pct, criado_em)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (codigo, insumo_limpo, unidade_limpa, qtd_inicial, qtd_inicial, alerta_pct, agora))
            conn.commit()
    except sqlite3.IntegrityError:
        return False, f"Já existe um lote cadastrado com o código {codigo}."

    return True, f"Lote {codigo} cadastrado com sucesso."


def registrar_consumo(lote_id: int, etapa: str, quantidade: float, operador: str, observacao: str = ""):
    etapa_limpa = etapa.strip()
    operador_limpo = operador.strip()
    obs_limpa = observacao.strip()

    if not etapa_limpa or not operador_limpo:
        return False, "Informe a etapa/processo e o nome do operador."

    if quantidade <= 0:
        return False, "A quantidade consumida deve ser maior que zero."

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        lote = conn.execute(
            "SELECT id, codigo_lote, unidade, saldo_atual FROM lotes WHERE id = ?",
            (lote_id,)
        ).fetchone()

        if not lote:
            return False, "Lote não encontrado."

        saldo_atual = float(lote["saldo_atual"])
        if quantidade > saldo_atual:
            return (
                False,
                f"Saldo insuficiente no lote {lote['codigo_lote']} (disponível: {saldo_atual} {lote['unidade']}).",
            )

        novo_saldo = round(saldo_atual - quantidade, 3)

        conn.execute("""
            INSERT INTO consumos (lote_id, etapa, quantidade, operador, observacao, registrado_em)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (lote_id, etapa_limpa, quantidade, operador_limpo, obs_limpa, agora))

        conn.execute(
            "UPDATE lotes SET saldo_atual = ? WHERE id = ?",
            (novo_saldo, lote_id)
        )
        conn.commit()

    return True, f"Consumo de {quantidade} {lote['unidade']} registrado no lote {lote['codigo_lote']}."


def listar_consumos(lote_id: int | None = None):
    query = """
        SELECT
            c.id,
            c.lote_id,
            l.codigo_lote,
            l.insumo,
            l.unidade,
            c.etapa,
            c.quantidade,
            c.operador,
            c.observacao,
            c.registrado_em
        FROM consumos c
        INNER JOIN lotes l ON l.id = c.lote_id
    """
    params = []
    if lote_id is not None:
        query += " WHERE c.lote_id = ?"
        params.append(lote_id)

    query += " ORDER BY c.id DESC LIMIT 50"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]