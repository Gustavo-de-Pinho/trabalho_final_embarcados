#include <SoftwareSerial.h>

// Pinos
const int PINO_LDR = A0;
const int PINO_LED = 8;
const int PINO_BUZZER = 9;

// Comunicação com ESP8266
SoftwareSerial esp(2, 3); // RX, TX

// Configuração Wi-Fi
const char* SSID = "ANJO_DUDA";
const char* SENHA = "Duda1968";

// Configuração do alarme
int limite = 400;
int luminosidade = 0;
bool alarmeAtivo = false;
bool wifiConectado = false;

void setup() {
  Serial.begin(9600);
  esp.begin(9600);

  pinMode(PINO_LDR, INPUT);
  pinMode(PINO_LED, OUTPUT);
  pinMode(PINO_BUZZER, OUTPUT);

  digitalWrite(PINO_LED, LOW);

  conectarWifi();
}

void loop() {
  receberLimiteSerial();
  lerSensor();
  controlarAlarme();
  exibirDados();

  delay(500);
}

void receberLimiteSerial() {
  const char prefixo[] = "LIMITE:";
  const size_t tamanhoPrefixo = sizeof(prefixo) - 1;
  const size_t maxDigitos = 4;
  static char comando[sizeof(prefixo) + maxDigitos];
  static size_t tamanho = 0;
  static bool descartando = false;

  while (Serial.available() > 0) {
    char recebido = Serial.read();
    if (recebido == '\n') {
      comando[tamanho] = '\0';
      if (!descartando && tamanho > tamanhoPrefixo &&
          strncmp(comando, prefixo, tamanhoPrefixo) == 0 &&
          strspn(comando + tamanhoPrefixo, "0123456789") == tamanho - tamanhoPrefixo) {
        int novoLimite = atoi(comando + tamanhoPrefixo);
        if (novoLimite <= 1023) {
          limite = novoLimite;
        }
      }
      tamanho = 0;
      descartando = false;
    } else if (!descartando) {
      if (tamanho < sizeof(comando) - 1) {
        comando[tamanho++] = recebido;
      } else {
        descartando = true;
      }
    }
  }
}

// Leitura do sensor
void lerSensor() {
  luminosidade = analogRead(PINO_LDR);
}

// Controle dos atuadores
void controlarAlarme() {
  alarmeAtivo = luminosidade < limite;

  if (alarmeAtivo) {
    digitalWrite(PINO_LED, HIGH);
    tone(PINO_BUZZER, 1000);
  } else {
    digitalWrite(PINO_LED, LOW);
    noTone(PINO_BUZZER);
  }
}

// Exibição no Monitor Serial
void exibirDados() {
  Serial.print("Luminosidade: ");
  Serial.print(luminosidade);

  Serial.print(" | Limite: ");
  Serial.print(limite);

  Serial.print(" | Alarme: ");
  Serial.print(alarmeAtivo ? "ATIVADO" : "DESATIVADO");

  Serial.print(" | Wi-Fi inicial: ");
  Serial.println(wifiConectado ? "CONECTADO" : "DESCONECTADO");
}

// Envio de comandos AT
bool enviarComandoAT(const String& comando,
                     const char* resposta,
                     unsigned long timeout) {

  while (esp.available()) {
    esp.read();
  }

  esp.println(comando);

  esp.setTimeout(timeout);

  return esp.find(const_cast<char*>(resposta));
}

// Conexão Wi-Fi
void conectarWifi() {
  Serial.println("Testando ESP8266...");

  if (!enviarComandoAT("AT", "OK", 2000)) {
    Serial.println("ESP8266 nao respondeu.");
    return;
  }

  if (!enviarComandoAT("AT+CWMODE=1", "OK", 2000)) {
    Serial.println("Erro ao configurar ESP8266.");
    return;
  }

  Serial.println("Conectando ao Wi-Fi...");

  String comando = "AT+CWJAP=\"";
  comando += SSID;
  comando += "\",\"";
  comando += SENHA;
  comando += "\"";

  wifiConectado = enviarComandoAT(comando, "OK", 20000);

  if (wifiConectado) {
    Serial.println("Wi-Fi conectado!");
  } else {
    Serial.println("Falha na conexao Wi-Fi.");
  }
}
