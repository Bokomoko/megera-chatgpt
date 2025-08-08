from src import handler as h


def test_launch_request():
    event = {"request": {"type": "LaunchRequest"}}
    resp = h.lambda_handler(event, None)
    assert "Megera" in resp["response"]["outputSpeech"]["text"]


def test_prompt_intent():
    event = {
        "request": {
            "type": "IntentRequest",
            "intent": {
                "name": "PromptIntent",
                "slots": {"userPrompt": {"value": "Explique buracos negros"}},
            },
        }
    }
    resp = h.lambda_handler(event, None)
    assert "buracos negros" in resp["response"]["outputSpeech"]["text"].lower()


def test_unknown_intent():
    event = {"request": {"type": "IntentRequest", "intent": {"name": "OutraIntent"}}}
    resp = h.lambda_handler(event, None)
    assert "não reconheço".lower() in resp["response"]["outputSpeech"]["text"].lower()
