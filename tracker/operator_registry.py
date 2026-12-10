
from collections.abc import Callable


class OperatorRegistry:

    def __init__(self):
        self._collectors = {}

    @staticmethod
    def _normalize_code(operator_code):
        if not isinstance(operator_code, str):
            raise ValueError("Operator code must be a string.")

        code = operator_code.strip().lower()

        if not code:
            raise ValueError("Operator code cannot be blank.")

        return code

    def register(
        self,
        operator_code: str,
        collector_factory: Callable,
        replace: bool = False,
    ):
        code = self._normalize_code(operator_code)

        if not callable(collector_factory):
            raise TypeError("Collector factory must be callable.")

        if code in self._collectors and not replace:
            raise ValueError(
                f"Collector already registered: {code}"
            )

        self._collectors[code] = collector_factory

    def unregister(self, operator_code: str):
        code = self._normalize_code(operator_code)

        if code not in self._collectors:
            raise KeyError(
                f"No collector registered for: {code}"
            )

        del self._collectors[code]

    def is_registered(self, operator_code: str) -> bool:
        return self._normalize_code(operator_code) in self._collectors

    def get_factory(self, operator_code: str):
        code = self._normalize_code(operator_code)

        if code not in self._collectors:
            raise KeyError(
                f"No collector registered for: {code}"
            )

        return self._collectors[code]

    def create(self, operator_code: str):
        factory = self.get_factory(operator_code)
        collector = factory()

        expected = self._normalize_code(operator_code)
        actual = self._normalize_code(
            getattr(collector, "operator_code", "")
        )

        if actual != expected:
            close = getattr(collector, "close", None)

            if callable(close):
                close()

            raise ValueError(
                f"Collector factory for '{expected}' "
                f"created a collector for '{actual}'."
            )

        return collector

    def registered_operators(self):
        return sorted(self._collectors.keys())

    def count(self):
        return len(self._collectors)


def create_default_registry():
    from collectors.cineworld_sales import CineworldSalesCollector
    from collectors.odeon_sales import OdeonSalesCollector

    registry = OperatorRegistry()

    registry.register("cineworld", CineworldSalesCollector)
    registry.register("odeon", OdeonSalesCollector)

    return registry
