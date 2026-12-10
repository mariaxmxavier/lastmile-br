"""Synthetic input for the single-route delivery assistant demo."""

from services.assistant.domain.contracts import FixtureInput


def load_demo_fixture() -> FixtureInput:
    """Return the mocked route fixture without assigning any identifiers.

    Returns:
        The typed fixture with route facts and one private note for privacy tests.
    """
    return FixtureInput.from_mapping(
        {
            "building": {"has_doorman": True, "entry_street": "rua lateral"},
            "gate": {"color": "azul"},
            "notes": ["Telefone privado para teste: 11987654321"],
        }
    )
