// Atualiza o carrinho sem recarregar o catálogo ou deslocar a página.
const statusCarrinho = document.getElementById("carrinho-status");
if (statusCarrinho && window.fetch && window.FormData) {
  let fila = Promise.resolve();
  let temporizador;

  function mostrarStatus(mensagem, erro = false) {
    clearTimeout(temporizador);
    statusCarrinho.textContent = mensagem || "";
    statusCarrinho.classList.toggle("erro", erro);
    temporizador = setTimeout(() => { statusCarrinho.textContent = ""; }, 4000);
  }

  document.addEventListener("submit", (evento) => {
    const formulario = evento.target;
    if (!formulario.matches("[data-carrinho-form]")) return;
    evento.preventDefault();

    // Captura os dados antes de substituir os controles do carrinho.
    const endereco = formulario.action;
    const dados = new URLSearchParams(new FormData(formulario));
    const estavaNoCarrinho = Boolean(formulario.closest("#carrinho"));
    fila = fila.then(async () => {
      const resposta = await fetch(endereco, {
        method: "POST",
        headers: { "Accept": "application/json" },
        body: dados
      });
      if (!resposta.ok) throw new Error("Falha ao atualizar");
      const resultado = await resposta.json();
      const antigo = document.getElementById("carrinho");
      const trecho = document.createElement("template");
      trecho.innerHTML = resultado.html.trim();
      const novo = trecho.content.querySelector("#carrinho");
      if (!antigo || !novo) throw new Error("Carrinho indisponível");

      // Preserva o foco de teclado quando o controle ainda existe.
      const recuperarFoco = estavaNoCarrinho && antigo.contains(document.activeElement);
      antigo.replaceWith(novo);
      if (!resultado.erro) {
        novo.classList.add("carrinho-atualizado");
        novo.addEventListener("animationend", () => novo.classList.remove("carrinho-atualizado"), { once: true });
      }
      if (recuperarFoco) {
        const controle = Array.from(novo.querySelectorAll("form[data-carrinho-form]"))
          .find((form) => form.action === endereco)?.querySelector("input:not([type=hidden]), button:not([disabled])");
        if (controle) controle.focus({ preventScroll: true });
      }
      mostrarStatus(resultado.mensagem, resultado.erro);
    }).catch(() => {
      mostrarStatus(document.body.dataset.erroCarrinho, true);
    });
  });
}
