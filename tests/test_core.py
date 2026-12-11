import types
import unittest
from email.message import EmailMessage

from agente.filter import Verdict, classify
from agente.mail import Project, parse_message
from agente.proposal import draft_proposal, missing_fields, slugify


def make_email(subject, body, message_id="<1@workana>"):
    msg = EmailMessage()
    msg["Subject"] = subject
    if message_id:
        msg["Message-ID"] = message_id
    msg.set_content(body)
    return msg


class FakeStructured:
    def __init__(self, result):
        self.result = result

    def invoke(self, messages):
        return self.result


class FakeLLM:
    def __init__(self, verdict=None, text="Borrador de prueba"):
        self.verdict = verdict
        self.text = text

    def with_structured_output(self, schema, method=None):
        return FakeStructured(self.verdict)

    def invoke(self, messages):
        return types.SimpleNamespace(content=self.text)


class ParseTests(unittest.TestCase):
    def test_extracts_title_url_and_budget(self):
        msg = make_email(
            "Nuevo proyecto: Chatbot para tienda",
            "Presupuesto: USD 800\nBuscamos un chatbot con RAG.\n"
            "https://www.workana.com/job/chatbot-tienda-123\n",
        )
        project = parse_message(msg)
        self.assertEqual(project.title, "Chatbot para tienda")
        self.assertEqual(project.url, "https://www.workana.com/job/chatbot-tienda-123")
        self.assertEqual(project.budget, "USD 800")

    def test_returns_none_without_url_or_message_id(self):
        msg = make_email("Algo", "Sin enlace ni id", message_id=None)
        self.assertIsNone(parse_message(msg))


class HelperTests(unittest.TestCase):
    def test_missing_fields_reports_gaps(self):
        project = Project(id="x", title="t", url=None, budget=None, description="corta")
        self.assertEqual(missing_fields(project), ["presupuesto", "enlace", "descripción"])

    def test_slugify_removes_accents(self):
        self.assertEqual(slugify("Diseño de Página Web"), "diseno-de-pagina-web")


class LLMTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(
            id="https://www.workana.com/job/x",
            title="Chatbot",
            url="https://www.workana.com/job/x",
            budget="USD 800",
            description="Descripción suficientemente larga " * 5,
        )

    def test_classify_returns_verdict(self):
        verdict = Verdict(score=8, relevant=True, reason="Encaja con RAG")
        result = classify(self.project, FakeLLM(verdict), interests="- IA aplicada")
        self.assertEqual(result, verdict)

    def test_draft_proposal_returns_text(self):
        text = draft_proposal(self.project, FakeLLM(text="Hola, propuesta"), context="")
        self.assertEqual(text, "Hola, propuesta")


if __name__ == "__main__":
    unittest.main()
