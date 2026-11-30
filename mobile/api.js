import { Platform } from "react-native";

const porta = 8000;
const host = Platform.OS === "android" ? "10.0.2.2" : "127.0.0.1";
const API_URL = (
  process.env.EXPO_PUBLIC_API_URL?.trim() || `http://${host}:${porta}`
).replace(/\/+$/, "");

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