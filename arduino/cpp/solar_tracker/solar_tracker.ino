#include <DHT.h>
#include <DHT_U.h>
#include <Adafruit_Sensor.h>

#include <Servo.h>

#define DHTPIN 2
#define DHTTYPE DHT22
DHT dht = DHT(DHTPIN, DHTTYPE);

Servo myservo;
const int DIFFERENCE_MARGIN = 25, RESISTANCE = 10000, MAX_V = 5.5;
int angle = 0, prL, prR, difference, bluetoothData;
float adc_value, voltage, current, power, humidity, temperature;

void setup() {
  // put your setup code here, to run once:
  Serial.begin(9600);
  dht.begin();
  myservo.attach(3);
  myservo.write(angle);
}

void loop() {
  // put your main code here, to run repeatedly:
  prR = analogRead(A0);
  prL = analogRead(A1);
  difference = prL - prR;

  adc_value = analogRead(A5);
  voltage = 2*(adc_value*MAX_V/1024.0);
  current = voltage/RESISTANCE;
  power = voltage*RESISTANCE;

  humidity = dht.readHumidity();
  temperature= dht.readTemperature();
  //Print temp and humidity values to serial monitor
  Serial.print("Humidity: ");Serial.print(humidity);
  Serial.print(" %, Temp: ");Serial.print(temperature);
  Serial.print(" Celsius, Power: ");Serial.print(power);
  Serial.print(" W, Light Intensity: ");Serial.print((prR+prL)/2.0);Serial.println(" Lux");

  if (difference > DIFFERENCE_MARGIN && angle < 176) {
    // the left photoresistor is recieving more light than the right photoresistor
    angle += 5;
  } else if (difference < (-1*DIFFERENCE_MARGIN) && angle > 4) {
    // the right photoresistor is recieving more light than the left photoresistor
    angle -= 5;
  }
  myservo.write(angle);
  delay(250);
}
