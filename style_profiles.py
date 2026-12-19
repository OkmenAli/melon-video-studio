"""Validated editorial profiles. Existing documentary jobs remain compatible."""
LEGACY_STYLE = "did_you_know_hyperframes"
EVIDENCE_STYLE = "evidence_first_hyperframes"
STYLES = frozenset((LEGACY_STYLE, EVIDENCE_STYLE))
FORMATS = {
    "label_reveal": {"max_seconds": 48, "required": {"product", "paper", "compare"}},
    "side_by_side": {"max_seconds": 48, "required": {"compare"}},
    "physical_demo": {"max_seconds": 48, "required": {"footage"}},
    "price_quiz": {"max_seconds": 48, "required": {"product", "paper", "compare"}},
    "local_story": {"max_seconds": 48, "required": {"footage"}},
    "documentary": {"max_seconds": 78, "required": {"paper", "stat", "diagram", "product", "compare"}},
}

def is_evidence(request):
    return request.get("style") == EVIDENCE_STYLE

def outro_seconds(request):
    return 1.2 if is_evidence(request) else 2.0

def beat_bounds(request):
    return (5, 36) if is_evidence(request) else (12, 36)

def word_bounds(request):
    return (30, 155) if is_evidence(request) else (65, 155)

def bounds(request):
    return (18, FORMATS.get(request.get("format"), {}).get("max_seconds", 48)) if is_evidence(request) else (28, 78)
