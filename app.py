from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from database import (
    criar_lote,
    init_db,
    listar_consumos,
    listar_lotes,
    registrar_consumo,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
init_db()


@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/lotes", methods=["GET"])
def get_lotes():
    busca = request.args.get("busca", "")
    apenas_alerta = request.args.get("alerta", "0") == "1"
    lotes = listar_lotes(busca=busca, apenas_alerta=apenas_alerta)

    total_lotes = len(lotes)
    em_alerta = sum(1 for l in lotes if l["status"] in ("ALERTA", "ESGOTADO"))

    return jsonify({
        "ok": True,
        "resumo": {
            "total_lotes": total_lotes,
            "em_alerta": em_alerta,
        },
        "lotes": lotes,
    }), 200


@app.route("/api/lotes", methods=["POST"])
def post_lote():
    data = request.get_json(silent=True) or {}
    try:
        qtd_inicial = float(data.get("qtd_inicial", 0))
        alerta_pct = float(data.get("alerta_pct", 20))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "mensagem": "Quantidade inicial e alerta devem ser numéricos."}), 400

    sucesso, mensagem = criar_lote(
        codigo_lote=str(data.get("codigo_lote", "")),
        insumo=str(data.get("insumo", "")),
        unidade=str(data.get("unidade", "")),
        qtd_inicial=qtd_inicial,
        alerta_pct=alerta_pct,
    )

    if not sucesso:
        return jsonify({"ok": False, "mensagem": mensagem}), 400

    return jsonify({"ok": True, "mensagem": mensagem}), 201


@app.route("/api/consumos", methods=["GET"])
def get_consumos():
    lote_id_raw = request.args.get("lote_id", "").strip()
    lote_id = int(lote_id_raw) if lote_id_raw.isdigit() else None
    consumos = listar_consumos(lote_id=lote_id)
    return jsonify({"ok": True, "consumos": consumos}), 200


@app.route("/api/consumos", methods=["POST"])
def post_consumo():
    data = request.get_json(silent=True) or {}
    try:
        lote_id = int(data.get("lote_id", 0))
        quantidade = float(data.get("quantidade", 0))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "mensagem": "Lote e quantidade inválidos."}), 400

    sucesso, mensagem = registrar_consumo(
        lote_id=lote_id,
        etapa=str(data.get("etapa", "")),
        quantidade=quantidade,
        operador=str(data.get("operador", "")),
        observacao=str(data.get("observacao", "")),
    )

    if not sucesso:
        return jsonify({"ok": False, "mensagem": mensagem}), 400

    return jsonify({"ok": True, "mensagem": mensagem}), 201


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)