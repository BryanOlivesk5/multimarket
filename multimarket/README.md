# Multimarket

Caixa virtual de supermercado desenvolvido com Python, Flask, SQLite, HTML, CSS e JavaScript. O projeto simula a jornada de autoatendimento, desde a recepção do cliente até a emissão de um comprovante digital de teste.

O Multimarket é um projeto de demonstração para portfólio. Os produtos, as informações institucionais e as transações são demonstrativos. O sistema local não realiza cobranças reais.

## Funcionalidades

### Recepção e navegação

- A página inicial apresenta o caixa virtual e permite informar um primeiro nome opcional antes de iniciar as compras.
- A área de boas-vindas alterna fotografias automaticamente e apresenta um guia visual das etapas de compra.
- A seção Sobre nós apresenta informações institucionais fictícias. O botão correspondente leva o visitante à seção com rolagem suave.
- A navegação entre a entrada e o catálogo utiliza transições animadas nos dois sentidos.
- O tema visual pode ser alternado pelo botão no topo da página. A preferência é mantida localmente no navegador.
- A interface oferece português do Brasil e inglês dos Estados Unidos, selecionáveis pelo menu de idioma.

### Catálogo e carrinho

- O catálogo reúne produtos de exemplo com nome, descrição, categoria, unidade, preço e disponibilidade.
- A busca permite localizar produtos pelo nome, categoria ou código.
- O cliente pode adicionar itens, aumentar ou diminuir quantidades, informar uma quantidade diretamente e remover itens.
- O carrinho é atualizado por JavaScript sem recarregar toda a página. Os formulários também oferecem um fluxo com recarga quando JavaScript não está disponível.
- Ofertas cadastradas são aplicadas automaticamente. O cupom **MULTI10** concede 10% de desconto sobre o valor após as ofertas.
- Os valores são calculados em centavos inteiros para evitar diferenças comuns de arredondamento com números de ponto flutuante.

### Pedido, pagamento e comprovante

- A confirmação apresenta os itens e o total antes da criação do pedido.
- Pix, crédito, débito e dinheiro estão disponíveis para demonstração. No modo local, a aprovação é simulada manualmente e não exige dados de cartão.
- A criação do pedido registra os itens e descontos e reserva o estoque. O cancelamento devolve a reserva.
- Após a aprovação, o cliente pode baixar um comprovante PDF de teste, voltar ao catálogo ou finalizar o atendimento e retornar à recepção.
- O comprovante não tem valor fiscal.

### Atendimento

- O botão de suporte permite selecionar uma dificuldade relacionada ao catálogo, carrinho, pagamento ou outro assunto.
- A solicitação é registrada no banco local e a interface exibe a mensagem de acompanhamento. Não existe uma equipe de atendimento conectada ao sistema.

## Tecnologias e motivos das escolhas

| Tecnologia | Papel no projeto | Por que foi escolhida |
| --- | --- | --- |
| Python | Regras de negócio, processamento de pedidos, descontos e geração do comprovante | A sintaxe legível facilita acompanhar o fluxo entre as etapas. A organização em módulos permite separar responsabilidades e escrever testes com a biblioteca padrão. |
| Flask | Aplicação web, rotas, sessões e renderização de páginas | Seu núcleo enxuto permite definir os endereços e o comportamento de cada tela diretamente. A integração com templates Jinja facilita reutilizar a estrutura visual e apresentar dados calculados no servidor. |
| SQLite | Persistência de produtos, promoções, estoque, pedidos e solicitações | O banco funciona em um arquivo local e dispensa um servidor separado. Isso simplifica a execução do portfólio e permite demonstrar consultas SQL e transações em um ambiente pequeno. |
| SQL | Consultas e alterações dos dados no SQLite | A linguagem expressa filtros, relações e atualizações de forma direta. O projeto usa SQL para recuperar produtos e registrar mudanças relacionadas aos pedidos e ao estoque. |
| HTML | Estrutura das páginas, formulários e elementos da interface | Elementos semânticos organizam o conteúdo e dão significado a títulos, campos e botões. Os templates permitem compartilhar elementos entre as telas. |
| CSS | Layout responsivo, temas, espaçamento e animações visuais | O CSS adapta a apresentação ao tamanho da tela e mantém a identidade visual consistente. Transições e estados visuais ajudam a tornar a navegação mais fluida. |
| JavaScript | Atualização do carrinho, interações e transições | A execução no navegador permite responder às ações sem recarregar a página inteira. O servidor continua responsável pelos cálculos e pela gravação dos pedidos. |

## Como as partes se conectam

1. O navegador solicita uma página ao Flask.
2. Uma rota em `app.py` recebe a ação e chama as funções necessárias.
3. O módulo `banco.py` consulta ou atualiza o SQLite e calcula o resumo da compra.
4. O Flask renderiza um template HTML ou devolve uma resposta JSON para a atualização parcial do carrinho.
5. O CSS define a apresentação e o JavaScript controla as interações no navegador.
6. Na conclusão, o módulo de pagamento trata a simulação ou a integração Pix de teste. O módulo de comprovante gera o PDF após a aprovação.

## Executar localmente

### Requisitos

- Python 3.10 ou mais recente.
- Um navegador atualizado.
- Acesso à internet para instalar as dependências na primeira execução. O modo de demonstração local funciona sem uma conta de pagamento.

### Windows com PowerShell

Abra o terminal na pasta do projeto e execute

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Se o comando `python` não estiver disponível, uma instalação do Python com o inicializador do Windows pode usar `py -3 -m venv .venv` na primeira linha.

### macOS ou Linux

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py
```

Abra [http://127.0.0.1:5000](http://127.0.0.1:5000) no navegador. Para encerrar o servidor, pressione Ctrl+C no terminal.

Na primeira execução, o aplicativo cria o banco em `instance/caixa.db` e insere os dados iniciais. As execuções seguintes preservam os dados existentes.

## Roteiro para experimentar

1. Na recepção, clique em **Começar compras**.
2. Pesquise um produto e adicione itens ao carrinho.
3. Ajuste as quantidades e observe os descontos de ofertas.
4. Aplique o cupom **MULTI10** e confira o total.
5. Finalize a compra e escolha uma forma de pagamento.
6. No modo local, simule a aprovação ou cancele o pedido.
7. Após a aprovação, baixe o PDF e experimente finalizar o atendimento.

## Pix pela API de teste

O modo local é o padrão. Existe uma integração opcional com a Orders API do Mercado Pago para testes de Pix. Para utilizá-la, configure um token de teste da aplicação no terminal antes de iniciar o Flask.

```powershell
$env:MERCADO_PAGO_TEST_TOKEN = "SEU_TOKEN_DE_TESTE"
.\.venv\Scripts\python.exe app.py
```

Após criar o pedido, use **Consultar status na API** para verificar o resultado. O QR Code de teste não representa uma cobrança Pix pagável. A API pode exigir valores e condições específicos para os cenários de teste. Se a criação falhar, o sistema devolve a reserva.

Para voltar ao modo local, encerre o aplicativo, remova a variável e inicie novamente.

```powershell
Remove-Item Env:MERCADO_PAGO_TEST_TOKEN
.\.venv\Scripts\python.exe app.py
```

Consulte a [documentação de testes Pix do Mercado Pago](https://www.mercadopago.com.br/developers/pt/docs/checkout-api-orders/integration-test/pix) para os cenários aceitos.

## Estrutura do projeto

| Arquivo ou pasta | Responsabilidade |
| --- | --- |
| `app.py` | Inicialização do Flask, rotas, sessões e fluxo das telas. |
| `banco.py` | Consultas, dados iniciais, cálculo do carrinho, pedidos e estoque. |
| `schema.sql` | Definição das tabelas do SQLite. |
| `pagamentos.py` | Simulação local e integração Pix de teste. |
| `comprovante.py` | Geração do comprovante em PDF. |
| `traducao.py` | Traduções da interface para inglês. |
| `templates/` | Páginas HTML e componentes reutilizáveis com Jinja. |
| `static/` | CSS, JavaScript, ícones e fotografias da interface. |
| `tests/` | Testes automatizados do caixa, carrinho, entrada e idioma. |
| `instance/` | Diretório do banco local criado pela aplicação. |
| `requirements.txt` | Dependências Python necessárias. |
| `CREDITOS-FOTOS.md` | Fontes e créditos das fotografias utilizadas. |

## Testes automatizados

Na pasta do projeto, com o ambiente virtual criado, execute

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

No macOS ou Linux, use `./.venv/bin/python -m unittest discover -s tests -v`.

A suíte cobre comportamentos do caixa e do carrinho, incluindo descontos e pagamento, além da entrada, do idioma e das respostas assíncronas. O comando exibe o resultado de cada teste no terminal.

## Rotas principais

| Método e endereço | Finalidade |
| --- | --- |
| `GET /` | Exibe a recepção. |
| `POST /` | Confirma a entrada do cliente. |
| `GET /catalogo` | Exibe o catálogo e o carrinho. |
| `POST /carrinho/adicionar/<id>` | Adiciona uma unidade. |
| `POST /carrinho/alterar/<id>/<acao>` | Aumenta ou diminui a quantidade. |
| `POST /carrinho/quantidade/<id>` | Define a quantidade informada. |
| `POST /carrinho/cupom` | Aplica um cupom. |
| `POST /carrinho/cupom/remover` | Remove o cupom. |
| `GET /finalizar` | Mostra a confirmação da compra. |
| `POST /pedidos` | Cria o pedido. |
| `GET /pagamento/<id>` | Exibe o estado do pagamento. |
| `GET /comprovante/<id>` | Disponibiliza o PDF do pedido aprovado. |
| `GET /atendimento` e `POST /atendimento` | Exibem e registram a solicitação de ajuda. |

## Escopo e limitações

Esta versão foi criada para demonstração local. A aprovação manual, o suporte registrado no banco e as informações institucionais são simulados. A consulta Pix de teste é acionada pelo usuário e não inclui notificações automáticas. Cartões e dinheiro não são processados por um provedor.

Uma operação comercial exigiria integração de pagamentos de produção, conciliação de pedidos, atendimento operacional e atendimento aos requisitos fiscais aplicáveis. Esses recursos não fazem parte desta versão.

O banco local contém os pedidos e as alterações feitas durante a execução. Guarde uma cópia antes de qualquer reinicialização se precisar preservar esses dados.
