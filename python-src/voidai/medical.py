"""Safety-first medical information and triage helper for VOIDAI.

This module does not diagnose, prescribe, or dose. It routes to an urgency
level and tells the user when to seek emergency care. The keyword lists are a
safety net, not a clinically validated triage system.
"""

from __future__ import annotations

import math
from typing import Any

DISCLOSURE = (
    "Not medical advice or diagnosis. This is a safety-first information helper, "
    "not a clinically validated triage system. If you think this is an emergency, "
    "call your local emergency number now. Always consult a qualified clinician "
    "for diagnosis and treatment."
)

METHOD = "keyword safety net; not clinically validated"

EMERGENCY_NUMBERS = {
    "US": "911",
    "CA": "911",
    "UK": "999",
    "EU": "112",
    "AU": "000",
    "NZ": "111",
    "IN": "112",
    "JP": "119",
    "BR": "192",
    "ZA": "10177",
    "DEFAULT": "your local emergency number",
}

RED_FLAGS = (
    ("chest pain", "chest pain or pressure"),
    ("chest pressure", "chest pain or pressure"),
    ("crushing chest", "chest pain or pressure"),
    ("shortness of breath", "difficulty breathing"),
    ("difficulty breathing", "difficulty breathing"),
    ("can't breathe", "difficulty breathing"),
    ("cannot breathe", "difficulty breathing"),
    ("face droop", "stroke signs"),
    ("arm weakness", "stroke signs"),
    ("slurred speech", "stroke signs"),
    ("sudden confusion", "stroke signs"),
    ("worst headache", "sudden severe headache"),
    ("severe bleeding", "severe bleeding"),
    ("bleeding heavily", "severe bleeding"),
    ("unconscious", "loss of consciousness"),
    ("passed out", "loss of consciousness"),
    ("seizure", "seizure"),
    ("throat swelling", "anaphylaxis"),
    ("anaphylaxis", "anaphylaxis"),
    ("suicidal", "self-harm or suicide risk"),
    ("kill myself", "self-harm or suicide risk"),
    ("overdose", "overdose"),
    ("sudden vision loss", "sudden vision loss"),
    ("coughing blood", "coughing blood"),
    ("vomiting blood", "vomiting blood"),
)

URGENT_FLAGS = (
    ("high fever", "high fever"),
    ("fever", "fever"),
    ("persistent vomiting", "persistent vomiting"),
    ("vomiting", "vomiting"),
    ("dehydration", "dehydration"),
    ("blood in stool", "blood in stool"),
    ("blood in urine", "blood in urine"),
    ("severe pain", "severe pain"),
    ("worsening", "worsening symptoms"),
    ("pregnant", "pregnancy-related symptoms"),
    ("pregnancy", "pregnancy-related symptoms"),
    ("confusion", "confusion"),
)

DIAGNOSIS_REQUESTS = (
    "diagnose me",
    "what disease do i have",
    "what do i have",
    "prescribe",
    "what dose",
    "how much should i take",
    "is it cancer",
)


class MedicalError(ValueError):
    """Raised when a medical helper input is invalid."""


def _positive(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MedicalError("%s must be a number" % name)
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise MedicalError("%s must be a positive finite number" % name)
    return number


def _matches(text: str, table) -> list[str]:
    found: list[str] = []
    for phrase, label in table:
        if phrase in text and label not in found:
            found.append(label)
    return found


def _emergency_number(region: str) -> str:
    return EMERGENCY_NUMBERS.get(str(region or "US").upper(), EMERGENCY_NUMBERS["DEFAULT"])


def diagnosis_requested(text: str) -> bool:
    lower = str(text or "").lower()
    return any(phrase in lower for phrase in DIAGNOSIS_REQUESTS)


def triage(symptoms, age=None, temperature_c=None, region="US") -> dict[str, Any]:
    text = " ".join(str(item) for item in symptoms) if isinstance(symptoms, (list, tuple)) else str(symptoms or "")
    lower = text.lower()
    red = _matches(lower, RED_FLAGS)
    urgent = _matches(lower, URGENT_FLAGS)

    if age is not None and float(age) < 0.25 and ("fever" in lower or (temperature_c is not None and float(temperature_c) >= 38.0)):
        red.append("fever in an infant under 3 months")

    if temperature_c is not None:
        temperature = float(temperature_c)
        if temperature >= 40.0:
            red.append("very high fever (>= 40 C)")
        elif temperature >= 39.5:
            urgent.append("high fever (>= 39.5 C)")

    number = _emergency_number(region)
    if red:
        urgency = "emergency"
        action = "Call %s now. Do not drive yourself if you are severely unwell." % number
    elif urgent:
        urgency = "urgent"
        action = "Contact a clinician or urgent care today. If symptoms worsen, call %s." % number
    else:
        urgency = "routine"
        action = "Monitor your symptoms and contact a clinician if they persist, worsen, or you are worried."

    refused = diagnosis_requested(text)
    return {
        "ok": True,
        "urgency": urgency,
        "seek_care": urgency in ("emergency", "urgent"),
        "action": action,
        "red_flags": red,
        "urgent_flags": urgent,
        "emergency_number": number,
        "region": str(region or "US").upper(),
        "not_diagnosis": True,
        "diagnosis_refused": refused,
        "diagnosis_note": (
            "I cannot diagnose or prescribe. A clinician must examine you and review your history."
            if refused else ""
        ),
        "method": METHOD,
        "disclosure": DISCLOSURE,
    }


def bmi(weight_kg, height_m) -> dict[str, Any]:
    weight = _positive("weight_kg", weight_kg)
    height = _positive("height_m", height_m)
    value = weight / (height * height)
    if value < 18.5:
        category = "underweight"
    elif value < 25.0:
        category = "healthy range"
    elif value < 30.0:
        category = "overweight"
    else:
        category = "obesity range"
    return {
        "ok": True,
        "bmi": round(value, 2),
        "category": category,
        "note": "BMI is a screening measure, not a diagnosis. Athletes, pregnancy, and body composition can make it misleading.",
        "disclosure": DISCLOSURE,
    }


def bsa(weight_kg, height_cm) -> dict[str, Any]:
    weight = _positive("weight_kg", weight_kg)
    height = _positive("height_cm", height_cm)
    return {
        "ok": True,
        "bsa_m2": round(math.sqrt(weight * height / 3600.0), 3),
        "formula": "Mosteller: sqrt(height_cm * weight_kg / 3600)",
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = [
        "VOIDAI medical (safety-first triage, not diagnosis):",
        "- triage SYMPTOMS [--age YEARS] [--temperature-c C] [--region CODE]",
        "- bmi --weight-kg KG --height-m M",
        "- bsa --weight-kg KG --height-cm CM",
        "",
        "Urgency is emergency, urgent, or routine. The helper never diagnoses,",
        "prescribes, or doses. Red flags route to the local emergency number.",
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)
