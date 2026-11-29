const API_URL = "http://192.168.1.100:3000";

export async function buscarLimite() {
  const resposta = await fetch(`${API_URL}/controle`);

  if (!resposta.ok) {
    throw new Error("Erro ao consultar limite");
  }

  return resposta.json();
}

export async function atualizarLimite(limite) {
  const resposta = await fetch(`${API_URL}/controle`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ limite })
  });

  if (!resposta.ok) {
    throw new Error("Erro ao atualizar limite");
  }
}

export async function buscarLogs() {
  const resposta = await fetch(`${API_URL}/logging`);

  if (!resposta.ok) {
    throw new Error("Erro ao consultar logs");
  }

  return resposta.json();
}