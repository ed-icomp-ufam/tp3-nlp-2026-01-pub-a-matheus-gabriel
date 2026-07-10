from agent.graph import _answer_has_required_shape, _explain_answer_too_loose, _repair_llm_answer
from agent.prompts import deterministic_explain_answer, evidence_has_list_limits


PRECIPITATION_EVIDENCE = [
    {
        "source_id": "S1",
        "source_url": "https://exemplo.org/hidrologia/precipitacao-tipos",
        "topics": ["precipitacao"],
        "text": (
            "A precipitação ocorre quando o vapor d'água condensado na atmosfera "
            "atinge tamanho suficiente para cair sob ação da gravidade. Os tipos "
            "principais são a precipitação convectiva, a orográfica e a frontal."
        ),
    }
]

CYCLE_EVIDENCE = [
    {
        "source_id": "S1",
        "source_url": "https://exemplo.org/hidrologia/ciclo-hidrologico",
        "topics": ["ciclo-hidrologico"],
        "text": (
            "O ciclo hidrológico é o movimento contínuo da água na Terra, "
            "envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. "
            "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento."
        ),
    }
]

COMPOUND_SUBJECT_EVIDENCE = [
    {
        "source_id": "S1",
        "source_url": "https://exemplo.org/hidrologia/ciclo-hidrologico",
        "topics": ["ciclo-hidrologico"],
        "text": "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento.",
    }
]


def test_deterministic_explain_names_list_items_without_inventing_definitions() -> None:
    answer = deterministic_explain_answer(
        "explique cada tipo de precipitação",
        PRECIPITATION_EVIDENCE,
        {},
    )

    normalized = answer.lower()
    assert "convectiva" in normalized
    assert "orográfica" in normalized
    assert "frontal" in normalized
    assert "não define cada item separadamente" in normalized
    assert "resposta curta:" in normalized
    assert "explicação:" in normalized
    assert "fontes:" in normalized


def test_list_only_evidence_is_detected_before_llm_generation() -> None:
    assert evidence_has_list_limits(PRECIPITATION_EVIDENCE)


def test_process_list_is_detected_before_llm_generation() -> None:
    assert evidence_has_list_limits(CYCLE_EVIDENCE)


def test_definition_sentence_with_compound_subject_is_not_list_limited() -> None:
    assert not evidence_has_list_limits(COMPOUND_SUBJECT_EVIDENCE)


def test_repair_accepts_common_explain_heading_variants() -> None:
    raw_answer = (
        "### Resposta Curta: A fonte lista a precipitação convectiva, a orográfica e a frontal. [S1]\n\n"
        "### Explicacao: Ela não define cada tipo separadamente. [S1]\n\n"
        "Fonte: rascunho"
    )
    state = {"skill": "tutor-explica"}

    repaired = _repair_llm_answer(raw_answer, state, PRECIPITATION_EVIDENCE)

    assert "Resposta curta:" in repaired
    assert "Explicação:" in repaired
    assert "Fontes:" in repaired
    assert "https://exemplo.org/hidrologia/precipitacao-tipos" in repaired
    assert _answer_has_required_shape(state, repaired)


def test_limit_language_is_not_treated_as_unsupported_detail() -> None:
    answer = (
        "Resposta curta:\n"
        "A evidência lista a precipitação convectiva, a orográfica e a frontal, "
        "mas não define cada item separadamente. [S1]\n\n"
        "Explicação:\n"
        "A fonte sustenta a definição geral de precipitação e apenas apresenta essa lista; "
        "faltam detalhes para explicar o mecanismo específico de cada tipo. [S1]\n\n"
        "Fontes:\n"
        "[S1] https://exemplo.org/hidrologia/precipitacao-tipos"
    )
    state = {
        "skill": "tutor-explica",
        "user_input": "explique cada tipo de precipitação",
        "selected_evidence": PRECIPITATION_EVIDENCE,
    }

    assert not _explain_answer_too_loose(state, answer)


def test_unsupported_type_definitions_still_trigger_loose_guard() -> None:
    answer = (
        "Resposta curta:\n"
        "A precipitação convectiva ocorre por aquecimento do ar próximo à superfície, "
        "a orográfica ocorre quando massas de ar sobem montanhas e a frontal ocorre "
        "no encontro de massas de ar. [S1]\n\n"
        "Explicação:\n"
        "Esses mecanismos envolvem movimento ascendente, resfriamento, relevo e frentes atmosféricas. [S1]\n\n"
        "Fontes:\n"
        "[S1] https://exemplo.org/hidrologia/precipitacao-tipos"
    )
    state = {
        "skill": "tutor-explica",
        "user_input": "explique cada tipo de precipitação",
        "selected_evidence": PRECIPITATION_EVIDENCE,
    }

    assert _explain_answer_too_loose(state, answer)
