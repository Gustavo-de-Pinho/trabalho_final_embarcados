import React, { useState, useEffect, useRef } from "react";
import {
  View,
  Text,
  Button,
  FlatList,
  ScrollView,
  PanResponder,
  StyleSheet
} from "react-native";

import {
  buscarLimite,
  atualizarLimite,
  buscarLogs
} from "./api";

function SliderReal({
  value,
  minimumValue = 0,
  maximumValue = 1023,
  step = 1,
  onValueChange,
  activeColor = "#2196F3",
  trackColor = "#cccccc"
}) {
  const [larguraTrilha, setLarguraTrilha] = useState(0);
  const larguraRef = useRef(0);
  const propsRef = useRef({ value, minimumValue, maximumValue, step, onValueChange });

  propsRef.current = { value, minimumValue, maximumValue, step, onValueChange };

  function calcularValorPorX(x) {
    const largura = larguraRef.current;
    const { minimumValue: min, maximumValue: max, step: passo } = propsRef.current;

    if (largura <= 0) return min;

    const xLimitado = Math.max(0, Math.min(largura, x));
    const proporcao = xLimitado / largura;
    const bruto = min + proporcao * (max - min);
    const arredondado = Math.round(bruto / passo) * passo;

    return Math.max(min, Math.min(max, arredondado));
  }

  const panResponder = useRef(
    PanResponder.create({
      onStartShouldSetPanResponder: () => true,
      onMoveShouldSetPanResponder: () => true,
      onPanResponderGrant: (evt) => {
        const novoValor = calcularValorPorX(evt.nativeEvent.locationX);
        propsRef.current.onValueChange(novoValor);
      },
      onPanResponderMove: (evt) => {
        const novoValor = calcularValorPorX(evt.nativeEvent.locationX);
        propsRef.current.onValueChange(novoValor);
      }
    })
  ).current;

  const faixa = maximumValue - minimumValue;
  const proporcaoAtual = faixa > 0
    ? Math.max(0, Math.min(1, (value - minimumValue) / faixa))
    : 0;

  const tamanhoThumb = 22;
  const posicaoThumb = larguraTrilha > 0
    ? proporcaoAtual * (larguraTrilha - tamanhoThumb)
    : 0;

  return (
    <View
      style={styles.sliderArea}
      onLayout={(e) => {
        const w = e.nativeEvent.layout.width;
        larguraRef.current = w;
        setLarguraTrilha(w);
      }}
      {...panResponder.panHandlers}
    >
      <View style={[styles.track, { backgroundColor: trackColor }]}>
        <View
          style={[
            styles.fill,
            {
              width: `${proporcaoAtual * 100}%`,
              backgroundColor: activeColor
            }
          ]}
        />
      </View>

      <View
        pointerEvents="none"
        style={[
          styles.thumb,
          {
            width: tamanhoThumb,
            height: tamanhoThumb,
            borderRadius: tamanhoThumb / 2,
            backgroundColor: activeColor,
            left: posicaoThumb
          }
        ]}
      />
    </View>
  );
}

export default function App() {
  const [limite, setLimite] = useState(400);
  const [logs, setLogs] = useState([]);
  const [mensagem, setMensagem] = useState("");
  const [statusLogs, setStatusLogs] = useState("");

  async function carregarLimite() {
    try {
      const dados = await buscarLimite();
      if (dados && typeof dados.limite === "number") {
        setLimite(dados.limite);
      }
    } catch (erro) {
      setMensagem("Erro ao consultar o limite.");
    }
  }

  async function carregarLogs() {
    try {
      const dados = await buscarLogs();
      setLogs(Array.isArray(dados) ? dados : []);
      setStatusLogs(
        "Última atualização: " + new Date().toLocaleTimeString("pt-BR")
      );
    } catch (erro) {
      setStatusLogs("Erro de comunicação com o backend.");
    }
  }

  async function salvarLimite() {
    try {
      await atualizarLimite(limite);
      setMensagem("Limite salvo com sucesso!");
    } catch (erro) {
      setMensagem("Erro ao salvar o limite.");
    }
  }

  useEffect(() => {
    carregarLimite();
    carregarLogs();

    const intervalo = setInterval(carregarLogs, 5000);

    return () => clearInterval(intervalo);
  }, []);

  const ultimoLog = logs[0];

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.contentContainer}
    >
      <Text style={styles.titulo}>Alarme de Luminosidade</Text>

      <Text style={styles.subtitulo}>Configuração</Text>

      <Text style={styles.valor}>{limite}</Text>

      <SliderReal
        value={limite}
        minimumValue={0}
        maximumValue={1023}
        step={1}
        onValueChange={(valor) => {
          setLimite(valor);
          setMensagem("");
        }}
        activeColor="#2196F3"
        trackColor="#cccccc"
      />

      <View style={styles.escala}>
        <Text>0</Text>
        <Text>1023</Text>
      </View>

      <Button title="Salvar limite" onPress={salvarLimite} />

      <Text style={styles.mensagem}>{mensagem}</Text>

      <Text style={styles.subtitulo}>Última leitura</Text>

      {ultimoLog ? (
        <View style={styles.registro}>
          <Text>Luminosidade: {ultimoLog.luminosidade}</Text>
          <Text>Limite aplicado: {ultimoLog.limite}</Text>
          <Text
            style={{
              color: ultimoLog.alarmeAtivo ? "red" : "green",
              fontWeight: "bold"
            }}
          >
            {ultimoLog.alarmeAtivo
              ? "Atenção! Luminosidade baixa."
              : "Luminosidade normal."}
          </Text>
        </View>
      ) : (
        <Text>Nenhuma leitura disponível.</Text>
      )}

      <Text style={styles.subtitulo}>Histórico de leituras</Text>

      <Text style={styles.mensagem}>{statusLogs}</Text>

      <FlatList
        data={logs}
        keyExtractor={(item, index) =>
          item?.id != null ? String(item.id) : String(index)
        }
        scrollEnabled={false}
        ListEmptyComponent={
          <Text>Nenhum registro encontrado.</Text>
        }
        renderItem={({ item }) => (
          <View style={styles.registro}>
            <Text>Luminosidade: {item.luminosidade}</Text>
            <Text>Limite: {item.limite}</Text>
            <Text>
              Alarme: {item.alarmeAtivo ? "Ativado" : "Desativado"}
            </Text>
            <Text>{new Date(item.data).toLocaleString("pt-BR")}</Text>
          </View>
        )}
      />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#ffffff"
  },
  contentContainer: {
    padding: 20,
    paddingTop: 60,
    paddingBottom: 40
  },
  titulo: {
    fontSize: 24,
    fontWeight: "bold",
    marginBottom: 20
  },
  subtitulo: {
    fontSize: 18,
    fontWeight: "bold",
    marginTop: 20,
    marginBottom: 10
  },
  valor: {
    fontSize: 32,
    fontWeight: "bold",
    textAlign: "center",
    marginBottom: 8
  },
  sliderArea: {
    width: "100%",
    height: 40,
    justifyContent: "center",
    position: "relative"
  },
  track: {
    width: "100%",
    height: 8,
    borderRadius: 4,
    overflow: "hidden"
  },
  fill: {
    height: "100%"
  },
  thumb: {
    position: "absolute",
    elevation: 3
  },
  escala: {
    flexDirection: "row",
    justifyContent: "space-between",
    marginTop: 4,
    marginBottom: 15
  },
  mensagem: {
    marginVertical: 8,
    color: "#555555"
  },
  registro: {
    backgroundColor: "#eeeeee",
    padding: 12,
    borderRadius: 5,
    marginVertical: 5
  }
});