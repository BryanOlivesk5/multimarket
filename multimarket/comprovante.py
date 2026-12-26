"""Gera um comprovante de teste em PDF sem dependências adicionais."""
import textwrap


def reais(centavos):
    """Formata centavos para o comprovante."""
    return "R$ " + f"{centavos / 100:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def texto_pdf(texto):
    """Escapa texto para a fonte WinAnsi usada no PDF."""
    resultado = bytearray()
    for byte in texto.encode("cp1252", errors="replace"):
        if byte in (40, 41, 92) or byte < 32 or byte > 126:
            resultado.extend(f"\\{byte:03o}".encode("ascii"))
        else:
            resultado.append(byte)
    return bytes(resultado)


def gerar(pedido, forma):
    """Monta páginas com os valores gravados no pedido confirmado."""
    linhas = ["MULTIMARKET", "Comprovante de compra de teste", "",
              f"Pedido #{pedido['id']}", f"Data do pedido (UTC) {pedido['criado_em']}",
              f"Pagamento {forma}", "Status Pago", "", "Itens"]
    for item in pedido["itens"]:
        linhas.extend(textwrap.wrap(f"{item['quantidade']} x {item['nome']}  -  {reais(item['preco'] * item['quantidade'])}", 75))
    linhas.extend(["", f"Subtotal {reais(pedido['subtotal'])}",
                   f"Desconto de ofertas - {reais(pedido['desconto_promocoes'])}"])
    if pedido["cupom"]:
        linhas.append(f"Cupom {pedido['cupom']} - {reais(pedido['desconto_cupom'])}")
    linhas.extend([f"TOTAL PAGO {reais(pedido['total'])}", "",
                   "Comprovante de demonstração. Sem valor fiscal."])
    paginas = [linhas[i:i + 40] for i in range(0, len(linhas), 40)]
    objetos = [b"<< /Type /Catalog /Pages 2 0 R >>", b"",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    referencias = []
    for pagina in paginas:
        numero = len(objetos) + 1
        referencias.append(f"{numero} 0 R")
        objetos.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {numero + 1} 0 R >>".encode())
        fluxo = b"BT /F1 12 Tf 48 790 Td 17 TL\n"
        for linha in pagina:
            fluxo += b"(" + texto_pdf(linha) + b") Tj T*\n"
        fluxo += b"ET"
        objetos.append(f"<< /Length {len(fluxo)} >>\nstream\n".encode() + fluxo + b"\nendstream")
    objetos[1] = f"<< /Type /Pages /Kids [{' '.join(referencias)}] /Count {len(paginas)} >>".encode()
    arquivo = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for numero, objeto in enumerate(objetos, 1):
        offsets.append(len(arquivo))
        arquivo.extend(f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n")
    inicio = len(arquivo)
    arquivo.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        arquivo.extend(f"{offset:010d} 00000 n \n".encode())
    arquivo.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{inicio}\n%%EOF\n".encode())
    return bytes(arquivo)
