"""Rotas do caixa virtual. Execute este arquivo para iniciar o Flask."""
import os  # Lê as opções do ambiente.
import secrets  # Gera uma chave temporária para a sessão local.
from io import BytesIO
from pathlib import Path  # Localiza os arquivos do projeto.
from urllib.parse import urlencode
from flask import Flask, flash, jsonify, redirect, render_template, request, send_file, session, url_for
import banco  # Centraliza as operações SQL.
import comprovante
import pagamentos  # Isola a integração com o Mercado Pago.
from traducao import EN, traduzir

# As opções de cartão e dinheiro são simuladas localmente.
FORMAS_PAGAMENTO = {
    "pix": "Pix",
    "credito": "Cartão de crédito",
    "debito": "Cartão de débito",
    "dinheiro": "Dinheiro",
}

BASE = Path(__file__).resolve().parent  # Pasta onde está este arquivo.
app = Flask(__name__, instance_path=str(BASE / "instance"))
app.secret_key = os.getenv("APP_SECRET") or secrets.token_hex(32)
app.config["DATABASE"] = os.getenv("MULTIMARKET_DATABASE") or str(BASE / "instance" / "caixa.db")
banco.iniciar(app.config["DATABASE"])  # Cria as tabelas e os produtos iniciais.


def t(texto):
    """Traduz textos da interface conforme o idioma da sessão."""
    return traduzir(texto, session.get("idioma", "pt-BR"))


app.jinja_env.globals["t"] = t
app.jinja_env.filters["traduzir"] = t
app.jinja_env.globals["idioma_atual"] = lambda: session.get("idioma", "pt-BR")


@app.before_request
def selecionar_idioma():
    idioma = request.args.get("lang")
    if request.method == "GET" and idioma in {"pt-BR", "en-US"}:
        session["idioma"] = idioma
        parametros = [(chave, valor) for chave, valores in request.args.lists()
                      if chave != "lang" for valor in valores]
        consulta = urlencode(parametros)
        return redirect(request.path + ("?" + consulta if consulta else ""))


@app.template_filter("reais")
def reais(centavos):
    """Formata valores inteiros em centavos para reais."""
    valor = f"{centavos / 100:,.2f}"
    if session.get("idioma") == "en-US":
        return "R$ " + valor
    return "R$ " + valor.replace(",", "_").replace(".", ",").replace("_", ".")


def resumo_carrinho():
    """Consulta preços, ofertas e cupom para o carrinho atual."""
    return banco.resumo_carrinho(app.config["DATABASE"], session.get("carrinho", {}), session.get("cupom"))


def salvar_carrinho(carrinho):
    """Grava o carrinho na sessão do navegador."""
    session["carrinho"] = carrinho
    if not carrinho:
        session.pop("cupom", None)


def responder_carrinho(mensagem=None, erro=False, busca="", foco=False):
    """Atualiza só o carrinho quando o navegador solicita JSON."""
    if request.accept_mimetypes.best == "application/json":
        resumo = resumo_carrinho()
        html = render_template("carrinho.html", resumo=resumo, itens=resumo["itens"],
                               quantidade=sum(i["quantidade"] for i in resumo["itens"]))
        return jsonify(html=html, mensagem=t(mensagem), erro=erro)
    if mensagem and erro:
        flash(mensagem)
    return redirect(url_for("inicio", q=busca or None, _anchor="carrinho" if foco else None))


@app.route("/", methods=["GET", "POST"])
def boas_vindas():
    """Recebe a interação inicial antes de abrir o catálogo."""
    if request.method == "POST":
        session["cliente_nome"] = request.form.get("nome", "").strip()[:60]
        session["entrada_confirmada"] = True
        return redirect(url_for("inicio"))
    return render_template("boas_vindas.html")


@app.route("/atendimento", methods=["GET", "POST"])
def atendimento():
    """Registra uma solicitação de atendimento no banco local."""
    if request.method == "GET":
        return render_template("atendimento.html")
    motivo = request.form.get("motivo", "")
    if motivo not in {"Catalogo", "Carrinho", "Pagamento", "Outra dificuldade"}:
        if request.accept_mimetypes.best == "application/json":
            return jsonify(erro=True, mensagem=t("Selecione uma dificuldade.")), 400
        flash("Selecione uma dificuldade.")
        return redirect(url_for("atendimento"))
    protocolo = banco.registrar_atendimento(app.config["DATABASE"], motivo)
    mensagem = f"{t('Aguarde, o suporte está a caminho.')} {t('Protocolo')} {protocolo}."
    if request.accept_mimetypes.best == "application/json":
        return jsonify(erro=False, mensagem=mensagem)
    flash(mensagem)
    return redirect(url_for("atendimento"))


@app.get("/catalogo")
def inicio():
    """Mostra o catálogo e filtra os produtos pela pesquisa."""
    if not session.get("entrada_confirmada"):
        return redirect(url_for("boas_vindas"))
    busca = request.args.get("q", "").strip()  # Lê o texto da pesquisa.
    termo = busca
    if session.get("idioma") == "en-US":
        termo = next((original for original, traducao in EN.items()
                      if traducao.casefold() == busca.casefold()), busca)
    produtos = banco.listar_produtos(app.config["DATABASE"], termo)
    for produto in produtos:
        produto["preco_oferta"] = produto["preco"] - banco.desconto_percentual(produto["preco"], produto["percentual"])
    resumo = resumo_carrinho()
    todos = banco.listar_produtos(app.config["DATABASE"]) if busca else produtos
    categorias = sorted({produto["categoria"] for produto in todos})
    return render_template("index.html", categorias=categorias, produtos=produtos, busca=busca, resumo=resumo,
                           itens=resumo["itens"], total=resumo["total"],
                           quantidade=sum(i["quantidade"] for i in resumo["itens"]))


@app.post("/carrinho/adicionar/<int:produto_id>")
def adicionar(produto_id):
    """Acrescenta uma unidade respeitando o estoque disponível."""
    produto = banco.obter_produto(app.config["DATABASE"], produto_id)
    carrinho = dict(session.get("carrinho", {}))  # Copia as quantidades atuais.
    chave = str(produto_id)  # Usa o ID como chave da sessão.
    if produto and carrinho.get(chave, 0) < produto["estoque"]:
        carrinho[chave] = carrinho.get(chave, 0) + 1
        salvar_carrinho(carrinho)
        mensagem = f'{produto["nome"]} adicionado ao carrinho.'
    else:
        return responder_carrinho("Produto indisponível ou limite de estoque atingido.", erro=True,
                                  busca=request.form.get("q", ""), foco=bool(request.form.get("voltar_carrinho")))
    return responder_carrinho(mensagem, busca=request.form.get("q", ""),
                              foco=bool(request.form.get("voltar_carrinho")))


@app.post("/carrinho/alterar/<int:produto_id>/<acao>")
def alterar(produto_id, acao):
    """Diminui ou remove um item do carrinho."""
    carrinho = dict(session.get("carrinho", {}))
    chave = str(produto_id)
    if acao == "menos" and chave in carrinho:
        carrinho[chave] -= 1
    if acao == "remover" or carrinho.get(chave, 0) <= 0:
        carrinho.pop(chave, None)
    salvar_carrinho(carrinho)
    return responder_carrinho("Carrinho atualizado.", foco=True)


@app.post("/carrinho/quantidade/<int:produto_id>")
def quantidade_item(produto_id):
    """Atualiza diretamente a quantidade informada no carrinho."""
    carrinho = dict(session.get("carrinho", {}))
    chave = str(produto_id)
    produto = banco.obter_produto(app.config["DATABASE"], produto_id)
    try:
        quantidade = int(request.form.get("quantidade", ""))
    except ValueError:
        quantidade = -1
    if chave not in carrinho or not produto or quantidade < 0 or quantidade > produto["estoque"]:
        return responder_carrinho("Informe uma quantidade válida dentro do estoque disponível.", erro=True, foco=True)
    elif quantidade == 0:
        carrinho.pop(chave)
        salvar_carrinho(carrinho)
    else:
        carrinho[chave] = quantidade
        salvar_carrinho(carrinho)
    return responder_carrinho("Quantidade atualizada.", foco=True)


@app.post("/carrinho/cupom")
def aplicar_cupom():
    """Aplica um cupom conhecido ao carrinho."""
    codigo = request.form.get("cupom", "").strip().upper()
    if codigo not in banco.CUPONS:
        return responder_carrinho("Cupom não encontrado.", erro=True, foco=True)
    elif not session.get("carrinho"):
        return responder_carrinho("Adicione produtos antes de aplicar um cupom.", erro=True, foco=True)
    else:
        session["cupom"] = codigo
    return responder_carrinho("Cupom aplicado.", foco=True)


@app.post("/carrinho/cupom/remover")
def remover_cupom():
    """Retira o cupom e recalcula os valores."""
    session.pop("cupom", None)
    return responder_carrinho("Cupom removido.", foco=True)


@app.get("/finalizar")
def finalizar():
    """Exibe a confirmação antes de criar a cobrança."""
    resumo = resumo_carrinho()
    if not resumo["itens"]:
        return redirect(url_for("inicio"))
    return render_template("confirmar.html", itens=resumo["itens"], formas=FORMAS_PAGAMENTO, resumo=resumo)


@app.post("/pedidos")
def criar_pedido():
    """Reserva o estoque e inicia um pagamento de teste."""
    dados = session.get("carrinho", {})  # Obtém os itens escolhidos.
    forma = request.form.get("forma_pagamento", "pix")
    if forma not in FORMAS_PAGAMENTO:
        flash("Escolha uma forma de pagamento válida.")
        return redirect(url_for("finalizar"))
    modo = pagamentos.modo() if forma == "pix" else "local"
    try:
        pedido = banco.criar_pedido(app.config["DATABASE"], dados, modo, forma, session.get("cupom"))
    except ValueError as erro:
        flash(str(erro))
        return redirect(url_for("inicio"))
    try:
        if modo == "mercado_pago":
            resposta = pagamentos.criar_pix(pedido["referencia"], pedido["total"])
            banco.salvar_pix(app.config["DATABASE"], pedido["id"], resposta)
    except RuntimeError as erro:
        banco.cancelar_pedido(app.config["DATABASE"], pedido["id"])
        flash(str(erro))
        return redirect(url_for("finalizar"))
    ids = list(session.get("pedidos", []))
    ids.append(pedido["id"])  # Associa a consulta à sessão deste caixa.
    session["pedidos"] = ids[-50:]  # Mantém as últimas consultas nesta sessão.
    salvar_carrinho({})  # Esvazia o carrinho após criar o pedido.
    session.pop("cupom", None)
    return redirect(url_for("pagamento", pedido_id=pedido["id"]))


def pedido_da_sessao(pedido_id):
    """Obtém somente um pedido criado nesta sessão."""
    if pedido_id not in session.get("pedidos", []):
        return None
    return banco.obter_pedido(app.config["DATABASE"], pedido_id)


@app.get("/pagamento/<int:pedido_id>")
def pagamento(pedido_id):
    """Exibe o estado e os itens do pedido."""
    pedido = pedido_da_sessao(pedido_id)
    if not pedido:
        return redirect(url_for("inicio"))
    imagem = pagamentos.imagem_qr(pedido["pix_copia"]) if pedido["pix_copia"] else None
    return render_template("pagamento.html", pedido=pedido, imagem=imagem,
                           nome_forma=FORMAS_PAGAMENTO.get(pedido["forma_pagamento"], "Pix"))


@app.post("/pagamento/<int:pedido_id>/finalizar-atendimento")
def finalizar_atendimento(pedido_id):
    """Encerra a sessão do cliente após uma compra confirmada."""
    pedido = pedido_da_sessao(pedido_id)
    if not pedido or pedido["status"] != "pago":
        return redirect(url_for("pagamento", pedido_id=pedido_id))
    for chave in ("cliente_nome", "entrada_confirmada", "carrinho", "cupom", "pedidos"):
        session.pop(chave, None)
    return redirect(url_for("boas_vindas"))


@app.get("/comprovante/<int:pedido_id>")
def baixar_comprovante(pedido_id):
    """Gera o PDF somente para uma compra confirmada nesta sessão."""
    pedido = pedido_da_sessao(pedido_id)
    if not pedido or pedido["status"] != "pago":
        return redirect(url_for("inicio"))
    pdf = comprovante.gerar(pedido, FORMAS_PAGAMENTO.get(pedido["forma_pagamento"], "Pix"))
    return send_file(BytesIO(pdf), mimetype="application/pdf", as_attachment=True,
                     download_name=f"multimarket-comprovante-{pedido_id}.pdf")


@app.post("/pagamento/<int:pedido_id>/consultar")
def consultar(pedido_id):
    """Consulta o estado do Pix de teste no provedor."""
    pedido = pedido_da_sessao(pedido_id)
    if pedido and pedido["modo"] == "mercado_pago" and pedido["status"] == "pendente":
        try:
            estado = pagamentos.consultar_pix(pedido["provedor_id"])
            if estado == "pago":
                banco.confirmar_pedido(app.config["DATABASE"], pedido_id)
            elif estado == "cancelado":
                banco.cancelar_pedido(app.config["DATABASE"], pedido_id)
            else:
                flash("O pagamento ainda está pendente.")
        except RuntimeError as erro:
            flash(str(erro))
    return redirect(url_for("pagamento", pedido_id=pedido_id))


@app.post("/pagamento/<int:pedido_id>/simular")
def simular(pedido_id):
    """Aprova apenas pagamentos do simulador local."""
    pedido = pedido_da_sessao(pedido_id)
    if pedido and pedido["modo"] == "local":
        banco.confirmar_pedido(app.config["DATABASE"], pedido_id)
    return redirect(url_for("pagamento", pedido_id=pedido_id))


@app.post("/pagamento/<int:pedido_id>/cancelar")
def cancelar(pedido_id):
    """Cancela um pedido local pendente e devolve o estoque."""
    pedido = pedido_da_sessao(pedido_id)
    if pedido and pedido["modo"] == "local":
        banco.cancelar_pedido(app.config["DATABASE"], pedido_id)
    return redirect(url_for("pagamento", pedido_id=pedido_id))


if __name__ == "__main__":
    app.run()  # Inicia o servidor de desenvolvimento local.
