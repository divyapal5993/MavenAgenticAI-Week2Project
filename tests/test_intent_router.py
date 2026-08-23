from rag.intent_router import HuggingFaceIntentRouter


class FakeClient:
    def __init__(self, response):
        self.response = response

    def complete(self, messages, max_tokens=250):
        return self.response


def router_with(response):
    router = HuggingFaceIntentRouter.__new__(HuggingFaceIntentRouter)
    router.client = FakeClient(response)
    return router


def test_router_accepts_allowlisted_structured_response():
    router = router_with('```json\n{"intent":"next_training","entities":{"employee":"Charlie"}}\n```')
    assert router.classify("What next for Charlie?") == {"intent": "next_training", "entities": {"employee": "Charlie"}}


def test_router_rejects_unknown_intent_and_malformed_json():
    assert router_with('{"intent":"delete_graph","entities":{}}').classify("Delete it")["intent"] == "unsupported"
    assert router_with("not json").classify("Anything")["intent"] == "unsupported"


def test_router_accepts_relationship_lookup():
    response = '{"intent":"relationship_lookup","entities":{"subject_type":"employee","subject":"Charlie","relationship":"HAS_SKILL"}}'
    assert router_with(response).classify("What skills does Charlie have?") == {
        "intent": "relationship_lookup",
        "entities": {"subject_type": "employee", "subject": "Charlie", "relationship": "HAS_SKILL"},
    }
