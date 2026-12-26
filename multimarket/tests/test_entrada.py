"""Testes da entrada e das solicitações de atendimento."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class EntradaTest(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.db = str(Path(self.pasta.name) / "teste.db")
        with patch.dict(os.environ, {"MULTIMARKET_DATABASE": self.db}):
            import app
        self.app = app
        app.banco.iniciar(self.db)
        app.app.config.update(TESTING=True, DATABASE=self.db)
        self.cliente = app.app.test_client()

    def tearDown(self):
        self.pasta.cleanup()

    def test_entrada_antes_do_catalogo(self):
        self.assertIn(b"Come", self.cliente.get("/").data)
        self.assertEqual(self.cliente.get("/catalogo").status_code, 302)
        resposta = self.cliente.post("/", data={"nome": "Ana"}, follow_redirects=True)
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(b"Ana", resposta.data)
        self.assertIn(b"Arroz branco", resposta.data)

    def test_atendimento_registrado(self):
        resposta = self.cliente.post("/atendimento", data={"motivo": "Pagamento"},
                                     headers={"Accept": "application/json"})
        self.assertFalse(resposta.get_json()["erro"])
        self.assertIn("suporte está a caminho", resposta.get_json()["mensagem"])
        with self.app.banco.conectar(self.db) as conexao:
            registro = conexao.execute("SELECT motivo, status FROM atendimentos").fetchone()
        self.assertEqual(tuple(registro), ("Pagamento", "aberto"))
        invalida = self.cliente.post("/atendimento", data={"motivo": "inválido"},
                                     headers={"Accept": "application/json"})
        self.assertEqual(invalida.status_code, 400)

    def test_finalizar_atendimento_apos_compra(self):
        self.cliente.post("/", data={"nome": "Ana"})
        self.cliente.post("/carrinho/adicionar/1")
        self.cliente.post("/pedidos", data={"forma_pagamento": "dinheiro"})
        with self.cliente.session_transaction() as sessao:
            pedido_id = sessao["pedidos"][-1]
        rota = f"/pagamento/{pedido_id}/finalizar-atendimento"
        self.cliente.post(rota)
        with self.cliente.session_transaction() as sessao:
            self.assertTrue(sessao["entrada_confirmada"])
        self.cliente.post(f"/pagamento/{pedido_id}/simular")
        self.assertIn(b"Finalizar atendimento", self.cliente.get(f"/pagamento/{pedido_id}").data)
        resposta = self.cliente.post(rota, follow_redirects=True)
        self.assertIn(b"Come", resposta.data)
        with self.cliente.session_transaction() as sessao:
            self.assertNotIn("entrada_confirmada", sessao)
            self.assertNotIn("pedidos", sessao)
        self.assertEqual(self.app.banco.obter_pedido(self.db, pedido_id)["status"], "pago")
