// O link também abre uma página de atendimento quando o JavaScript está indisponível.
const dialogoAtendimento = document.getElementById("dialogo-atendimento");
if (dialogoAtendimento && typeof dialogoAtendimento.showModal === "function") {
  document.querySelectorAll("[data-abrir-atendimento]").forEach((link) => {
    link.addEventListener("click", (evento) => {
      evento.preventDefault();
      dialogoAtendimento.showModal();
    });
  });
  dialogoAtendimento.querySelector("[data-fechar-atendimento]").addEventListener("click", () => {
    dialogoAtendimento.close();
  });
  const formularioAtendimento = dialogoAtendimento.querySelector("[data-form-atendimento]");
  formularioAtendimento.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const statusAtendimento = formularioAtendimento.querySelector(".status-atendimento");
    const botao = formularioAtendimento.querySelector("button[type=submit]");
    botao.disabled = true;
    try {
      const resposta = await fetch(formularioAtendimento.action, {
        method: "POST",
        body: new FormData(formularioAtendimento),
        headers: { Accept: "application/json" }
      });
      const dados = await resposta.json();
      statusAtendimento.textContent = dados.mensagem;
      if (!dados.erro) formularioAtendimento.querySelector("select").disabled = true;
      else botao.disabled = false;
    } catch {
      statusAtendimento.textContent = document.body.dataset.erroAtendimento;
      botao.disabled = false;
    }
  });
  dialogoAtendimento.addEventListener("close", () => {
    formularioAtendimento.reset();
    formularioAtendimento.querySelector("select").disabled = false;
    formularioAtendimento.querySelector("button[type=submit]").disabled = false;
    formularioAtendimento.querySelector(".status-atendimento").textContent = "";
  });
}
