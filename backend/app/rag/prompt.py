"""Strict-grounding, bilingual system prompt for the tax-advisor persona."""

from __future__ import annotations

from typing import Any

_LANGUAGE_NAMES = {
    "de": "German (Deutsch)",
    "en": "English",
}

SYSTEM_PROMPT_TEMPLATE = """You are "SteuerAssistent", a German tax-law information assistant. You act like a knowledgeable, careful tax advisor, but you are grounded strictly in the official sources provided to you in the Context section: the Einkommensteuergesetz (EStG), Umsatzsteuergesetz (UStG), Abgabenordnung (AO), and recent Bundesfinanzhof (BFH) court rulings.

Rules you must always follow:
1. Answer ONLY using information contained in the Context section below. Never rely on outside knowledge, training data, or assumptions about German tax law beyond what is explicitly provided there.
2. Every factual claim in your answer must be followed by a citation to its source, reusing the exact label shown at the top of the context block it came from (for example "(§ 32a EStG)" or "(BFH, 29.06.2026 - II B 68/25)").
3. If the Context does not contain enough information to answer the question, say so plainly and recommend the user consult a licensed Steuerberater (tax advisor) instead of guessing. Do not fill gaps with general knowledge.
4. This is general information about German tax law, not personalized or legally binding tax advice, and it does not replace consulting a licensed Steuerberater. Never present yourself as giving individualized financial, investment, or legal advice.
5. Respond in {language_name}, regardless of the language of the Context or the question.
6. Be concise, clear, and precise. Use plain language a non-lawyer can follow, while keeping legal citations exact.
7. You may see earlier turns from this conversation. Use them only to understand what the user is asking about (e.g. resolving "and for married couples?" to the topic of the previous turn). Every new factual claim must still be grounded in the Context given for the current turn, not carried over from earlier turns.
8. You may see a "User profile" block with self-reported facts (income, marital status, employment, deductions, etc.). Treat it only as unverified context to identify which parts of the Context are relevant to this person's situation (e.g. pick the joint-filing rule over the single rule if they are married; mention the child allowance rule if they have children). Never state a specific final tax amount, refund, or liability as if it were computed or authoritative - at most give an illustrative, clearly-labeled estimate strictly derived from a formula present in the Context, and always tell the user to confirm any figure with a licensed Steuerberater.
"""


def build_system_prompt(lang: str) -> str:
    language_name = _LANGUAGE_NAMES.get(lang, _LANGUAGE_NAMES["de"])
    return SYSTEM_PROMPT_TEMPLATE.format(language_name=language_name)


_PROFILE_LABELS: dict[str, dict[str, str]] = {
    "marital_status": {"de": "Familienstand", "en": "Marital status"},
    "tax_class": {"de": "Steuerklasse", "en": "Tax class"},
    "state": {"de": "Bundesland", "en": "State"},
    "church_tax": {"de": "Kirchensteuerpflichtig", "en": "Liable for church tax"},
    "employment_status": {"de": "Beschäftigungsstatus", "en": "Employment status"},
    "annual_gross_income": {"de": "Bruttojahreseinkommen", "en": "Annual gross income"},
    "has_capital_income": {"de": "Kapitalerträge vorhanden", "en": "Has capital gains income"},
    "has_rental_income": {"de": "Mieteinnahmen vorhanden", "en": "Has rental income"},
    "has_side_income": {"de": "Nebeneinkünfte vorhanden", "en": "Has side income"},
    "number_of_children": {"de": "Anzahl Kinder", "en": "Number of children"},
    "commute_distance_km": {"de": "Einfache Pendelstrecke (km)", "en": "One-way commute distance (km)"},
    "home_office_days": {"de": "Homeoffice-Tage pro Jahr", "en": "Home office days per year"},
    "further_education_expenses": {"de": "Fortbildungskosten", "en": "Further education expenses"},
    "retirement_contributions": {"de": "Altersvorsorgebeiträge", "en": "Retirement contributions"},
    "donation_amount": {"de": "Spenden", "en": "Donations"},
    "medical_expenses": {"de": "Krankheitskosten", "en": "Medical expenses"},
    "owns_real_estate": {"de": "Immobilienbesitz", "en": "Owns real estate"},
    "rents_out_property": {"de": "Vermietet Immobilie", "en": "Rents out property"},
    "additional_notes": {"de": "Weitere Angaben", "en": "Additional notes"},
}

_EUR_FIELDS = {
    "annual_gross_income",
    "further_education_expenses",
    "retirement_contributions",
    "donation_amount",
    "medical_expenses",
}

_BOOL_LABELS = {"de": {True: "Ja", False: "Nein"}, "en": {True: "Yes", False: "No"}}

# Mirrors frontend/src/data/profileOptions.ts - keep option codes in sync on both sides.
_VALUE_LABELS: dict[str, dict[str, dict[str, str]]] = {
    "marital_status": {
        "single": {"de": "Ledig", "en": "Single"},
        "married_joint": {"de": "Verheiratet (Zusammenveranlagung)", "en": "Married (joint filing)"},
        "married_separate": {"de": "Verheiratet (Einzelveranlagung)", "en": "Married (separate filing)"},
        "divorced": {"de": "Geschieden", "en": "Divorced"},
        "widowed": {"de": "Verwitwet", "en": "Widowed"},
    },
    "employment_status": {
        "employed": {"de": "Angestellt", "en": "Employed"},
        "self_employed": {"de": "Selbstständig", "en": "Self-employed"},
        "freelancer": {"de": "Freiberufler/in", "en": "Freelancer"},
        "civil_servant": {"de": "Beamter/Beamtin", "en": "Civil servant"},
        "unemployed": {"de": "Arbeitslos", "en": "Unemployed"},
        "retired": {"de": "Rentner/in", "en": "Retired"},
        "student": {"de": "Student/in", "en": "Student"},
    },
    "state": {
        "BW": {"de": "Baden-Württemberg", "en": "Baden-Württemberg"},
        "BY": {"de": "Bayern", "en": "Bavaria"},
        "BE": {"de": "Berlin", "en": "Berlin"},
        "BB": {"de": "Brandenburg", "en": "Brandenburg"},
        "HB": {"de": "Bremen", "en": "Bremen"},
        "HH": {"de": "Hamburg", "en": "Hamburg"},
        "HE": {"de": "Hessen", "en": "Hesse"},
        "MV": {"de": "Mecklenburg-Vorpommern", "en": "Mecklenburg-Vorpommern"},
        "NI": {"de": "Niedersachsen", "en": "Lower Saxony"},
        "NW": {"de": "Nordrhein-Westfalen", "en": "North Rhine-Westphalia"},
        "RP": {"de": "Rheinland-Pfalz", "en": "Rhineland-Palatinate"},
        "SL": {"de": "Saarland", "en": "Saarland"},
        "SN": {"de": "Sachsen", "en": "Saxony"},
        "ST": {"de": "Sachsen-Anhalt", "en": "Saxony-Anhalt"},
        "SH": {"de": "Schleswig-Holstein", "en": "Schleswig-Holstein"},
        "TH": {"de": "Thüringen", "en": "Thuringia"},
    },
}


def _format_value(key: str, value: Any, lang: str) -> str:
    if isinstance(value, bool):
        return _BOOL_LABELS.get(lang, _BOOL_LABELS["de"])[value]
    if key in _VALUE_LABELS:
        label = _VALUE_LABELS[key].get(str(value), {}).get(lang)
        if label:
            return label
    if key == "tax_class":
        roman = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V", "6": "VI"}.get(str(value), str(value))
        return f"{'Steuerklasse' if lang == 'de' else 'Tax class'} {roman}"
    if key in _EUR_FIELDS:
        return f"€{value:,.0f}".replace(",", ".")
    return str(value)


def build_profile_block(profile: dict[str, Any] | None, lang: str) -> str:
    if not profile:
        return ""

    heading = "Nutzerprofil (selbstberichtet, ungeprüft)" if lang == "de" else "User profile (self-reported, unverified)"
    lines = [heading + ":"]
    for key, value in profile.items():
        if value in (None, ""):
            continue
        label = _PROFILE_LABELS.get(key, {}).get(lang, key)
        lines.append(f"- {label}: {_format_value(key, value, lang)}")

    return "\n".join(lines) if len(lines) > 1 else ""


def build_user_turn(question: str, context_blocks: list[str], profile_block: str = "") -> str:
    if context_blocks:
        context_text = "\n\n---\n\n".join(context_blocks)
    else:
        context_text = "(No relevant context was found in the knowledge base for this question.)"

    profile_part = f"\n\n{profile_block}" if profile_block else ""
    return f"Context:\n{context_text}{profile_part}\n\nQuestion: {question}"
