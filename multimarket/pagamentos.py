"""Integração Pix de teste e geração da imagem do QR Code."""
import base64  # Converte o SVG em uma imagem para o HTML.
import io  # Mantém a imagem na memória.
import json  # Converte dados para o formato da API.
import os  # Lê a configuração local.
from urllib.error import HTTPError, URLError  # Identifica falhas de comunicação.
from urllib.request import Request, urlopen  # Envia e recebe solicitações HTTP.
import qrcode  # Desenha o QR Code retornado pela API.
import qrcode.image.svg  # Gera o desenho em SVG.

API = "https://api.mercadopago.com/v1/orders"  # Endpoint da Orders API.


def modo():
    """Usa o simulador local até existir um token de teste configurado."""
    return "mercado_pago" if os.getenv("MERCADO_PAGO_TEST_TOKEN") else "local"


def requisitar(url, dados=None, referencia=None):
    """Envia uma solicitação à API e devolve o JSON recebido."""
    token = os.getenv("MERCADO_PAGO_TEST_TOKEN")
    if not token:
        raise RuntimeError("Configure o token de teste do Mercado Pago.")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    if referencia:
        headers["X-Idempotency-Key"] = referencia  # Identifica esta solicitação.
    corpo = json.dumps(dados).encode("utf-8") if dados is not None else None
    req = Request(url, data=corpo, headers=headers, method="POST" if dados else "GET")
    try:
        with urlopen(req, timeout=25) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except HTTPError as erro:
        raise RuntimeError(f"Mercado Pago retornou HTTP {erro.code}. Confira a configuração de teste.") from erro
    except (URLError, TimeoutError, ValueError) as erro:
        raise RuntimeError("Não foi possível consultar o Mercado Pago. Tente novamente.") from erro


def criar_pix(referencia, centavos):
    """Cria uma order de teste usando o valor calculado pelo caixa."""
    valor = f"{centavos // 100}.{centavos % 100:02d}"  # Evita arredondamento de ponto flutuante.
    dados = {
        "type": "online",
        "processing_mode": "automatic",
        "external_reference": referencia,
        "total_amount": valor,
        "payer": {"email": "test_payer@example.com", "first_name": "APRO"},
        "transactions": {"payments": [
            {"amount": valor, "payment_method": {"id": "pix", "type": "bank_transfer"}}
        ]}
    }
    resposta = requisitar(API, dados, referencia)  # Envia a order de teste.
    pagamentos = resposta.get("transactions", {}).get("payments", [])  # Lê as transações.
    metodo = pagamentos[0].get("payment_method", {}) if pagamentos else {}
    if not resposta.get("id"):
        raise RuntimeError("A API não retornou um identificador de pedido.")
    return {"id": resposta["id"], "pix_copia": metodo.get("qr_code", "")}


def consultar_pix(provedor_id):
    """Traduz o estado da order para o estado usado pelo caixa."""
    if not provedor_id:
        raise RuntimeError("Este pedido não possui identificador no Mercado Pago.")
    resposta = requisitar(f"{API}/{provedor_id}")  # Consulta a order criada.
    pagamentos = resposta.get("transactions", {}).get("payments", [])
    if any(p.get("status") == "processed" and p.get("status_detail") == "accredited" for p in pagamentos):
        return "pago"
    if resposta.get("status") in {"cancelled", "canceled", "expired", "failed"}:
        return "cancelado"
    return "pendente"


def imagem_qr(codigo):
    """Converte o texto Pix retornado em um SVG exibível."""
    imagem = qrcode.make(codigo, image_factory=qrcode.image.svg.SvgPathImage)
    arquivo = io.BytesIO()
    imagem.save(arquivo)
    conteudo = base64.b64encode(arquivo.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{conteudo}"
