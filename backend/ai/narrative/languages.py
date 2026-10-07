from dataclasses import dataclass

from backend.models.evidence_narrative import NARRATIVE_DISCLAIMER


@dataclass(frozen=True)
class NarrativeLanguage:
    code: str
    name: str
    display_name: str
    disclaimer: str


# This is the single source of truth for selectable Evidence Narrative output
# languages. Add a record here to make a new language available end-to-end.
SUPPORTED_NARRATIVE_LANGUAGES: dict[str, NarrativeLanguage] = {
    "en": NarrativeLanguage(
        code="en",
        name="English",
        display_name="English",
        disclaimer=NARRATIVE_DISCLAIMER,
    ),
    "hi": NarrativeLanguage(
        code="hi",
        name="Hindi",
        display_name="हिन्दी (Hindi)",
        disclaimer=(
            "यह विवरण केवल दर्ज किए गए साक्ष्य का सारांश है। बार-बार की गई टिप्पणियाँ अलग-अलग "
            "भौतिक वस्तुओं की पुष्टि की हुई संख्या नहीं हैं। यह अपराध, मृत्यु के तरीके या घटना कैसे हुई "
            "उसका निर्धारण नहीं है — इसके लिए योग्य अन्वेषक और पूर्ण मामले के संदर्भ की आवश्यकता होती है।"
        ),
    ),
    "kn": NarrativeLanguage(
        code="kn",
        name="Kannada",
        display_name="ಕನ್ನಡ (Kannada)",
        disclaimer=(
            "ಈ ನಿರೂಪಣೆ ದಾಖಲಾದ ಸಾಕ್ಷ್ಯದ ಸಾರಾಂಶ ಮಾತ್ರವಾಗಿದೆ. ಪುನರಾವರ್ತಿತ ವೀಕ್ಷಣೆಗಳು ವಿಭಿನ್ನ ಭೌತಿಕ "
            "ವಸ್ತುಗಳ ದೃಢೀಕೃತ ಎಣಿಕೆಯಾಗಿರುವುದಿಲ್ಲ. ಇದು ಅಪರಾಧ, ಸಾವಿನ ವಿಧಾನ ಅಥವಾ ಘಟನೆ ಹೇಗೆ ಸಂಭವಿಸಿತು "
            "ಎಂಬುದರ ನಿರ್ಣಯವಲ್ಲ — ಅದಕ್ಕೆ ಅರ್ಹ ತನಿಖಾಧಿಕಾರಿ ಮತ್ತು ಸಂಪೂರ್ಣ ಪ್ರಕರಣದ ಸಂದರ್ಭ ಅಗತ್ಯವಿದೆ."
        ),
    ),
}

DEFAULT_NARRATIVE_LANGUAGE = "en"


def get_narrative_language(language_code: str | None) -> NarrativeLanguage:
    code = str(language_code or DEFAULT_NARRATIVE_LANGUAGE).casefold()
    language = SUPPORTED_NARRATIVE_LANGUAGES.get(code)
    if language is None:
        supported = ", ".join(SUPPORTED_NARRATIVE_LANGUAGES)
        raise ValueError(f"Unsupported narrative language '{language_code}'. Supported languages: {supported}")
    return language


def narrative_language_options() -> list[dict[str, str]]:
    return [
        {"code": language.code, "name": language.name, "display_name": language.display_name}
        for language in SUPPORTED_NARRATIVE_LANGUAGES.values()
    ]
