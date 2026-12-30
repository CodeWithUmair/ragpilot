from app.rag.providers import generation_params, is_reasoning_model


def test_reasoning_models_get_completion_tokens_and_effort_not_temperature():
    # gpt-6-luna replaces gpt-4o-mini (shut down 2027-01-14) and rejects the classic params.
    assert generation_params("gpt-6-luna", temperature=0.2, max_tokens=1500, effort="none") == {
        "reasoning_effort": "none",
        "max_completion_tokens": 1500,
    }


def test_classic_models_and_other_providers_keep_temperature_and_max_tokens():
    for model in ("gpt-4o-mini", "llama-3.3-70b-versatile", "openai/gpt-oss-20b"):
        assert generation_params(model, temperature=0.2, max_tokens=60, effort="none") == {
            "temperature": 0.2,
            "max_tokens": 60,
        }


def test_no_length_cap_when_none():
    terra = generation_params("gpt-6.1-terra", temperature=0, max_tokens=None, effort="low")
    assert terra == {"reasoning_effort": "low"}
    assert generation_params("gpt-4.1", temperature=0, max_tokens=None, effort="low") == {"temperature": 0}


def test_reasoning_model_detection():
    assert all(is_reasoning_model(m) for m in ("gpt-6-luna", "gpt-5.4-mini", "o4-mini"))
    assert not any(is_reasoning_model(m) for m in ("gpt-4o-mini", "gpt-4.1", "mixtral-8x7b"))
