import unittest,

from tracker.operator_registry import (
    OperatorRegistry,
    create_default_registry,
)


class FakeCineworldCollector:

    operator_code = "cineworld"

    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeVueCollector:

    operator_code = "vue"


class WrongCollector:

    operator_code = "odeon"

    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class OperatorRegistryTests:

    pass


class OperatorRegistryUnitTests(unittest.TestCase):

    def setUp(self):
        self.registry = OperatorRegistry()

    def test_register_collector(self):
        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        self.assertTrue(
            self.registry.is_registered("cineworld")
        )

    def test_operator_code_is_normalized(self):
        self.registry.register(
            "  CINEWORLD  ",
            FakeCineworldCollector,
        )

        self.assertTrue(
            self.registry.is_registered("cineworld")
        )

    def test_duplicate_registration_is_rejected(self):
        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        with self.assertRaises(ValueError):
            self.registry.register(
                "cineworld",
                FakeCineworldCollector,
            )

    def test_replace_existing_collector(self):
        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        self.registry.register(
            "cineworld",
            FakeVueCollector,
            replace=True,
        )

        self.assertIs(
            self.registry.get_factory("cineworld"),
            FakeVueCollector,
        )

    def test_non_callable_factory_is_rejected(self):
        with self.assertRaises(TypeError):
            self.registry.register(
                "cineworld",
                "not a factory",
            )

    def test_blank_operator_code_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                " ",
                FakeCineworldCollector,
            )

    def test_non_string_operator_code_is_rejected(self):
        with self.assertRaises(ValueError):
            self.registry.register(
                None,
                FakeCineworldCollector,
            )

    def test_create_collector(self):
        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        collector = self.registry.create("cineworld")

        self.assertIsInstance(
            collector,
            FakeCineworldCollector,
        )

    def test_wrong_collector_is_rejected(self):
        self.registry.register(
            "cineworld",
            WrongCollector,
        )

        with self.assertRaises(ValueError):
            self.registry.create("cineworld")

    def test_unknown_operator_is_rejected(self):
        with self.assertRaises(KeyError):
            self.registry.create("unknown")

    def test_unregister_collector(self):
        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        self.registry.unregister("cineworld")

        self.assertFalse(
            self.registry.is_registered("cineworld")
        )

    def test_unregister_unknown_operator_is_rejected(self):
        with self.assertRaises(KeyError):
            self.registry.unregister("unknown")

    def test_registered_operators(self):
        self.registry.register(
            "vue",
            FakeVueCollector,
        )

        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        self.assertEqual(
            self.registry.registered_operators(),
            ["cineworld", "vue"],
        )

    def test_count_registered_operators(self):
        self.registry.register(
            "cineworld",
            FakeCineworldCollector,
        )

        self.registry.register(
            "vue",
            FakeVueCollector,
        )

        self.assertEqual(self.registry.count(), 2)

    def test_default_registry_registers_cineworld_and_odeon(self):
        registry = create_default_registry()

        self.assertTrue(
            registry.is_registered("cineworld")
        )

        self.assertTrue(
            registry.is_registered("odeon")
        )

        self.assertEqual(
            registry.registered_operators(),
            ["cineworld", "odeon"],
        )


if __name__ == "__main__":
    unittest.main()