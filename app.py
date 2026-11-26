import streamlit as st
from PIL import Image
import json
import pandas as pd
from gtts import gTTS
import io
import qrcode
import base64
from datetime import datetime
import serial
from serial.tools import list_ports
import time
import requests
from urllib.parse import quote
from streamlit.errors import StreamlitSecretNotFoundError
from sensor_link import (
    append_sensor_sample,
    parse_sensor_line,
    read_sensor_sample_or_demo,
)

try:
    from google import genai as google_genai_sdk
except Exception:
    google_genai_sdk = None

try:
    import google.generativeai as genai
except Exception:
    genai = None

# Page configuration
st.set_page_config(
    page_title="BioVision AI // Agricultural Intelligence & Surveillance", 
    page_icon=None, 
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- PROFESSIONAL ENTERPRISE DARK UI STYLING ----------------
st.markdown("""
<style>
    .stApp {
        background-color: #0b0f17;
        color: #f1f5f9;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #111827;
        border: 1px solid #1f2937 !important;
        border-radius: 12px !important;
        padding: 20px;
    }
    .metric-card {
        background-color: #161e2e;
        border: 1px solid #1f2937;
        border-radius: 10px;
        padding: 18px;
        text-align: center;
    }
    .metric-label {
        color: #9ca3af;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .metric-number {
        font-size: 24px;
        font-weight: 700;
        color: #38bdf8;
        margin-top: 6px;
    }
    .section-title {
        font-size: 24px;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.02em;
        margin-bottom: 2px;
    }
    .section-subtitle {
        color: #9ca3af;
        font-size: 13px;
        margin-bottom: 20px;
    }
    .badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 12px;
        font-weight: 600;
        margin-right: 8px;
    }
    [data-testid="stSidebar"] {
        background-color: #070a10;
        border-right: 1px solid #1f2937;
    }
    .stButton>button {
        background-color: #0d9488;
        color: #ffffff;
        font-weight: 600;
        border: none;
        border-radius: 8px;
        padding: 10px 18px;
        transition: all 0.2s ease;
        width: 100%;
    }
    .stButton>button:hover {
        background-color: #0f766e;
    }
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Instant Demo Preset for rushed judges when toggled
DEMO_PRESET_REPORT = {
    "id": "SCN-2026-DEMO",
    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "sector": "Jharsuguda Field Node 1",
    "plantName": "Solanum tuberosum (Potato - Early Blight)",
    "healthStatus": "Critical Condition",
    "vitalityScore": 68,
    "confidence": 99.4,
    "pathogenVector": "Alternaria solani (Fungal Spore)",
    "morphology": "Concentric ring necrotic lesions observed on lower foliage, driven by high relative humidity and warm leaf surface temperatures. Early tissue breakdown detected.",
    "epidemiology": "Overwinters in infected crop debris. Conidia germinate rapidly under alternating wet/dry cycles at 24Â°Câ€“29Â°C with relative humidity exceeding 80%.",
    "yieldLossRisk": "25-35% tuber yield reduction if untreated within 48 hours",
    "immediateAction": "Isolate affected greenhouse sector immediately and halt overhead sprinkler irrigation.",
    "chemicalProtocol": "Apply Mancozeb 75% WP (2.0 g/L water) or Azoxystrobin 23% SC (1.0 mL/L) as a foliar spray.",
    "organicProtocol": "Foliar application of Bacillus subtilis bio-fungicide (5 g/L) or cold-pressed Neem oil (3 mL/L).",
    "diseaseHistory": ["Early blight", "Alternaria solani"],
}

# Initialize Session State
if 'captured_image' not in st.session_state:
    st.session_state['captured_image'] = None
if 'history' not in st.session_state:
    st.session_state['history'] = []
if 'live_gas' not in st.session_state:
    st.session_state['live_gas'] = None
if 'live_moisture' not in st.session_state:
    st.session_state['live_moisture'] = None
if 'sensor_connected' not in st.session_state:
    st.session_state['sensor_connected'] = False
if 'sensor_last_seen' not in st.session_state:
    st.session_state['sensor_last_seen'] = None
if 'sensor_history' not in st.session_state:
    st.session_state['sensor_history'] = []
if 'moisture_pct' not in st.session_state:
    st.session_state['moisture_pct'] = None
if st.session_state['sensor_last_seen'] is None:
    st.session_state['live_gas'] = None
    st.session_state['live_moisture'] = None
if 'active_report' not in st.session_state:
    st.session_state['active_report'] = None
if 'demo_sensor_simulation' not in st.session_state:
    st.session_state['demo_sensor_simulation'] = False
if 'sensor_fallback_reason' not in st.session_state:
    st.session_state['sensor_fallback_reason'] = None
if 'instant_demo_active' not in st.session_state:
    st.session_state['instant_demo_active'] = False
if 'weather_cache' not in st.session_state:
    st.session_state['weather_cache'] = None
if 'agronomy_plan' not in st.session_state:
    st.session_state['agronomy_plan'] = None


@st.cache_data(ttl=900)
def get_weather_snapshot(location):
    """Fetch a current weather and short forecast snapshot with an offline fallback."""
    location = (location or "Jharsuguda, Odisha").strip()
    url = f"https://wttr.in/{quote(location)}?format=j1"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        current = data["current_condition"][0]
        forecast = []
        for day in data.get("weather", [])[:3]:
            hourly = day.get("hourly", [])
            rain_chances = [
                int(hour.get("chanceofrain", 0))
                for hour in hourly
                if str(hour.get("chanceofrain", "0")).isdigit()
            ]
            forecast.append({
                "date": day.get("date", ""),
                "min_c": int(day.get("mintempC", current["temp_C"])),
                "max_c": int(day.get("maxtempC", current["temp_C"])),
                "rain_chance": max(rain_chances, default=0),
                "condition": day.get("hourly", [{}])[4].get(
                    "weatherDesc", [{"value": "Mixed conditions"}]
                )[0].get("value", "Mixed conditions"),
            })
        return {
            "location": location,
            "temperature_c": int(current["temp_C"]),
            "humidity_pct": int(current["humidity"]),
            "condition": current["weatherDesc"][0]["value"],
            "rainfall_outlook": max(
                (day["rain_chance"] for day in forecast),
                default=0,
            ),
            "forecast": forecast,
            "source": "live",
        }
    except Exception:
        month = datetime.now().month
        if 3 <= month <= 5:
            season = "Summer / Zaid"
            temp, humidity, rain = 34, 55, 20
        elif 6 <= month <= 10:
            season = "Monsoon / Kharif"
            temp, humidity, rain = 29, 82, 70
        else:
            season = "Winter / Rabi"
            temp, humidity, rain = 23, 62, 20
        forecast = [
            {"date": "Seasonal estimate", "min_c": temp - 4, "max_c": temp + 3,
             "rain_chance": rain, "condition": "Offline seasonal estimate"}
        ]
        return {
            "location": location,
            "temperature_c": temp,
            "humidity_pct": humidity,
            "condition": "Offline seasonal estimate",
            "rainfall_outlook": rain,
            "forecast": forecast,
            "season": season,
            "source": "offline fallback",
        }


def detect_crop_family(plant_name):
    name = (plant_name or "").lower()
    if any(word in name for word in ("tomato", "potato", "pepper", "eggplant", "solanum")):
        return "Solanaceae"
    if any(word in name for word in ("rice", "wheat", "maize", "millet", "barley")):
        return "Cereal"
    if any(word in name for word in ("bean", "pea", "lentil", "chickpea", "groundnut")):
        return "Legume"
    if any(word in name for word in ("cabbage", "mustard", "broccoli", "cauliflower")):
        return "Brassicaceae"
    return "General crop"


def build_agronomy_plan(report):
    """Combine live soil/gas readings, weather, crop identity, and disease history."""
    weather = get_weather_snapshot(st.session_state.get("user_location", "Jharsuguda, Odisha"))
    moisture_pct = st.session_state.get("moisture_pct")
    moisture_raw = st.session_state.get("live_moisture")
    gas_raw = st.session_state.get("live_gas")
    temp = weather["temperature_c"]
    humidity = weather["humidity_pct"]
    rain = weather["rainfall_outlook"]

    if moisture_pct is not None:
        moisture_text = f"{moisture_pct}% calibrated soil moisture"
    elif moisture_raw is not None:
        moisture_text = f"uncalibrated soil moisture ADC {moisture_raw}; calibration is required"
    else:
        moisture_pct = 50
        moisture_text = "no soil sensor reading; using a neutral 50% planning assumption"

    air_note = "Gas/Air level is not available."
    if gas_raw is not None:
        air_note = "Gas/Air sensor is elevated and needs ventilation." if gas_raw >= 400 else "Gas/Air sensor is within the local low-reading range."

    plant_name = report.get("plantName", "Unknown crop")
    family = detect_crop_family(plant_name)
    month = datetime.now().month
    if 3 <= month <= 5:
        season = "Zaid / summer"
    elif 6 <= month <= 10:
        season = "Kharif / monsoon"
    else:
        season = "Rabi / cool season"

    irrigation_en = []
    irrigation_hi = []
    if moisture_pct < 30:
        if rain >= 55:
            irrigation_en.append("The soil is dry, but rain is likely. Delay irrigation for the next six hours, then recheck the calibrated moisture.")
            irrigation_hi.append("मिट्टी सूखी है, लेकिन बारिश की संभावना है। अगले छह घंटे सिंचाई रोकें, फिर calibrated moisture फिर से जांचें।")
        else:
            irrigation_en.append("Irrigate early morning, ideally between 6 and 8 a.m., applying a moderate root-zone amount instead of frequent surface watering.")
            irrigation_hi.append("सुबह करीब छह से आठ बजे सिंचाई करें और अक्सर ऊपर से हल्का पानी देने के बजाय गहरी जड़-क्षेत्र सिंचाई दें।")
    elif moisture_pct > 75:
        irrigation_en.append("Do not add water now. The soil is already wet, so improve drainage and watch for root or fungal stress.")
        irrigation_hi.append("अभी पानी न दें। मिट्टी पहले से गीली है, इसलिए drainage सुधारें और जड़ तथा fungal stress पर नजर रखें।")
    else:
        irrigation_en.append("Maintain a moderate soil moisture level and irrigate only after the reading moves near the crop's lower threshold.")
        irrigation_hi.append("मिट्टी की moisture मध्यम रखें और reading lower threshold के पास आने पर ही सिंचाई करें।")

    if temp >= 32:
        irrigation_en.append("At temperatures above 32 degrees Celsius, provide afternoon shade and reduce heat stress around the canopy.")
        irrigation_hi.append("32 डिग्री सेल्सियस से अधिक तापमान पर दोपहर की छाया दें और canopy के आसपास heat stress कम करें।")
    elif temp <= 18:
        irrigation_en.append("Use the cool-period schedule and avoid cold evening irrigation.")
        irrigation_hi.append("ठंडे मौसम का schedule रखें और शाम को ठंडा पानी देने से बचें।")

    if humidity >= 80:
        irrigation_en.append("High humidity raises disease risk; improve airflow, avoid overhead watering, and inspect lower leaves.")
        irrigation_hi.append("अधिक humidity disease risk बढ़ाती है। हवा का flow सुधारें, ऊपर से पानी न डालें और नीचे की पत्तियां देखें।")
    elif humidity <= 40:
        irrigation_en.append("Low humidity may increase water loss; add mulch and prefer morning irrigation.")
        irrigation_hi.append("कम humidity से पानी की loss बढ़ सकती है। Mulch डालें और सुबह सिंचाई को प्राथमिकता दें।")

    nutrient_en = "Review balanced nitrogen, phosphorus, potassium, calcium, and micronutrients through soil testing; do not apply fertilizer blindly."
    nutrient_hi = "Balanced nitrogen, phosphorus, potassium, calcium और micronutrients का soil-test आधार पर उपयोग करें; अनुमान से fertilizer न डालें।"
    if family == "Solanaceae":
        nutrient_en = "For the Solanaceae crop, favor a balanced vegetative-to-fruit nutrient plan, add potassium during fruiting, maintain calcium, and avoid excess nitrogen that produces lush, disease-prone growth."
        nutrient_hi = "Solanaceae फसल के लिए vegetation से fruit तक balanced nutrition दें, fruiting में potassium बढ़ाएं, calcium बनाए रखें और अधिक nitrogen से बचें जो disease-prone पत्तियां पैदा कर सकती है।"

    sun_en = "Provide bright morning sunlight and filtered protection during severe afternoon heat."
    sun_hi = "सुबह की तेज रोशनी दें और severe afternoon heat में हल्की shade या filtered protection दें।"

    history_text = " ".join(str(item) for item in report.get("diseaseHistory", [])).lower()
    disease_history = history_text or str(report.get("pathogenVector", "")).lower()

    if family == "Solanaceae":
        crops = [
            ("Green gram / Moong (मूंग)", "A nitrogen-fixing legume that breaks Solanaceae nutrient and disease cycles and improves soil organic matter."),
            ("Pigeon pea / Arhar (अरहर)", "A deep-rooted legume that improves nitrogen availability and disrupts repeated Solanaceae pathogen carryover."),
            ("Cowpea / Lobia (लोबिया)", "A fast-restoring legume that supports soil nitrogen and adds ground cover."),
        ]
    elif family == "Brassicaceae":
        crops = [
            ("Legume such as chickpea or lentil", "It fixes nitrogen after a brassica crop and avoids repeated brassica pest and disease pressure."),
            ("Maize / Makka", "A cereal that diversifies the crop family and uses residual nutrients differently."),
        ]
    elif family == "Cereal":
        crops = [
            ("Legume such as soybean or moong", "It restores nitrogen and breaks cereal pest and disease cycles."),
            ("Groundnut / Moongphali", "A legume option that improves nitrogen and soil cover."),
        ]
    else:
        crops = [
            ("Legume crop such as moong or cowpea", "A nitrogen-fixing rotation crop that improves soil structure and breaks disease cycles."),
            ("Millet or maize", "A contrasting cereal family that interrupts host-specific pathogens and spreads seasonal risk."),
        ]

    if "fungal" in disease_history or "blight" in disease_history or "alternaria" in disease_history:
        crops.append(("Sesame / Til (तिल)", "A diversified rotation option that reduces continuous host debris and gives soil a break from the diagnosed disease family."))

    rotation_en = " | ".join(f"{name}: {reason}" for name, reason in crops)
    rotation_hi = " | ".join(
        f"{name}: {reason}"
        for name, reason in [
            ("मूंग / Green gram", "यह nitrogen fixing legume है। यह Solanaceae crop cycle को break करती है और soil organic matter बढ़ाती है।"),
            ("अरहर / Pigeon pea", "यह deep-rooted legume है। यह soil nitrogen सुधारती है और repeated pathogen carryover कम करती है।"),
            ("लोबिया / Cowpea", "यह fast-growing legume है और nitrogen restoration के साथ soil cover देती है।"),
        ]
    ) if family == "Solanaceae" else "फसल का family बदलकर legume, cereal या oilseed rotation चुनें। इससे soil nutrients, pests और diseases में diversity बनी रहती है।"

    english = (
        f"Weather-Aware Growth Advice for {plant_name}. "
        f"The current conditions are {temp} degrees Celsius, {humidity} percent humidity, with a {rain} percent rainfall outlook. "
        f"Soil status is {moisture_text}. {air_note} "
        + " ".join(irrigation_en)
        + f" Sunlight: {sun_en} Nutrition: {nutrient_en}"
    )
    hindi = (
        f"{plant_name} के लिए मौसम-आधारित growth advice. "
        f"अभी तापमान {temp} डिग्री सेल्सियस, humidity {humidity} प्रतिशत है और rainfall outlook {rain} प्रतिशत है। "
        f"Mitti ki sthiti: {moisture_text}. {('Gas/Air sensor elevated hai.' if gas_raw is not None and gas_raw >= 400 else 'Gas/Air sensor low-reading range mein hai.' if gas_raw is not None else 'Gas/Air level available nahi hai.') } "
        + " ".join(irrigation_hi)
        + f" Sunlight: {sun_hi} पोषण: {nutrient_hi}"
    )
    crop_advice_en = (
        f"Next-crop rotation for the upcoming {season} season. "
        f"After {family}, the strongest choices are: {rotation_en} "
        "Avoid planting another heavy-feeding crop from the same family in the same soil until a soil test and at least one restorative legume season are completed."
    )
    crop_advice_hi = (
        f"आने वाले {season} season के लिए next-crop rotation. "
        f"{plant_name} के बाद: {rotation_hi} "
        "एक ही family की heavy-feeding फसल दोबारा न लगाएं; पहले soil test लें और कम से कम एक restorative legume season पूरा करें."
    )

    return {
        "weather": weather,
        "moisture_text": moisture_text,
        "air_note": air_note,
        "irrigation_en": irrigation_en,
        "irrigation_hi": irrigation_hi,
        "sun_en": sun_en,
        "sun_hi": sun_hi,
        "nutrient_en": nutrient_en,
        "nutrient_hi": nutrient_hi,
        "season": season,
        "family": family,
        "rotation_en": crops,
        "rotation_hi": crop_advice_hi,
        "english_narration": english,
        "hindi_narration": hindi,
        "crop_advice_en": crop_advice_en,
        "crop_advice_hi": crop_advice_hi,
    }


@st.cache_data(ttl=3600)
def text_to_speech(text, language):
    try:
        speech = gTTS(text=text, lang=language, slow=False)
        fp = io.BytesIO()
        speech.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None

def read_sensor_sample(port, timeout_seconds=6):
    invalid_lines = 0
    deadline = time.monotonic() + timeout_seconds
    with serial.Serial(port, 9600, timeout=0.5) as connection:
        while time.monotonic() < deadline:
            line = connection.readline()
            if not line:
                continue
            try:
                return parse_sensor_line(line), invalid_lines
            except ValueError:
                invalid_lines += 1
    raise TimeoutError(
        f"No valid JSON sensor packet received from {port} within "
        f"{timeout_seconds} seconds ({invalid_lines} invalid lines)."
    )


def read_and_store_sensor_sample(port):
    sample, invalid_lines, simulated, fallback_reason = read_sensor_sample_or_demo(
        read_sensor_sample, port.strip()
    )
    st.session_state['demo_sensor_simulation'] = simulated or st.session_state.get(
        "instant_demo_mode", False
    )
    st.session_state['sensor_fallback_reason'] = fallback_reason
    received_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state['live_moisture'] = sample['moisture_raw']
    st.session_state['live_gas'] = sample['mq4_raw']
    st.session_state['sensor_connected'] = not simulated
    st.session_state['sensor_last_seen'] = received_at
    st.session_state['sensor_history'] = append_sensor_sample(
        st.session_state['sensor_history'],
        sample,
        received_at,
    )
    return sample, invalid_lines


# Helper to generate QR code as base64 image
def generate_qr_code(data_string):
    qr = qrcode.QRCode(version=1, box_size=5, border=2)
    qr.add_data(data_string)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()


def _extract_text_from_response(response):
    if hasattr(response, "text") and response.text:
        return response.text
    if hasattr(response, "candidates") and response.candidates:
        candidate = response.candidates[0]
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", []) if content else []
        text_parts = []
        for part in parts:
            if hasattr(part, "text") and part.text:
                text_parts.append(part.text)
        if text_parts:
            return "".join(text_parts)
    return str(response)


def _clean_json_text(raw_text):
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start:end + 1]
    return cleaned.strip()


def run_plant_diagnosis(api_key, image, prompt):
    last_error = None
    model_names = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-3.6-flash"]

    if google_genai_sdk is not None:
        for model_name in model_names:
            try:
                client = google_genai_sdk.Client(api_key=api_key)
                response = client.models.generate_content(model=model_name, contents=[prompt, image])
                return {"ok": True, "sdk": "google.genai", "model": model_name, "text": _extract_text_from_response(response)}
            except Exception as exc:
                last_error = exc

    if genai is not None:
        for model_name in model_names:
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(model_name)
                response = model.generate_content([prompt, image])
                return {"ok": True, "sdk": "google.generativeai", "model": model_name, "text": _extract_text_from_response(response)}
            except Exception as exc:
                last_error = exc

    if last_error is not None:
        raise RuntimeError(f"Gemini diagnosis failed: {last_error}")
    raise RuntimeError("Gemini diagnosis failed: no available SDK or model.")


def test_gemini_connection(api_key, prompt="Reply with 'OK' only."):
    errors = []
    for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-3.6-flash"]:
        try:
            if google_genai_sdk is not None:
                client = google_genai_sdk.Client(api_key=api_key)
                response = client.models.generate_content(model=model_name, contents=prompt)
                return {"ok": True, "sdk": "google.genai", "model": model_name, "text": _extract_text_from_response(response)}
        except Exception as exc:
            errors.append(f"{model_name} via google.genai: {exc}")

        try:
            if genai is not None:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(prompt)
                return {"ok": True, "sdk": "google.generativeai", "model": model_name, "text": _extract_text_from_response(response)}
        except Exception as exc:
            errors.append(f"{model_name} via google.generativeai: {exc}")

    return {"ok": False, "errors": errors}


def get_configured_api_key():
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except StreamlitSecretNotFoundError:
        return ""


# ---------------- SIDEBAR NAVIGATION ----------------
with st.sidebar:
    st.markdown("## BioVision AI")
    st.caption("Agricultural Surveillance Suite")
    st.divider()
    
    nav_selection = st.radio(
        "NAVIGATION", 
        [
            "Overview", 
            "Diagnosis", 
            "History",
            "Climate", 
            "Sensors", 
            "Reports"
        ],
        label_visibility="collapsed"
    )
    
    st.divider()
    
    st.markdown("#### **Exhibition Controls**")
    instant_demo_mode = st.toggle(
        "Instant Demo Mode",
        value=False,
        key="instant_demo_mode",
        help="Uses the demo diagnosis and simulated sensor telemetry.",
    )
    if instant_demo_mode:
        st.session_state['demo_sensor_simulation'] = True
        if st.session_state['live_moisture'] is None:
            st.session_state['live_moisture'] = 618
        if st.session_state['live_gas'] is None:
            st.session_state['live_gas'] = 286
        if st.session_state['moisture_pct'] is None:
            st.session_state['moisture_pct'] = 63
        if not st.session_state['sensor_last_seen']:
            st.session_state['sensor_last_seen'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        st.session_state['sensor_connected'] = True
    elif st.session_state.get('instant_demo_active', False):
        st.session_state['live_moisture'] = None
        st.session_state['live_gas'] = None
        st.session_state['moisture_pct'] = None
        st.session_state['sensor_last_seen'] = None
        st.session_state['sensor_connected'] = False
        st.session_state['demo_sensor_simulation'] = False
        st.session_state['sensor_fallback_reason'] = None
    st.session_state['instant_demo_active'] = instant_demo_mode
    
    st.divider()
    st.markdown("#### **System Configuration**")
    api_key = st.text_input(
        "Gemini API Key",
        value=get_configured_api_key(),
        type="password",
        help="Google AI Studio API Key (or set GEMINI_API_KEY in Streamlit Cloud Secrets)",
    )
    user_location = st.text_input(
        "Field Station / Region",
        value="Jharsuguda, Odisha",
        key="field_location",
    )
    st.session_state["user_location"] = user_location

# Render clinical pathology report
def render_clinical_report(d):
    status = d.get('healthStatus', 'Healthy')
    badge_color = "#ef4444" if "Critical" in status else ("#f59e0b" if "Attention" in status else "#22c55e")
    
    st.markdown(f"### {d.get('plantName')}")
    st.markdown(
        f'<span class="badge" style="background-color: {badge_color}22; color: {badge_color}; border: 1px solid {badge_color};">{status}</span>'
        f'<span class="badge" style="background-color: #38bdf822; color: #38bdf8; border: 1px solid #38bdf8;">Confidence: {d.get("confidence")}%</span>'
        f'<span class="badge" style="background-color: #a78bfa22; color: #a78bfa; border: 1px solid #a78bfa;">Vitality: {d.get("vitalityScore")}/100</span>',
        unsafe_allow_html=True
    )
    st.write("")

    st.markdown("#### Bilingual Diagnosis Narration")
    diagnosis_en = (
        f"The specimen is {d.get('plantName')}. The current health status is {status}. "
        f"The estimated visual vitality is {d.get('vitalityScore')} out of 100, with "
        f"{d.get('confidence')} percent stated confidence. "
        f"The probable cause is {d.get('pathogenVector')}. "
        f"{d.get('diagnosis', d.get('morphology', 'The visible symptoms require continued field inspection.'))}"
    )
    status_hi = {
        "Healthy": "स्वस्थ",
        "Attention Needed": "ध्यान आवश्यक",
        "Critical Condition": "गंभीर स्थिति",
        "Unable to assess": "मूल्यांकन संभव नहीं",
    }.get(status, "मूल्यांकन आवश्यक")
    diagnosis_hi = (
        f"यह specimen {d.get('plantName')} की है। इसकी मौजूदा स्वास्थ्य स्थिति {status_hi} है। "
        f"Visual vitality का अनुमान 100 में से {d.get('vitalityScore')} है और stated confidence "
        f"{d.get('confidence')} प्रतिशत है। संभावित कारण {d.get('pathogenVector')} हो सकता है। "
        f"यह केवल visual assessment है और अंतिम पुष्टि के लिए local plant expert या परीक्षण करें।"
    )
    dn1, dn2 = st.columns(2)
    with dn1:
        st.markdown("**English**")
        st.write(diagnosis_en)
    with dn2:
        st.markdown("**Hindi / हिंदी**")
        st.write(diagnosis_hi)
    
    st.markdown(f"**Pathogen Vector:** `{d.get('pathogenVector')}`")
    st.markdown(f"**Projected Yield Risk:** :orange[{d.get('yieldLossRisk')}]")
    
    st.divider()
    
    st.markdown("#### Cellular & Symptomatic Morphology")
    st.write(d.get('morphology', d.get('diagnosis', '')))
    
    st.markdown("#### Epidemiology & Environmental Triggers")
    st.write(d.get('epidemiology', 'Evaluated against ambient humidity and temperature parameters.'))
    
    st.divider()
    st.markdown("#### Clinical Agronomic Prescription")
    
    tab1, tab2, tab3 = st.tabs(["1. Immediate Action", "2. Chemical Protocol", "3. Organic / Biological"])
    with tab1:
        st.info(d.get('immediateAction', 'Isolate affected foliage and regulate canopy airflow.'))
    with tab2:
        st.warning(d.get('chemicalProtocol', 'Consult regional dosage guidelines.'))
    with tab3:
        st.success(d.get('organicProtocol', 'Apply bio-fungicide or neem-based foliar barrier.'))

    st.divider()
    st.markdown("#### Weather-Aware Growth Optimizer")
    plan = build_agronomy_plan(d)
    st.session_state["agronomy_plan"] = plan
    weather = plan["weather"]
    wc1, wc2, wc3, wc4 = st.columns(4)
    wc1.metric("Temperature / तापमान", f"{weather['temperature_c']}°C")
    wc2.metric("Humidity / आर्द्रता", f"{weather['humidity_pct']}%")
    wc3.metric("Rainfall Outlook / बारिश संभावना", f"{weather['rainfall_outlook']}%")
    wc4.metric("Weather Source / स्रोत", weather["source"].title())

    growth_en, growth_hi = st.tabs(["English Growth Advice", "Hindi Growth Advice"])
    with growth_en:
        st.markdown("**Irrigation, sunlight, and nutrients**")
        st.write(plan["english_narration"])
        st.markdown("**Next-crop rotation**")
        st.write(plan["crop_advice_en"])
    with growth_hi:
        st.markdown("**सिंचाई, धूप और पोषण**")
        st.write(plan["hindi_narration"])
        st.markdown("**अगली फसल का चक्र**")
        st.write(plan["crop_advice_hi"])

    st.divider()
    st.markdown("#### Bilingual Spoken Advisory")
    audio_en = text_to_speech(
        plan["english_narration"] + " " + plan["crop_advice_en"],
        "en",
    )
    audio_hi = text_to_speech(
        plan["hindi_narration"] + " " + plan["crop_advice_hi"],
        "hi",
    )
    ac1, ac2 = st.columns(2)
    with ac1:
        st.caption("English voice / अंग्रेज़ी आवाज़")
        if audio_en:
            st.audio(audio_en, format="audio/mp3")
        else:
            st.warning("English audio unavailable; text remains available.")
    with ac2:
        st.caption("Hindi voice / हिंदी आवाज़")
        if audio_hi:
            st.audio(audio_hi, format="audio/mp3")
        else:
            st.warning("Hindi audio unavailable; text remains available.")
        
    # QR Code for easy sharing
    st.divider()
    st.markdown("#### Mobile Diagnostic Share (QR)")
    qr_data = f"BioVision AI Report - {d.get('id')} | Plant: {d.get('plantName')} | Status: {status} | Risk: {d.get('yieldLossRisk')}"
    qr_b64 = generate_qr_code(qr_data)
    st.markdown(
        f'<div style="text-align: center;"><img src="data:image/png;base64,{qr_b64}" width="140" style="border-radius: 8px; border: 2px solid #374151;"></div>',
        unsafe_allow_html=True
    )
    st.caption("Scan with mobile device for instant field report download.")

# ---------------- PAGE 1: OVERVIEW ----------------
if nav_selection == "Overview":
    st.markdown('<div class="section-title">Command Center & Wildfire Monitor</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Real-time agricultural telemetry and atmospheric smoke surveillance</div>', unsafe_allow_html=True)
    if st.session_state.pop("overview_sensor_notice", False):
        st.success("Latest sensor readings updated.")
    
    gas_val = st.session_state['live_gas']
    moisture_val = st.session_state['live_moisture']
    
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            gas_display = gas_val if gas_val is not None else "Not connected"
            st.markdown(f'<div class="metric-card"><div class="metric-label">Gas Sensor (raw)</div><div class="metric-number">{gas_display}</div></div>', unsafe_allow_html=True)
        with c2:
            latest_score = st.session_state["history"][0]["vitalityScore"] if st.session_state["history"] else "Not assessed"
            st.markdown(f'<div class="metric-card"><div class="metric-label">Crop Vitality Index</div><div class="metric-number">{latest_score}{'%' if isinstance(latest_score, int) else ''}</div></div>', unsafe_allow_html=True)
        with c3:
            moisture_display = moisture_val if moisture_val is not None else "Not connected"
            st.markdown(f'<div class="metric-card"><div class="metric-label">Moisture Sensor (raw)</div><div class="metric-number">{moisture_display}</div></div>', unsafe_allow_html=True)
        with c4:
            link_status = "Connected" if st.session_state['sensor_connected'] else "Disconnected"
            st.markdown(f'<div class="metric-card"><div class="metric-label">Hardware Link</div><div class="metric-number">{link_status}</div></div>', unsafe_allow_html=True)
            
    with st.container(border=True):
        st.subheader("Atmospheric Wildfire & Smoke Sensor Telemetry")
        if st.session_state['sensor_last_seen']:
            st.write(f"Last valid sensor packet received: {st.session_state['sensor_last_seen']}. Gas values are raw ADC counts, not PPM.")
        else:
            st.info("No sensor packet received yet. Connect the Arduino and read a sample below.")
        overview_port, overview_read = st.columns([2, 1])
        sensor_port = overview_port.text_input(
            "Serial port",
            value="",
            placeholder="e.g. COM4 or /dev/ttyACM0",
            key="sensor_port",
        )
        if overview_read.button("Read sensor sample"):
            try:
                sample, invalid_lines = read_and_store_sensor_sample(sensor_port)
                st.success(
                    f"Updated readings: soil moisture {sample['moisture_raw']}, "
                    f"MQ-4 gas {sample['mq4_raw']} (raw ADC counts)."
                )
                if st.session_state.get("sensor_fallback_reason"):
                    st.caption(
                        "No serial device was available; simulated telemetry is active. "
                        + st.session_state["sensor_fallback_reason"]
                    )
                if invalid_lines:
                    st.caption(f"Ignored {invalid_lines} invalid serial line(s).")
                st.session_state["overview_sensor_notice"] = True
                st.rerun()
            except (serial.SerialException, OSError, TimeoutError, ValueError) as exc:
                st.session_state['sensor_connected'] = False
                st.error(f"Sensor read failed on {sensor_port}: {exc}")

# ---------------- PAGE 2: DIAGNOSIS ----------------
elif nav_selection == "Diagnosis":
    st.markdown('<div class="section-title">Plant Pathology Diagnosis</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Upload or capture crop specimen imagery for high-precision clinical analysis</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1.35], gap="large")
    
    with col1:
        with st.container(border=True):
            st.subheader("Specimen Input")
            input_mode = st.radio("Source", ["Upload File", "Live Camera Capture"], horizontal=True, label_visibility="collapsed")
            
            raw_image = None
            if "Camera" in input_mode:
                cam_file = st.camera_input("Capture leaf specimen")
                if cam_file:
                    raw_image = Image.open(cam_file)
            else:
                up_file = st.file_uploader("Select leaf image", type=["jpg", "jpeg", "png"])
                if up_file:
                    raw_image = Image.open(up_file)
                    
            if raw_image is not None:
                img_rgb = raw_image.convert("RGB")
                img_rgb.thumbnail((800, 800))
                st.session_state['captured_image'] = img_rgb
                st.image(img_rgb, caption="Loaded Specimen Node", use_container_width=True)
                
            voice_dialect = st.selectbox("Audio Readout Language", ["English (US)", "Hindi (India)"])

            if api_key:
                if st.button("Test Gemini Connection"):
                    with st.spinner("Testing Gemini connection..."):
                        result = test_gemini_connection(api_key)
                        if result["ok"]:
                            st.success(f"Gemini connection works via {result['sdk']} on model {result['model']}.")
                        else:
                            st.error("Gemini connection failed. Check your API key, billing/quota, and model access.\n\nDetails: " + " | ".join(result["errors"]))

            if st.button("Run Clinical Diagnosis"):
                if instant_demo_mode:
                    st.session_state['active_report'] = DEMO_PRESET_REPORT
                    if not any(
                        report.get("id") == DEMO_PRESET_REPORT["id"]
                        for report in st.session_state['history']
                    ):
                        st.session_state['history'].insert(0, DEMO_PRESET_REPORT)
                    demo_plan = build_agronomy_plan(DEMO_PRESET_REPORT)
                    st.session_state['agronomy_plan'] = demo_plan
                    if 'Hindi' in voice_dialect:
                        demo_speech = demo_plan["hindi_narration"] + " " + demo_plan["crop_advice_hi"]
                        demo_language = "hi"
                    else:
                        demo_speech = demo_plan["english_narration"] + " " + demo_plan["crop_advice_en"]
                        demo_language = "en"
                    st.session_state['audio_bytes'] = text_to_speech(demo_speech, demo_language)
                    st.success("Instant Demo Report Loaded.")
                else:
                    if st.session_state['captured_image'] is None:
                        st.error("Please upload or capture a leaf image first.")
                    elif not api_key:
                        st.error("Please enter your Gemini API Key in the sidebar before testing or running AI diagnosis.")
                    else:
                        with st.spinner("Executing high-precision neural pathology analysis..."):
                            try:
                                prompt = """You are a senior plant pathologist. Analyze this leaf specimen thoroughly. Return ONLY a valid JSON object matching this exact schema:
                                {
                                  "plantName": "Scientific Name (Common Name)",
                                  "healthStatus": "Healthy" or "Attention Needed" or "Critical Condition",
                                  "vitalityScore": 75,
                                  "confidence": 98.5,
                                  "pathogenVector": "Exact pathogen scientific name & class (or 'None Detected')",
                                  "morphology": "Detailed 2-3 sentence description of visible lesions, halos, necrosis, or tissue integrity.",
                                  "epidemiology": "Detailed 2-3 sentence explanation of how this pathogen spreads and what humidity/temp conditions trigger it.",
                                  "yieldLossRisk": "Specific percentage estimate and consequence if untreated",
                                  "immediateAction": "Specific physical containment and cultural steps to take today.",
                                  "chemicalProtocol": "Exact active ingredient, formulation, and dosage (e.g., g/L or mL/L).",
                                  "organicProtocol": "Exact biological/organic control agent and application method."
                                }
                                """
                                result = run_plant_diagnosis(api_key, st.session_state['captured_image'], prompt)
                                response_text = result["text"]
                                cleaned_json = _clean_json_text(response_text)
                                data = json.loads(cleaned_json)
                                data["id"] = f"SCN-2026-0{85 + len(st.session_state['history'])}"
                                data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                                data["sector"] = f"{user_location} Node"
                                data["custom_image"] = st.session_state['captured_image']
                                data["diseaseHistory"] = [
                                    rec.get("pathogenVector")
                                    for rec in st.session_state['history']
                                    if rec.get("pathogenVector")
                                ]
                                if data.get("pathogenVector"):
                                    data["diseaseHistory"].append(data["pathogenVector"])
                                
                                st.session_state['active_report'] = data
                                st.session_state['history'].insert(0, data)
                                plan = build_agronomy_plan(data)
                                st.session_state['agronomy_plan'] = plan
                                if 'Hindi' in voice_dialect:
                                    speech = plan["hindi_narration"] + " " + plan["crop_advice_hi"]
                                    lang = "hi"
                                else:
                                    speech = plan["english_narration"] + " " + plan["crop_advice_en"]
                                    lang = "en"
                                st.session_state['audio_bytes'] = text_to_speech(speech, lang)
                            except Exception as e:
                                st.error(
                                    "AI diagnosis failed. Common causes: invalid API key, no billing/quota, model access blocked, or a bad/empty image.\n\nTechnical details: "
                                    + str(e)
                                )

    with col2:
        with st.container(border=True):
            st.subheader("Clinical Pathology Report")
            if st.session_state['active_report'] is not None:
                render_clinical_report(st.session_state['active_report'])
                if 'audio_bytes' in st.session_state:
                    st.divider()
                    st.audio(st.session_state['audio_bytes'], format='audio/mp3')
            else:
                st.info("Upload a specimen image and click 'Run Clinical Diagnosis' to generate results.")

# ---------------- PAGE 3: HISTORY ----------------
elif nav_selection == "History":
    st.markdown('<div class="section-title">Diagnostic History & Logs</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Chronological record of field scans performed during this session</div>', unsafe_allow_html=True)
    
    if len(st.session_state['history']) == 0:
        with st.container(border=True):
            st.info("No scans recorded yet in this session. Perform a live diagnosis or enable Instant Demo Mode.")
    else:
        for idx, rec in enumerate(st.session_state['history']):
            with st.container(border=True):
                col_h1, col_h2 = st.columns([3, 1])
                with col_h1:
                    st.markdown(f"**{rec.get('plantName')}** (`{rec.get('id')}`)")
                    st.caption(f"Timestamp: {rec.get('timestamp')} | Sector: {rec.get('sector')}")
                with col_h2:
                    if st.button("Inspect Report", key=f"inspect_{idx}"):
                        st.session_state['active_report'] = rec
                        nav_selection = "Diagnosis"
                        st.rerun()

# ---------------- PAGE 4: CLIMATE ----------------
elif nav_selection == "Climate":
    st.markdown('<div class="section-title">Microclimate Telemetry</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Regional environmental factors correlated with pathogen proliferation</div>', unsafe_allow_html=True)
    
    with st.container(border=True):
        st.subheader(f"Station: {user_location}")
        weather = get_weather_snapshot(user_location)
        w1, w2, w3, w4 = st.columns(4)
        with w1:
            st.metric("Temperature / तापमान", f"{weather['temperature_c']}°C")
        with w2:
            st.metric("Humidity / आर्द्रता", f"{weather['humidity_pct']}%")
        with w3:
            st.metric("Rainfall Outlook / बारिश", f"{weather['rainfall_outlook']}%")
        with w4:
            st.metric("Source / स्रोत", weather["source"].title())
        st.info(
            "English: Humidity is actively monitored for fungal and heat stress. "
            "Hindi: फंगल और heat stress के लिए humidity को actively monitor किया जाता है."
        )

# ---------------- PAGE 5: SENSORS ----------------
elif nav_selection == "Sensors":
    st.markdown('<div class="section-title">Hardware Sensors & Calibration</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Arduino serial telemetry and greenhouse relay automation</div>', unsafe_allow_html=True)

    st.subheader("Live sensor readings")
    reading_columns = st.columns(3)
    reading_columns[0].metric(
        "Soil moisture (raw ADC)",
        str(st.session_state['live_moisture'])
        if st.session_state['live_moisture'] is not None
        else "Waiting for sample",
        border=True,
    )
    reading_columns[1].metric(
        "MQ-4 gas (raw ADC)",
        str(st.session_state['live_gas'])
        if st.session_state['live_gas'] is not None
        else "Waiting for sample",
        border=True,
    )
    reading_columns[2].metric(
        "Calibrated soil moisture",
        f"{st.session_state['moisture_pct']}%"
        if st.session_state['moisture_pct'] is not None
        else "Not calibrated",
        border=True,
    )
    st.caption("Raw sensor readings are ADC counts from 0 to 1023; MQ-4 readings are not PPM.")
    
    col_s1, col_s2 = st.columns(2, gap="large")
    with col_s1:
        with st.container(border=True):
            st.subheader("Arduino Sensor Connection")
            try:
                detected_ports = sorted(port.device for port in list_ports.comports())
            except (serial.SerialException, OSError) as exc:
                detected_ports = []
                st.warning(f"Could not enumerate local serial ports: {exc}")
            if detected_ports:
                st.caption("Detected serial ports: " + ", ".join(detected_ports))
            else:
                st.info(
                    "No local serial ports detected. Cloud deployments cannot access "
                    "your computer's Arduino; a simulated sample is used if you try to read."
                )
            sensor_port = st.text_input(
                "Serial port",
                value=detected_ports[0] if detected_ports else "",
                placeholder="e.g. COM4 or /dev/ttyACM0",
                key="sensor_port",
            )
            if st.button("Connect and read sensor sample"):
                try:
                    sample, invalid_lines = read_and_store_sensor_sample(sensor_port)
                    st.success(
                        f"Valid sensor packet received: moisture {sample['moisture_raw']}, "
                        f"gas {sample['mq4_raw']} (raw ADC counts)."
                    )
                    if st.session_state.get("sensor_fallback_reason"):
                        st.caption(
                            "No serial device was available; simulated telemetry is active. "
                            + st.session_state["sensor_fallback_reason"]
                        )
                    if invalid_lines:
                        st.caption(f"Ignored {invalid_lines} non-JSON or invalid serial line(s).")
                except (serial.SerialException, OSError, TimeoutError, ValueError) as exc:
                    st.session_state['sensor_connected'] = False
                    st.error(f"Sensor read failed on {sensor_port}: {exc}")

            if st.session_state['sensor_last_seen']:
                st.caption(f"Last valid sample: {st.session_state['sensor_last_seen']}")

            st.divider()
            st.subheader("Soil Moisture Calibration")
            c_dry, c_wet = st.columns(2)
            with c_dry:
                dry_value = st.number_input("Dry soil threshold", min_value=0, max_value=1023, value=300, key="dry_soil_threshold")
            with c_wet:
                wet_value = st.number_input("Wet soil threshold", min_value=0, max_value=1023, value=700, key="wet_soil_threshold")
            if st.button("Save Calibration"):
                if dry_value == wet_value:
                    st.error("Dry and wet calibration readings must be different.")
                elif st.session_state['live_moisture'] is None:
                    st.error("Read a sensor sample before calculating calibrated moisture.")
                else:
                    moisture_pct = round(
                        (st.session_state['live_moisture'] - dry_value)
                        / (wet_value - dry_value) * 100
                    )
                    st.session_state['moisture_pct'] = max(0, min(100, moisture_pct))
                    st.success(f"Calibrated soil moisture: {st.session_state['moisture_pct']}%")
            
    with col_s2:
        with st.container(border=True):
            st.subheader("Actuator Relays")
            auto_pump = st.toggle("Autonomous Water Pump", value=True)
            grow_lights = st.toggle("LED Grow Light Array", value=True)
            st.divider()
            if st.session_state['sensor_connected']:
                st.success(
                    f"Sensor link connected | Moisture raw: {st.session_state['live_moisture']} | "
                    f"Gas raw: {st.session_state['live_gas']}"
                )
            else:
                st.warning("Sensor link is disconnected. Relay toggles are UI controls only; they are not sent to the Arduino.")

    with st.container(border=True):
        st.subheader("Sensor reading history")
        if st.session_state['sensor_history']:
            sensor_history = pd.DataFrame(st.session_state['sensor_history']).rename(
                columns={
                    "received_at": "Received at",
                    "moisture_raw": "Soil moisture (ADC)",
                    "mq4_raw": "MQ-4 gas (ADC)",
                }
            )
            st.line_chart(
                sensor_history,
                x="Received at",
                y=["Soil moisture (ADC)", "MQ-4 gas (ADC)"],
                alt="Soil moisture and MQ-4 raw ADC readings over time",
            )
        else:
            st.info("Sensor history will appear here after you read a sample.")

# ---------------- PAGE 6: REPORTS ----------------
elif nav_selection == "Reports":
    st.markdown('<div class="section-title">Clinical Agronomy Reports</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">Export official PDF and text pathology assessment reports</div>', unsafe_allow_html=True)
    
    with st.container(border=True):
        if st.session_state['active_report'] is not None:
            d = st.session_state['active_report']
            st.markdown(f"### Export Ready: {d.get('plantName')} (`{d.get('id', 'SCN-084')}`)")
            st.write(f"**Condition:** {d.get('healthStatus')} | **Pathogen:** {d.get('pathogenVector')}")
            
            report_text = f"""BIOVISION AI â€” OFFICIAL CLINICAL PATHOLOGY REPORT
============================================================
Scan ID:          {d.get('id', 'SCN-2026-084')}
Timestamp:        {d.get('timestamp')}
Field Station:    {user_location}
Specimen:         {d.get('plantName')}
Health Status:    {d.get('healthStatus')} (Vitality Index: {d.get('vitalityScore')}/100)
AI Confidence:    {d.get('confidence')}%
Pathogen Vector:  {d.get('pathogenVector')}
Yield Loss Risk:  {d.get('yieldLossRisk')}

1. CELLULAR & SYMPTOMATIC MORPHOLOGY
{d.get('morphology', '')}

2. EPIDEMIOLOGY & ENVIRONMENTAL TRIGGERS
{d.get('epidemiology', '')}

3. CLINICAL TREATMENT PROTOCOL
- Immediate Containment: {d.get('immediateAction', '')}
- Chemical Protocol:     {d.get('chemicalProtocol', '')}
- Organic Protocol:      {d.get('organicProtocol', '')}

4. WEATHER-AWARE GROWTH ADVISORY
English: {st.session_state.get('agronomy_plan', {}).get('english_narration', 'Run a current weather-based growth analysis.') if st.session_state.get('agronomy_plan') else 'Run a current weather-based growth analysis.'}
Hindi: {st.session_state.get('agronomy_plan', {}).get('hindi_narration', 'वर्तमान मौसम आधारित growth analysis चलाएं।') if st.session_state.get('agronomy_plan') else 'वर्तमान मौसम आधारित growth analysis चलाएं।'}

5. NEXT-CROP ROTATION ADVISORY
English: {st.session_state.get('agronomy_plan', {}).get('crop_advice_en', 'Add a soil-restoring legume before repeating the same crop family.') if st.session_state.get('agronomy_plan') else 'Add a soil-restoring legume before repeating the same crop family.'}
Hindi: {st.session_state.get('agronomy_plan', {}).get('crop_advice_hi', 'एक ही crop family दोबारा लगाने से पहले soil-restoring legume लगाएं।') if st.session_state.get('agronomy_plan') else 'एक ही crop family दोबारा लगाने से पहले soil-restoring legume लगाएं।'}
============================================================
"""
            st.download_button(
                label="Download Official Pathology Report (.TXT)",
                data=report_text,
                file_name=f"{d.get('id', 'pathology')}_report.txt",
                mime="text/plain"
            )
        else:
            st.info("Complete a live or demo diagnosis first to generate an exportable report.")
