"""Verifica a troca de idioma ao longo da compra."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class IdiomaTest(unittest.TestCase):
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

    def test_troca_preserva_carrinho_e_catalogo(self):
        self.cliente.post("/", data={"nome": "Ana"})
        self.cliente.post("/carrinho/adicionar/1")
        resposta = self.cliente.get("/catalogo?lang=en-US&q=White+rice", follow_redirects=True)
        self.assertIn(b'lang="en-US"', resposta.data)
        self.assertIn(b"White rice", resposta.data)
        self.assertIn(b"Your cart", resposta.data)
        self.assertIn(b"Credit card", self.cliente.get("/finalizar").data)
        with self.cliente.session_transaction() as sessao:
            self.assertEqual(sessao["carrinho"]["1"], 1)
        suporte = self.cliente.post("/atendimento", data={"motivo": "Pagamento"},
                                    headers={"Accept": "application/json"}).get_json()
        self.assertIn("Please wait", suporte["mensagem"])
        portugues = self.cliente.get("/catalogo?lang=pt-BR", follow_redirects=True)
        self.assertIn(b'lang="pt-BR"', portugues.data)
        self.assertIn("Seu carrinho".encode(), portugues.data)

    def test_guia_de_compras_nos_dois_idiomas(self):
        portugues = self.cliente.get("/")
        self.assertIn("Como funciona".encode(), portugues.data)
        self.assertIn("Escolha os produtos".encode(), portugues.data)
        ingles = self.cliente.get("/?lang=en-US", follow_redirects=True)
        self.assertIn(b"How it works", ingles.data)
        self.assertIn(b"Review your cart", ingles.data)
        self.assertIn(b"Get your receipt", ingles.data)
