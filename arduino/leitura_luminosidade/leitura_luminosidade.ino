const int PINO_SENSOR = A0;
const unsigned long INTERVALO_MS = 2000;

void setup() {
  Serial.begin(9600);
}

void loop() {
  int leitura = analogRead(PINO_SENSOR);
  Serial.println(leitura);
  delay(INTERVALO_MS);
}
