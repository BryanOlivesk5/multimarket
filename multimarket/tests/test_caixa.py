"""Testes locais do carrinho, dos descontos e do comprovante."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class CaixaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pasta = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {"MULTIMARKET_DATABASE": str(Path(cls.pasta.name) / "inicial.db"),
                                     "MERCADO_PAGO_TEST_TOKEN": ""}):
            import app as caixa
        cls.caixa = caixa

    @classmethod
    def tearDownClass(cls):
        cls.pasta.cleanup()

    def setUp(self):
        self.db = str(Path(self.pasta.name) / f"{self._testMethodName}.db")
        self.caixa.banco.iniciar(self.db)
        self.caixa.app.config.update(TESTING=True, DATABASE=self.db)
        self.cliente = self.caixa.app.test_client()
        with self.cliente.session_transaction() as sessao:
            sessao["entrada_confirmada"] = True
        self.ambiente = patch.dict(os.environ, {"MERCADO_PAGO_TEST_TOKEN": ""})
        self.ambiente.start()

    def tearDown(self):
        self.ambiente.stop()

    def test_quantidade_e_cupom(self):
        self.cliente.post("/carrinho/adicionar/3")
        self.assertIn(b"Cupom de desconto", self.cliente.get("/catalogo").data)
        self.cliente.post("/carrinho/quantidade/3", data={"quantidade": "2"})
        self.cliente.post("/carrinho/cupom", data={"cupom": "multi10"})
        pagina = self.cliente.get("/finalizar")
        self.assertEqual(pagina.status_code, 200)
        self.assertIn(b"MULTI10", pagina.data)
        with self.cliente.session_transaction() as sessao:
            self.assertEqual(sessao["carrinho"]["3"], 2)
        resumo = self.caixa.banco.resumo_carrinho(self.db, {"3": 2}, "MULTI10")
        self.assertEqual(resumo["subtotal"], 1598)
        self.assertEqual(resumo["desconto_promocoes"], 160)
        self.assertEqual(resumo["desconto_cupom"], 144)
        self.assertEqual(resumo["total"], 1294)
        self.cliente.post("/carrinho/quantidade/3", data={"quantidade": "9999"})
        with self.cliente.session_transaction() as sessao:
            self.assertEqual(sessao["carrinho"]["3"], 2)
        self.cliente.post("/carrinho/cupom/remover")
        with self.cliente.session_transaction() as sessao:
            self.assertNotIn("cupom", sessao)

    def test_atualizacao_sem_navegacao(self):
        resposta = self.cliente.post("/carrinho/adicionar/1", headers={"Accept": "application/json"})
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertFalse(dados["erro"])
        self.assertIn("Arroz branco", dados["html"])
        self.assertIn("1 item", dados["html"])
        erro = self.cliente.post("/carrinho/cupom", data={"cupom": "INVALIDO"},
                                 headers={"Accept": "application/json"}).get_json()
        self.assertTrue(erro["erro"])
        self.assertIn("Arroz branco", erro["html"])

    def test_pagamento_e_comprovante(self):
        self.cliente.post("/carrinho/adicionar/3")
        self.cliente.post("/carrinho/cupom", data={"cupom": "MULTI10"})
        resposta = self.cliente.post("/pedidos", data={"forma_pagamento": "dinheiro"})
        self.assertEqual(resposta.status_code, 302)
        with self.cliente.session_transaction() as sessao:
            pedido_id = sessao["pedidos"][-1]
            self.assertFalse(sessao["carrinho"])
        self.cliente.post(f"/pagamento/{pedido_id}/simular")
        pedido = self.caixa.banco.obter_pedido(self.db, pedido_id)
        self.assertEqual(pedido["status"], "pago")
        self.assertEqual(pedido["total"], 647)
        pdf = self.cliente.get(f"/comprovante/{pedido_id}")
        self.assertEqual(pdf.mimetype, "application/pdf")
        self.assertTrue(pdf.data.startswith(b"%PDF-"))
        self.assertTrue(pdf.data.rstrip().endswith(b"%%EOF"))
        self.assertIn(b"Baixar comprovante PDF", self.cliente.get(f"/pagamento/{pedido_id}").data)
        outro_cliente = self.caixa.app.test_client()
        self.assertEqual(outro_cliente.get(f"/comprovante/{pedido_id}").status_code, 302)

    def test_cancelamento_restaura_estoque(self):
        self.cliente.post("/carrinho/adicionar/3")
        self.cliente.post("/pedidos", data={"forma_pagamento": "pix"})
        with self.cliente.session_transaction() as sessao:
            pedido_id = sessao["pedidos"][-1]
        self.assertEqual(self.cliente.get(f"/comprovante/{pedido_id}").status_code, 302)
        self.cliente.post(f"/pagamento/{pedido_id}/cancelar")
        self.assertEqual(self.caixa.banco.obter_produto(self.db, 3)["estoque"], 30)


if __name__ == "__main__":
    unittest.main()
