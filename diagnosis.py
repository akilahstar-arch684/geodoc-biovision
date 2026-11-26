import base64
import io
import json

import httpx2
from google import genai
from PIL import Image

GEMINI_MODEL = "gemini-3.8-flash"

_DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "plantDetected": {"type": "boolean"},
        "imageQuality": {"type": "string", "enum": ["Clear", "Unclear"]},
        "plantName": {"type": "string"},
        "healthStatus": {
            "type": "string",
            "enum": [
                "Healthy",
                "Attention Needed",
                "Critical Condition",
                "Unable to assess",
            ],
        },
        "vitalityScore": {"type": "integer", "minimum": 0, "maximum": 100},
        "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
        "probableCause": {"type": "string"},
        "visibleSigns": {"type": "array", "items": {"type": "string"}},
        "pathogenVector": {"type": "string"},
        "diagnosis": {"type": "string"},
        "yieldLossRisk": {"type": "string"},
        "treatment": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "plantDetected",
        "imageQuality",
        "plantName",
        "healthStatus",
        "vitalityScore",
        "confidence",
        "probableCause",
        "visibleSigns",
        "pathogenVector",
        "diagnosis",
        "yieldLossRisk",
        "treatment",
    ],
}

_PROMPT = """Assess the plant visible in the supplied image for educational purposes.
Be careful and useful: describe the visible evidence, distinguish likely conditions
from confirmed causes, and never claim a pathogen is confirmed from an image alone.
If the image is not a plant, is too blurry/distant/dark, or does not show enough
detail, say so and recommend a clearer close-up rather than guessing.

Use healthStatus "Unable to assess" if the plant or its health cannot be judged.
vitalityScore is a rough visual estimate from 0 to 100, not a measured value; use 0
when no plant can be assessed. confidence is an uncalibrated estimate of confidence
in this visual assessment, not a probability.
In diagnosis, give a concise but substantive assessment: visible symptoms, the most
plausible condition and relevant alternatives, severity/urgency, what additional
plant parts or nearby plants to inspect, and when to seek local expert confirmation.
In treatment, give practical, low-risk actions in a useful order, including prevention
and monitoring where relevant. Do not act as a licensed plant pathologist or imply a
doctor examined the plant.
Do not estimate a percentage of crop loss from a single image. For yieldLossRisk,
state that it cannot be estimated from the image alone.
Do not prescribe pesticides, fungicides, medicines, chemical concentrations, dosages,
or spray schedules. If chemical treatment might be considered, say it requires local
expert confirmation and following the locally registered product label.
Name the most probable cause as a possibility, not a confirmed cause, and list the
visible signs you based it on.
Return only the fields required by the response schema."""


class DiagnosisError(ValueError):
    """Raised when the model response cannot be safely used as a diagnosis."""


def _validate_diagnosis(data):
    if not isinstance(data, dict):
        raise DiagnosisError("The AI response was not a JSON object.")

    required = _DIAGNOSIS_SCHEMA["required"]
    missing = [field for field in required if field not in data]
    if missing:
        raise DiagnosisError(
            "The AI response is missing required fields: " + ", ".join(missing)
        )

    if not isinstance(data["plantDetected"], bool):
        raise DiagnosisError("The AI response has an invalid plant-detection result.")
    if data["imageQuality"] not in {"Clear", "Unclear"}:
        raise DiagnosisError("The AI response has an invalid image-quality result.")
    if data["healthStatus"] not in {
        "Healthy",
        "Attention Needed",
        "Critical Condition",
        "Unable to assess",
    }:
        raise DiagnosisError("The AI response has an invalid health status.")

    for field in ("vitalityScore", "confidence"):
        value = data[field]
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
            raise DiagnosisError(f"The AI response has an invalid {field}.")

    for field in (
        "plantName",
        "probableCause",
        "pathogenVector",
        "diagnosis",
        "yieldLossRisk",
    ):
        if not isinstance(data[field], str) or not data[field].strip():
            raise DiagnosisError(f"The AI response has an invalid {field}.")

    if (
        not isinstance(data["visibleSigns"], list)
        or not data["visibleSigns"]
        or any(not isinstance(sign, str) or not sign.strip() for sign in data["visibleSigns"])
    ):
        raise DiagnosisError("The AI response has invalid visible signs.")

    if (
        not isinstance(data["treatment"], list)
        or not data["treatment"]
        or any(not isinstance(step, str) or not step.strip() for step in data["treatment"])
    ):
        raise DiagnosisError("The AI response has an invalid treatment list.")

    if not data["plantDetected"] and data["healthStatus"] != "Unable to assess":
        raise DiagnosisError("The AI response was inconsistent about whether a plant was visible.")
    if data["healthStatus"] == "Unable to assess" and data["vitalityScore"] != 0:
        raise DiagnosisError("The AI response gave a vitality score for an unassessable image.")

    return data


def analyze_plant_image(image, api_key):
    if not api_key or not api_key.strip():
        raise DiagnosisError("Enter a Gemini API key to run the diagnosis.")
    if not isinstance(image, Image.Image):
        raise DiagnosisError("Select or capture a valid plant image first.")

    normalized = image.convert("RGB")
    normalized.thumbnail((1600, 1600))
    image_buffer = io.BytesIO()
    normalized.save(image_buffer, format="JPEG", quality=88, optimize=True)
    image_data = base64.b64encode(image_buffer.getvalue()).decode("ascii")

    client = genai.Client(api_key=api_key.strip())
    try:
        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            input=[
                {"type": "text", "text": _PROMPT},
                {
                    "type": "image",
                    "data": image_data,
                    "mime_type": "image/jpeg",
                },
            ],
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": _DIAGNOSIS_SCHEMA,
            },
            timeout=60,
        )
    except httpx2.RequestError as exc:
        raise DiagnosisError(
            "Could not reach Gemini. Check your internet connection and try again."
        ) from exc
    finally:
        client.close()

    if not interaction.output_text:
        raise DiagnosisError(
            "The AI returned no diagnosis. Please try again with a clearer image."
        )

    try:
        data = json.loads(interaction.output_text)
    except json.JSONDecodeError as exc:
        raise DiagnosisError(
            "The AI response could not be read. Please try again."
        ) from exc

    return _validate_diagnosis(data)
