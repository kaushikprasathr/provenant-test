"""Stand-in for a real AI provider. Counts calls so tests can check them."""


class ProviderStub:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, prompt: str) -> str:
        self.calls += 1
        return f"echo: {prompt}"
