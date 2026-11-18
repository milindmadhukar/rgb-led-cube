// Lights a WS2812 chain on GPIO 4 in a slow colour cycle, dim, so a pin hunt can't overload anything.
// Each step prints over USB serial, so you can match what the LED shows against what was sent.
// The cube's LEDs take RGB order (the WS2812D-F8 datasheet says GRB); swap to NEO_GRB for a stock part.
#include <Adafruit_NeoPixel.h>

constexpr int DATA_PIN = 4;
constexpr int NUM_LEDS = 8;       // extra pixels are harmless with one LED attached
constexpr uint8_t LEVEL = 40;     // out of 255

Adafruit_NeoPixel strip(NUM_LEDS, DATA_PIN, NEO_RGB + NEO_KHZ800);

struct Step { const char *name; uint8_t r, g, b; };
constexpr Step STEPS[] = {
  {"RED", LEVEL, 0, 0}, {"GREEN", 0, LEVEL, 0}, {"BLUE", 0, 0, LEVEL},
  {"WHITE", LEVEL, LEVEL, LEVEL}, {"OFF", 0, 0, 0},
};

void setup() {
  Serial.begin(115200);
  strip.begin();
  strip.show();
}

void loop() {
  for (const Step &s : STEPS) {
    Serial.printf("sending %s on GPIO %d\n", s.name, DATA_PIN);
    strip.fill(strip.Color(s.r, s.g, s.b));
    strip.show();
    delay(1000);
  }
}
