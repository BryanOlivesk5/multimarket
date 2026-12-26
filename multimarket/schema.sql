-- Produtos vendidos pelo mercado, com preços em centavos.
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY,
    codigo TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    categoria TEXT NOT NULL,
    preco INTEGER NOT NULL CHECK (preco >= 0),
    estoque INTEGER NOT NULL CHECK (estoque >= 0),
    imagem TEXT NOT NULL,
    descricao TEXT NOT NULL DEFAULT '',
    unidade TEXT NOT NULL DEFAULT ''
);

-- Cada pedido guarda o estado do pagamento.
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    referencia TEXT NOT NULL UNIQUE,
    total INTEGER NOT NULL,
    subtotal INTEGER NOT NULL DEFAULT 0,
    desconto_promocoes INTEGER NOT NULL DEFAULT 0,
    desconto_cupom INTEGER NOT NULL DEFAULT 0,
    cupom TEXT,
    status TEXT NOT NULL DEFAULT 'pendente',
    modo TEXT NOT NULL,
    forma_pagamento TEXT NOT NULL DEFAULT 'pix',
    provedor_id TEXT,
    pix_copia TEXT,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- O preço vendido fica salvo mesmo se o catálogo mudar.
CREATE TABLE IF NOT EXISTS itens_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER NOT NULL REFERENCES pedidos(id),
    produto_id INTEGER NOT NULL REFERENCES produtos(id),
    nome TEXT NOT NULL,
    preco INTEGER NOT NULL,
    desconto INTEGER NOT NULL DEFAULT 0,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0)
);

-- Promoções automáticas por produto, em porcentagem inteira.
CREATE TABLE IF NOT EXISTS promocoes (
    produto_id INTEGER PRIMARY KEY REFERENCES produtos(id),
    percentual INTEGER NOT NULL CHECK (percentual BETWEEN 1 AND 100),
    descricao TEXT NOT NULL
);

-- Solicitações de ajuda feitas pelo cliente no caixa.
CREATE TABLE IF NOT EXISTS atendimentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    motivo TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'aberto',
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
