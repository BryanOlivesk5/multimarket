"""Acesso ao SQLite e regras de estoque do caixa."""
import sqlite3  # Biblioteca padrão para bancos SQLite.
from contextlib import contextmanager  # Garante o fechamento da conexão.
from pathlib import Path  # Trabalha com caminhos de arquivos.
from uuid import uuid4  # Cria uma referência única para cada pedido.

BASE = Path(__file__).resolve().parent


def registrar_atendimento(caminho, motivo):
    """Grava uma solicitação e devolve seu número de protocolo."""
    with conectar(caminho) as conexao:
        cursor = conexao.execute("INSERT INTO atendimentos (motivo) VALUES (?)", (motivo,))
        return f"MM-{cursor.lastrowid:06d}"

# O cupom de exemplo vale sobre o subtotal após as promoções.
CUPONS = {"MULTI10": 10}
PROMOCOES_INICIAIS = [
    (3, 10, "Oferta da semana"),
    (4, 10, "Oferta da semana"),
    (8, 15, "Oferta da semana"),
]


def desconto_percentual(valor, percentual):
    """Arredonda o desconto para o centavo mais próximo."""
    return (valor * percentual + 50) // 100

# Dados iniciais para a demonstração. O preço está em centavos.
PRODUTOS = [
    (1, "7891000000011", "Arroz branco", "Mercearia", 2490, 35, "arroz.jpg"),
    (2, "7891000000028", "Leite integral", "Laticínios", 649, 48, "leite.jpg"),
    (3, "7891000000035", "Banana", "Hortifruti", 799, 30, "banana.jpg"),
    (4, "7891000000042", "Café torrado", "Mercearia", 1890, 24, "cafe.jpg"),
    (5, "7891000000059", "Pão de forma", "Padaria", 990, 20, "pao.jpg"),
    (6, "7891000000066", "Ovos caipiras", "Frescos", 1290, 18, "ovos.jpg"),
    (7, "7891000000073", "Maçã fresca", "Hortifruti", 890, 25, "maca.jpg"),
    (8, "7891000000080", "Macarrão", "Mercearia", 749, 32, "macarrao.jpg"),
    (9, "7891000000097", "Laranja", "Hortifruti", 699, 40, "laranja.jpg"),
    (10, "7891000000103", "Tomate", "Hortifruti", 899, 28, "tomate.jpg"),
    (11, "7891000000110", "Batata", "Hortifruti", 649, 36, "batata.jpg"),
    (12, "7891000000127", "Cenoura", "Hortifruti", 599, 31, "cenoura.jpg"),
]

# Informações exibidas nos cartões do catálogo.
DETALHES = {
    1: ("Arroz branco tipo 1 para o dia a dia.", "Pacote de 1 kg"),
    2: ("Leite UHT integral para consumo e receitas.", "Caixa de 1 L"),
    3: ("Fruta fresca para lanches e vitaminas.", "Por kg"),
    4: ("Café torrado para preparo de bebidas.", "Pacote de 500 g"),
    5: ("Pão fatiado para sanduíches e torradas.", "Pacote de 450 g"),
    6: ("Ovos frescos para uso culinário.", "Bandeja com 12"),
    7: ("Maçã fresca, crocante e levemente doce.", "Por kg"),
    8: ("Massa seca tipo penne.", "Pacote de 500 g"),
    9: ("Laranja fresca para sucos e consumo.", "Por kg"),
    10: ("Tomate fresco para saladas e molhos.", "Por kg"),
    11: ("Batata para assar, cozinhar ou fritar.", "Por kg"),
    12: ("Cenoura fresca para saladas e pratos quentes.", "Por kg"),
}


@contextmanager
def conectar(caminho):
    """Abre uma conexão que devolve linhas com nomes de colunas."""
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    try:
        with conexao:
            yield conexao
    finally:
        conexao.close()


def iniciar(caminho):
    """Cria o banco e insere os exemplos sem duplicá-los."""
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    with conectar(caminho) as conexao:
        tabela_promocoes_existia = conexao.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'promocoes'"
        ).fetchone()
        conexao.executescript((BASE / "schema.sql").read_text(encoding="utf-8"))
        # Acrescenta os campos em bancos criados pela versão anterior.
        colunas = {linha["name"] for linha in conexao.execute("PRAGMA table_info(produtos)")}
        if "descricao" not in colunas:
            conexao.execute("ALTER TABLE produtos ADD COLUMN descricao TEXT NOT NULL DEFAULT ''")
        if "unidade" not in colunas:
            conexao.execute("ALTER TABLE produtos ADD COLUMN unidade TEXT NOT NULL DEFAULT ''")
        # Pedidos antigos eram todos pagos por Pix.
        colunas_pedidos = {linha["name"] for linha in conexao.execute("PRAGMA table_info(pedidos)")}
        if "forma_pagamento" not in colunas_pedidos:
            conexao.execute("ALTER TABLE pedidos ADD COLUMN forma_pagamento TEXT NOT NULL DEFAULT 'pix'")
        # Preserva o total dos pedidos criados antes dos descontos.
        for nome, definicao in [
            ("subtotal", "INTEGER NOT NULL DEFAULT 0"),
            ("desconto_promocoes", "INTEGER NOT NULL DEFAULT 0"),
            ("desconto_cupom", "INTEGER NOT NULL DEFAULT 0"),
            ("cupom", "TEXT"),
        ]:
            if nome not in colunas_pedidos:
                conexao.execute(f"ALTER TABLE pedidos ADD COLUMN {nome} {definicao}")
        if "subtotal" not in colunas_pedidos:
            conexao.execute("UPDATE pedidos SET subtotal = total")
        colunas_itens = {linha["name"] for linha in conexao.execute("PRAGMA table_info(itens_pedido)")}
        if "desconto" not in colunas_itens:
            conexao.execute("ALTER TABLE itens_pedido ADD COLUMN desconto INTEGER NOT NULL DEFAULT 0")
        conexao.executemany(
            "INSERT OR IGNORE INTO produtos (id,codigo,nome,categoria,preco,estoque,imagem) "
            "VALUES (?,?,?,?,?,?,?)", PRODUTOS
        )
        if not tabela_promocoes_existia:
            conexao.executemany(
                "INSERT OR IGNORE INTO promocoes (produto_id,percentual,descricao) VALUES (?,?,?)",
                PROMOCOES_INICIAIS
            )
        # Atualiza apenas os campos novos e as antigas imagens SVG.
        for produto in PRODUTOS:
            produto_id, _, _, _, _, _, imagem = produto
            descricao, unidade = DETALHES[produto_id]
            conexao.execute(
                "UPDATE produtos SET descricao = CASE WHEN descricao = '' THEN ? ELSE descricao END, "
                "unidade = CASE WHEN unidade = '' THEN ? ELSE unidade END, "
                "imagem = CASE WHEN imagem LIKE '%.svg' THEN ? ELSE imagem END WHERE id = ?",
                (descricao, unidade, imagem, produto_id)
            )


def listar_produtos(caminho, busca=""):
    """Pesquisa por nome, categoria ou código."""
    with conectar(caminho) as conexao:
        linhas = conexao.execute(
            "SELECT p.*, COALESCE(m.percentual, 0) AS percentual, m.descricao AS oferta "
            "FROM produtos p LEFT JOIN promocoes m ON m.produto_id = p.id "
            "WHERE p.nome LIKE ? OR p.categoria LIKE ? OR p.codigo LIKE ? ORDER BY p.id",
            (f"%{busca}%", f"%{busca}%", f"%{busca}%")
        ).fetchall()
    return [dict(linha) for linha in linhas]


def obter_produto(caminho, produto_id):
    """Consulta um produto pelo identificador."""
    with conectar(caminho) as conexao:
        linha = conexao.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return dict(linha) if linha else None


def calcular_carrinho(conexao, quantidades, cupom=None, validar=False):
    """Calcula ofertas e cupom com os preços atuais, sempre em centavos."""
    itens = []
    subtotal = desconto_promocoes = 0
    for produto_id, quantidade in quantidades.items():
        produto = conexao.execute(
            "SELECT p.*, COALESCE(m.percentual, 0) AS percentual, m.descricao AS oferta "
            "FROM produtos p LEFT JOIN promocoes m ON m.produto_id = p.id WHERE p.id = ?",
            (produto_id,)
        ).fetchone()
        if not produto or not isinstance(quantidade, int) or quantidade < 1:
            if validar:
                raise ValueError("Revise os itens do carrinho.")
            continue
        if validar and quantidade > produto["estoque"]:
            raise ValueError("Um produto não possui estoque suficiente. Revise o carrinho.")
        bruto = produto["preco"] * quantidade
        desconto = desconto_percentual(bruto, produto["percentual"])
        itens.append({**dict(produto), "quantidade": quantidade, "bruto": bruto,
                      "desconto": desconto, "subtotal": bruto - desconto})
        subtotal += bruto
        desconto_promocoes += desconto
    codigo = cupom if cupom in CUPONS and itens else None
    desconto_cupom = desconto_percentual(subtotal - desconto_promocoes, CUPONS[codigo]) if codigo else 0
    return {"itens": itens, "subtotal": subtotal, "desconto_promocoes": desconto_promocoes,
            "desconto_cupom": desconto_cupom, "cupom": codigo,
            "total": subtotal - desconto_promocoes - desconto_cupom}


def resumo_carrinho(caminho, quantidades, cupom=None):
    """Prepara os valores que aparecem no carrinho e na confirmação."""
    with conectar(caminho) as conexao:
        return calcular_carrinho(conexao, quantidades, cupom)


def criar_pedido(caminho, quantidades, modo, forma_pagamento="pix", cupom=None):
    """Reserva o estoque e grava os itens juntos na mesma transação."""
    if not quantidades:
        raise ValueError("Adicione produtos antes de finalizar.")
    with conectar(caminho) as conexao:
        conexao.execute("BEGIN IMMEDIATE")  # Inicia a reserva do estoque.
        resumo = calcular_carrinho(conexao, quantidades, cupom, validar=True)
        if not resumo["itens"]:
            raise ValueError("Adicione produtos antes de finalizar.")
        total = resumo["total"]
        referencia = str(uuid4())  # Identifica o pedido também no provedor.
        cursor = conexao.execute(
            "INSERT INTO pedidos (referencia,total,modo,forma_pagamento,subtotal,desconto_promocoes,desconto_cupom,cupom) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (referencia, total, modo, forma_pagamento, resumo["subtotal"], resumo["desconto_promocoes"],
             resumo["desconto_cupom"], resumo["cupom"])
        )
        pedido_id = cursor.lastrowid  # Obtém o ID criado pelo SQLite.
        for produto in resumo["itens"]:
            quantidade = produto["quantidade"]
            conexao.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (quantidade, produto["id"]))
            conexao.execute(
                "INSERT INTO itens_pedido (pedido_id,produto_id,nome,preco,quantidade,desconto) VALUES (?,?,?,?,?,?)",
                (pedido_id, produto["id"], produto["nome"], produto["preco"], quantidade, produto["desconto"])
            )
    return {"id": pedido_id, "referencia": referencia, "total": total}


def obter_pedido(caminho, pedido_id):
    """Carrega o pedido e seus itens para a tela de pagamento."""
    with conectar(caminho) as conexao:
        pedido = conexao.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if not pedido:
            return None
        itens = conexao.execute("SELECT * FROM itens_pedido WHERE pedido_id = ?", (pedido_id,)).fetchall()
    return {**dict(pedido), "itens": [dict(item) for item in itens]}


def salvar_pix(caminho, pedido_id, resposta):
    """Guarda o identificador e o código retornados pela API."""
    with conectar(caminho) as conexao:
        conexao.execute(
            "UPDATE pedidos SET provedor_id = ?, pix_copia = ? WHERE id = ?",
            (resposta["id"], resposta.get("pix_copia", ""), pedido_id)
        )


def confirmar_pedido(caminho, pedido_id):
    """Marca o pedido reservado como pago uma única vez."""
    with conectar(caminho) as conexao:
        conexao.execute("UPDATE pedidos SET status = 'pago' WHERE id = ? AND status = 'pendente'", (pedido_id,))


def cancelar_pedido(caminho, pedido_id):
    """Devolve a reserva quando um pedido pendente é cancelado."""
    with conectar(caminho) as conexao:
        conexao.execute("BEGIN IMMEDIATE")  # Evita devolver a reserva duas vezes.
        pedido = conexao.execute("SELECT status FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
        if not pedido or pedido["status"] != "pendente":
            return
        itens = conexao.execute("SELECT * FROM itens_pedido WHERE pedido_id = ?", (pedido_id,)).fetchall()
        for item in itens:
            conexao.execute("UPDATE produtos SET estoque = estoque + ? WHERE id = ?",
                            (item["quantidade"], item["produto_id"]))
        conexao.execute("UPDATE pedidos SET status = 'cancelado' WHERE id = ?", (pedido_id,))
