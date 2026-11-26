# 🌿⚡ BioVision AI — Agricultural Intelligence, Crop Rotation & Wildfire Surveillance Suite

[![Live Application](https://img.shields.io/badge/Live%20App-BioVision%20AI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://geodoc-biovision.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Google Gemini](https://img.shields.io/badge/AI%20Engine-Gemini%20Multimodal-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Edge IoT](https://img.shields.io/badge/Hardware-Arduino%20%2F%20ESP32-00979D?style=for-the-badge&logo=arduino&logoColor=white)](https://www.arduino.cc/)
[![Fork & Build](https://img.shields.io/badge/Open%20Frontier-Fork%20%26%20Upgrade-2EA44F?style=for-the-badge&logo=github&logoColor=white)](https://github.com/akilahstar-arch684/geodoc-biovision/fork)

> **🔥 Live Dashboard:** **[https://geodoc-biovision.streamlit.app](https://geodoc-biovision.streamlit.app)**  
> *No hardware plugged in? Flip on **Instant Demo Mode** and test live telemetry, wildfire smoke alerts, crop rotation logic, and AI plant diagnostics straight from your browser.*

---

## ⚡ Why This Project Exists (And Why It Hits Hard)
Most farm apps only look at pretty leaves or static weather forecasts. Most fire alarms only scream *after* smoke is already choking the sky. **BioVision AI** fuses **edge environmental telemetry**, **wildfire & gas surveillance**, **crop-rotation intelligence**, and **multimodal Gemini AI diagnostics** into one command center—built so it works on a desk prototype today and scales to real fields, FPO clusters, and forest perimeters tomorrow.

---

## 🔌 Circuit Schematics: Current Rig vs. Million-Dollar Full-Stack Rig

### 1. Current Prototype Circuit Display (Desk & Lab Rig)
A lean, practical hardware setup built to stream real sensor packets over USB Serial (`COM` / `ttyACM`)—with graceful cloud fallback when running on Streamlit Community Cloud without local ports.

```text
+---------------------------------------------------------------------------------+
|                         CURRENT PROTOTYPE CIRCUIT (TIER 1)                      |
+---------------------------------------------------------------------------------+
|                                                                                 |
|   [Capacitive Soil Moisture]                                                    |
|     ├── VCC  ------------------------------------------------> 5V (or 3.3V)     |
|     ├── GND  ------------------------------------------------> GND             |
|     └── AOUT ------------------------------------------------> A0 (Analog In)   |
|                                                                                 |
|   [MQ-Series Gas & Smoke Sensor (MQ-2 / MQ-135)]                                |
|     ├── VCC  ------------------------------------------------> 5V              |
|     ├── GND  ------------------------------------------------> GND             |
|     └── AOUT / DOUT -----------------------------------------> A1 / D2         |
|                                                                                 |
|   [DHT22 / BME280 Temp & Humidity Sensor]                                       |
|     ├── VCC  ------------------------------------------------> 3.3V / 5V       |
|     ├── GND  ------------------------------------------------> GND             |
|     └── DATA / SDA / SCL ------------------------------------> D4 / A4 / A5    |
|                                                                                 |
|   +-------------------------------------------------------------------------+   |
|   |                  ARDUINO UNO / ESP32 MICROCONTROLLER                   |   |
|   |   Reads ADC & digital/I2C sensors -> Formats telemetry packet -> USB    |   |
|   +-------------------------------------------------------------------------+   |
|                                      |                                          |
|                                      | USB Serial (115200 baud)                 |
|                                      v                                          |
|   [Laptop / Streamlit App] ---> Live Telemetry + Gemini AI + Instant Demo Mode  |
+---------------------------------------------------------------------------------+






+---------------------------------------------------------------------------------------------------+
|                   FULL-SCALE MILLION-DOLLAR SENSOR & EDGE TELEMETRY CIRCUIT                       |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|  [SOLAR + POWER SUBSYSTEM]          [SOIL & ROOT-ZONE BUS]          [PLANT PHYSIOLOGY SENSORS]    |
|   Solar Panel (20W-100W)              ├── Multi-Depth TDR Probe       ├── Leaf Wetness Sensor (ADC) |
|         |                             │    (10/30/60cm SDI-12)        ├── Sap Flow / Dendrometer    |
|         v                             ├── Soil NPK & pH (RS485/Modbus)│    (I2C / Analog)          |
|   MPPT Solar Charge Controller        ├── Soil EC & Salinity Probe    └── Canopy IR Radiometer      |
|         |                             └── Tensiometer (Matric Suction)     (MLX90614 / I2C)       |
|         v                                           |                                 |             |
|   LiFePO4 Battery Pack + BMS                        |                                 |             |
|         |                                           v                                 v             |
|         +-------------------------> [INDUSTRIAL EDGE CONTROLLER] <--------------------+             |
|                                      (ESP32-S3 / STM32 / Jetson Nano)                             |
|                                      • Isolated RS485 / SDI-12 / I2C / SPI / UART buses          |
|                                      • Watchdog timer + local SD/flash ring buffer                |
|                                                    ^  ^  ^                                        |
|         +------------------------------------------+  |  +-----------------------------------+     |
|         |                                             |                                      |     |
|  [MICRO-CLIMATE WEATHER ARRAY]         [WILDFIRE & AIR QUALITY ARRAY]       [VISION & BACKHAUL]   |
|   ├── Ultrasonic Anemometer (Wind)      ├── Laser PM1.0/PM2.5/PM10 (UART)   ├── LWIR Thermal + RGB  |
|   ├── PAR Pyranometer (Solar Flux)      ├── Multi-Gas Array (CO/CO2/NO2/O3) │    Edge Camera (CSI)  |
|   ├── SHT45/BME688 (Temp/RH/Press/VPD)  └── CH4 / VOC Gas Sensor (I2C/ADC)  ├── LoRaWAN / NB-IoT    |
|   └── Optical Rain Gauge (Pulse/UART)                                      │    Transceiver (SPI)  |
|                                                                            └── 4G LTE / Sat Link   |
+---------------------------------------------------------------------------------------------------+
                                                      |
                                                      v
                       [Cloud Ingestion -> Geospatial Map -> Gemini AI -> Alerts]


git clone [https://github.com/akilahstar-arch684/geodoc-biovision.git](https://github.com/akilahstar-arch684/geodoc-biovision.git)
cd geodoc-biovision
pip install -r requirements.txt
echo 'GEMINI_API_KEY = "your_api_key_here"' > .streamlit/secrets.toml
streamlit run app.py

## 🎯 Fun "Can You Beat BioVision AI?" Mini-Challenges
Think you can outsmart, out-design, or out-build the current rig? Pick a quest, fork the repo, and open a PR or drop a note in Issues:

1. **The "Zero-Hardware" Stress Test:** Break the Instant Demo Mode or find an edge case where simulated sensor telemetry produces a weird or contradictory crop/wildfire reading—and patch it cleanly.
2. **The 10-Second UI Glow-Up:** Redesign the dashboard layout or telemetry cards so they look even sharper, cleaner, and faster to scan on both desktop and mobile without losing any data.
3. **The Wildest Sensor Mashup:** Pick any two sensors from Tier 1 or Tier 2 (say, *leaf wetness + wind direction* or *PM2.5 + soil moisture*) and write a smart rule or alert logic that connects them in a way nobody else thought of.
4. **The Vernacular Speedrun:** Translate or localize a diagnostic summary or alert card into an Indian language (like Hindi, Odia, Bengali, or Marathi) so it actually sounds natural to a real farmer.
5. **The "Stump the AI" Prompt:** Craft a tricky agricultural + environmental scenario that forces the AI diagnostic flow to give a sharper, more grounded, or better-structured response.


## 🌌 Moonshot & "Wild Wavelength" Ideas (Future Lab)
What if we stop playing it safe and push **BioVision AI** into territory most farm/fire projects never even imagine? Here are the wildest moonshot concepts built to spark forks, experiments, and late-night engineering rabbit holes:

- **Acoustic Plant Distress ("Screaming Plants") Detector:** Ultrasonic/piezo contact sensors near stems or roots listening for high-frequency micro-cavitation clicks during severe water stress—cross-checked with moisture and canopy sensors so it never cries wolf.
- **Bio-Acoustic & Ecosystem Shift Radar:** Pairing smoke, gas, and particulate readings with sudden shifts in local acoustic or wildlife activity near forest edges or fields—because nature often reacts before human instruments catch the curve.
- **Wildfire Plume "Digital Twin" & Reverse Drift Tracing:** Combining wind speed, wind direction, temperature/humidity gradients, and gas/smoke spikes to estimate *where* smoke is drifting from and which zones could heat up next.
- **3-Season "Crop Time-Machine" (*Kharif → Rabi → Zaid*):** An interactive seasonal simulator where users can test rotation sequences and see hypothetical soil nutrient balance, water demand, and stress trade-offs before planting a single seed.
- **Self-Healing "Zombie Node" Protocol:** If a wire comes loose, a sensor isn't wired up yet, or a link drops, the pipeline automatically isolates the missing/unattached channel, flags honest confidence, and keeps the rest of the dashboard running smoothly.
- **Monsoon vs. Stubble-Season "Dual-Mode" Brain:** Shifting system priorities automatically between wet/sowing seasons (waterlogging, humidity, fungal pressure, crop rotation) and dry/post-harvest windows (heat stress, smoke/particulate spikes, fire-perimeter alerts).
- **"Red-Team / Break-My-App" Sandbox:** Inviting builders and reviewers to hunt down edge cases, contradictory sensor states, or Instant Demo Mode quirks—turning stress-testing into a sport instead of hiding rough edges.
