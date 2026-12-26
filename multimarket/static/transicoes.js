// A apresentação alterna as fotos automaticamente.
const apresentacao = document.querySelector("[data-fotos-compras]");
const movimentoReduzido = window.matchMedia("(prefers-reduced-motion: reduce)");
if (apresentacao) {
  const fotos = [...apresentacao.querySelectorAll("img")];
  let indice = 0;
  window.setInterval(() => {
    indice = (indice + 1) % fotos.length;
    fotos.forEach((foto, i) => {
      foto.classList.toggle("foto-ativa", i === indice);
      foto.setAttribute("aria-hidden", String(i !== indice));
    });
  }, 6000);
}

// A marca é lida no início do HTML da página seguinte, antes da pintura.
function marcarEntradaLateral(endereco, inversa = false) {
  if (movimentoReduzido.matches) return;
  try {
    const destino = new URL(endereco, location.href);
    const chave = inversa ? "multimarket-entrada-lateral-inversa" : "multimarket-entrada-lateral";
    sessionStorage.setItem(chave, destino.pathname + destino.search);
  } catch {}
}
document.querySelectorAll("form[data-transicao-catalogo], form[data-transicao-saida]").forEach((formulario) => {
  formulario.addEventListener("submit", async (evento) => {
    if (!window.fetch) return;
    evento.preventDefault();
    const botao = formulario.querySelector("button[type=submit]");
    if (botao.disabled) return;
    botao.disabled = true;
    try {
      const resposta = await fetch(formulario.action, { method: "POST", body: new FormData(formulario) });
      if (!resposta.ok || !resposta.redirected) throw new Error("Navegação indisponível");
      marcarEntradaLateral(resposta.url);
      window.location.assign(resposta.url);
    } catch {
      botao.disabled = false;
      const aviso = document.createElement("p");
      aviso.setAttribute("role", "alert");
      aviso.textContent = document.body.dataset.erroAtendimento;
      formulario.querySelector('[role="alert"]')?.remove();
      formulario.append(aviso);
    }
  });
});
document.querySelectorAll("a[data-transicao-catalogo]").forEach((link) => {
  link.addEventListener("click", (evento) => {
    if (evento.button === 0 && !evento.ctrlKey && !evento.metaKey && !evento.shiftKey && !evento.altKey) {
      marcarEntradaLateral(link.href);
    }
  });
});
document.querySelectorAll("a[data-transicao-volta]").forEach((link) => {
  link.addEventListener("click", (evento) => {
    if (evento.button === 0 && !evento.ctrlKey && !evento.metaKey && !evento.shiftKey && !evento.altKey) {
      marcarEntradaLateral(link.href, true);
    }
  });
});
function concluirEntradaLateral() {
  document.documentElement.classList.remove("entrada-lateral", "entrada-lateral-inversa");
}
document.querySelector("main")?.addEventListener("animationend", (evento) => {
  if (["deslizar-pagina", "deslizar-pagina-inversa"].includes(evento.animationName)) concluirEntradaLateral();
});
window.addEventListener("pageshow", (evento) => {
  if (evento.persisted) concluirEntradaLateral();
});

// Apresenta a seção institucional uma vez por sessão, se a pessoa não estiver interagindo.
const sobreNos = document.getElementById("sobre-nos");
if (sobreNos && !window.location.hash && !movimentoReduzido.matches) {
  let jaApresentado = false;
  try { jaApresentado = sessionStorage.getItem("multimarket-sobre-exibido") === "sim"; } catch {}
  if (!jaApresentado) {
    const interacoes = ["pointerdown", "keydown", "wheel", "touchstart", "scroll"];
    let temporizador;
    function cancelarRolagem() {
      window.clearTimeout(temporizador);
      interacoes.forEach((evento) => window.removeEventListener(evento, cancelarRolagem));
    }
    interacoes.forEach((evento) => window.addEventListener(evento, cancelarRolagem, { passive: true }));
    temporizador = window.setTimeout(() => {
      cancelarRolagem();
      if (document.hidden || document.activeElement?.matches("input, button, a, select, textarea, dialog")) return;
      try { sessionStorage.setItem("multimarket-sobre-exibido", "sim"); } catch {}
      sobreNos.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 18000);
  }
}
