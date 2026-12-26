"""Testes funcionais do carrinho atualizado sem navegação."""
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class CarrinhoAssincronoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pasta = tempfile.TemporaryDirectory()
        # A importação inicial do app também deve usar um banco temporário.
        with patch.dict(os.environ, {"MULTIMARKET_DATABASE": str(Path(cls.pasta.name) / "inicio.db")}):
            cls.caixa = importlib.import_module("app")

    @classmethod
    def tearDownClass(cls):
        cls.pasta.cleanup()

    def setUp(self):
        self.db = str(Path(self.pasta.name) / f"{self._testMethodName}.db")
        self.caixa.banco.iniciar(self.db)
        self.config = patch.dict(self.caixa.app.config, {"DATABASE": self.db, "TESTING": True})
        self.config.start()
        self.addCleanup(self.config.stop)
        self.cliente = self.caixa.app.test_client()

    def enviar(self, rota, dados=None):
        """Envia como o navegador e exige uma resposta JSON sem redirecionamento."""
        resposta = self.cliente.post(rota, data=dados or {}, headers={"Accept": "application/json"})
        self.assertEqual(resposta.status_code, 200)
        self.assertIsNone(resposta.headers.get("Location"))
        self.assertTrue(resposta.is_json)
        return resposta.get_json()

    def test_limite_de_estoque(self):
        with self.caixa.banco.conectar(self.db) as conexao:
            conexao.execute("UPDATE produtos SET estoque = 2 WHERE id = 1")
        self.assertFalse(self.enviar("/carrinho/adicionar/1")["erro"])
        self.assertFalse(self.enviar("/carrinho/quantidade/1", {"quantidade": "2"})["erro"])
        limite = self.enviar("/carrinho/adicionar/1")
        self.assertTrue(limite["erro"])
        self.assertIn("2 itens", limite["html"])
        self.assertTrue(self.enviar("/carrinho/quantidade/1", {"quantidade": "3"})["erro"])
        with self.cliente.session_transaction() as sessao:
            self.assertEqual(sessao["carrinho"]["1"], 2)

    def test_cupom_atualiza_e_remove_desconto(self):
        self.enviar("/carrinho/adicionar/3")
        aplicado = self.enviar("/carrinho/cupom", {"cupom": " multi10 "})
        self.assertFalse(aplicado["erro"])
        self.assertIn("MULTI10", aplicado["html"])
        self.assertIn("R$ 6,47", aplicado["html"])
        atualizado = self.enviar("/carrinho/quantidade/3", {"quantidade": "2"})
        self.assertIn("R$ 12,94", atualizado["html"])
        invalido = self.enviar("/carrinho/cupom", {"cupom": "inexistente"})
        self.assertTrue(invalido["erro"])
        self.assertIn("MULTI10", invalido["html"])
        removido = self.enviar("/carrinho/cupom/remover")
        self.assertFalse(removido["erro"])
        self.assertIn("R$ 14,38", removido["html"])
        with self.cliente.session_transaction() as sessao:
            self.assertNotIn("cupom", sessao)

    def test_remover_ultimo_item_limpa_cupom(self):
        self.enviar("/carrinho/adicionar/1")
        self.enviar("/carrinho/cupom", {"cupom": "MULTI10"})
        vazio = self.enviar("/carrinho/alterar/1/remover")
        self.assertIn("Seu carrinho está vazio", vazio["html"])
        with self.cliente.session_transaction() as sessao:
            self.assertNotIn("cupom", sessao)


if __name__ == "__main__":
    unittest.main()
