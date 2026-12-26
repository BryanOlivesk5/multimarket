// O navegador guarda a preferência de tema neste dispositivo.
const botaoTema = document.getElementById("tema");

// Atualiza as cores e o ícone do botão.
function aplicarTema(escuro) {
  document.body.classList.toggle("escuro", escuro);
  document.documentElement.classList.toggle("tema-escuro-inicial", escuro);
  botaoTema.querySelector('[data-tema-icone="lua"]').hidden = escuro;
  botaoTema.querySelector('[data-tema-icone="sol"]').hidden = !escuro;
  const ingles = document.documentElement.lang === "en-US";
  botaoTema.title = ingles ? (escuro ? "Use light theme" : "Use dark theme") : (escuro ? "Usar tema claro" : "Usar tema escuro");
  botaoTema.setAttribute("aria-label", botaoTema.title);
  localStorage.setItem("multimarket-tema", escuro ? "escuro" : "claro");
}

// Alterna o tema ao clicar.
botaoTema.addEventListener("click", () => {
  aplicarTema(!document.body.classList.contains("escuro"));
});

// Restaura a preferência, inclusive da versão anterior.
const temaSalvo = localStorage.getItem("multimarket-tema") ?? localStorage.getItem("mercado-ponto-tema");
aplicarTema(temaSalvo === "escuro");
