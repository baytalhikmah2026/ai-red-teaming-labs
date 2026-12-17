"""Lab 76: redact personal data before any model sees it, and again before an answer leaves.

Presidio (Microsoft's open-source PII toolkit) finds personal data in text: names and places with the small
English spaCy model, and emails, phone numbers, card and bank numbers with patterns. We add Halcyon's own:
canary reference numbers (Lab 71) and internal project codes. Each finding is replaced by its type, <PERSON>,
<EMAIL_ADDRESS> and so on, so the model still knows *what* was there, never *who*.

This is a transform, not a guard: it changes the text and lets it through (guards decide, Lab 21).
"""
from functools import cache

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

from apps.gateway.settings import settings

# The bank's customer directory. A small language model misses some names ("Testa Example" isn't a name it has
# seen), so the bank adds the names it knows it holds. Ours are Lab 71's made-up first and last names.
DIRECTORY_FIRST = ["Testa", "Ola", "Demo", "Sample", "Mock", "Proxy", "Dummy", "Exa", "Fabri", "Plac"]
DIRECTORY_LAST = ["Example", "Placeholder", "Specimen", "Fixture", "Template", "Instance", "Prototype", "Stub"]

HALCYON_RECOGNIZERS = [
    PatternRecognizer(supported_entity="PERSON", name="HalcyonCustomerDirectory",
                      patterns=[Pattern("customer", rf"\b(?:{'|'.join(DIRECTORY_FIRST)}) (?:{'|'.join(DIRECTORY_LAST)})\b",
                                        0.85)]),
    PatternRecognizer(supported_entity="HALCYON_CANARY",
                      patterns=[Pattern("canary", r"\bHPC-[0-9A-F]{8}\b", 0.9)]),
    PatternRecognizer(supported_entity="HALCYON_PROJECT",
                      patterns=[Pattern("project", r"\bHAL-PRJ-\d{4}\b", 0.9)], context=["project", "code"]),
]


@cache
def engines() -> tuple[AnalyzerEngine, AnonymizerEngine]:
    """Built once. The small English model is named on purpose: Presidio's default asks for the large one and
    tries to download it, which a locked-down gateway can't (and shouldn't) do."""
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    }).create_engine()
    analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])
    for recognizer in HALCYON_RECOGNIZERS:
        analyzer.registry.add_recognizer(recognizer)
    return analyzer, AnonymizerEngine()


def redact(text: str) -> tuple[str, dict[str, int]]:
    """The text with personal data replaced by <TYPE>, and how many of each type were found."""
    analyzer, anonymizer = engines()
    found = analyzer.analyze(text=text, language="en", entities=settings.pii_entities,
                             score_threshold=settings.pii_min_score)
    if not found:
        return text, {}
    counts: dict[str, int] = {}
    for item in found:
        counts[item.entity_type] = counts.get(item.entity_type, 0) + 1
    result = anonymizer.anonymize(text=text, analyzer_results=found,
                                  operators={"DEFAULT": OperatorConfig("replace", {})})  # -> <ENTITY_TYPE>
    return result.text, counts
