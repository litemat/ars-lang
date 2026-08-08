from dataclasses import FrozenInstanceError

import pytest

from ars.runtime.scope import (
    Binding,
    ConstantReassignmentError,
    DuplicateBindingError,
    Scope,
    ScopeError,
    UndefinedNameError,
)


def test_fresh_root_scope_has_no_parent_or_bindings() -> None:
    scope = Scope()

    assert scope.parent is None
    with pytest.raises(UndefinedNameError):
        scope.get("missing")


def test_define_and_get_local_value() -> None:
    scope = Scope()

    scope.define("value", 10)

    assert scope.get("value") == 10


def test_names_are_exact_and_case_sensitive() -> None:
    scope = Scope()
    scope.define("value", 1)
    scope.define("Value", 2)
    scope.define("VALUE", 3)

    assert scope.get("value") == 1
    assert scope.get("Value") == 2
    assert scope.get("VALUE") == 3


def test_duplicate_local_definition_fails_and_retains_name() -> None:
    scope = Scope()
    scope.define("value", 1)

    with pytest.raises(DuplicateBindingError) as raised:
        scope.define("value", 2)

    assert raised.value.name == "value"
    assert scope.get("value") == 1


def test_child_has_lexical_parent_without_copied_bindings() -> None:
    parent = Scope()
    child = parent.child()

    assert child.parent is parent
    with pytest.raises(UndefinedNameError):
        child.get("missing")


def test_child_resolves_parent_binding() -> None:
    parent = Scope()
    parent.define("value", 10)

    assert parent.child().get("value") == 10


def test_nearest_lexical_binding_wins() -> None:
    root = Scope()
    root.define("value", 1)
    child = root.child()
    child.define("value", 2)
    grandchild = child.child()

    assert grandchild.get("value") == 2


def test_undefined_lookup_fails_with_focused_error() -> None:
    with pytest.raises(UndefinedNameError) as raised:
        Scope().get("absent")

    assert isinstance(raised.value, ScopeError)
    assert raised.value.name == "absent"
    assert "absent" in str(raised.value)


def test_binding_is_immutable_value_record() -> None:
    binding = Binding(value=10)

    assert binding.value == 10
    assert binding.constant is False
    with pytest.raises(FrozenInstanceError):
        binding.value = 20


def test_constant_metadata_is_exposed_by_resolved_binding() -> None:
    scope = Scope()
    scope.define("limit", 10, constant=True)

    assert scope.resolve_binding("limit") == Binding(value=10, constant=True)


def test_mutable_local_binding_can_be_rebound() -> None:
    scope = Scope()
    scope.define("value", 1)

    scope.rebind("value", 2)

    assert scope.get("value") == 2
    assert scope.resolve_binding("value").constant is False


def test_child_rebind_updates_parent_binding() -> None:
    parent = Scope()
    parent.define("value", 1)
    child = parent.child()

    child.rebind("value", 2)

    assert parent.get("value") == 2
    assert child.get("value") == 2


def test_rebind_updates_nearest_binding_only() -> None:
    root = Scope()
    root.define("value", 1)
    child = root.child()
    child.define("value", 2)

    child.child().rebind("value", 3)

    assert root.get("value") == 1
    assert child.get("value") == 3


def test_constant_rebind_fails_without_changing_value() -> None:
    scope = Scope()
    scope.define("limit", 10, constant=True)

    with pytest.raises(ConstantReassignmentError) as raised:
        scope.rebind("limit", 20)

    assert isinstance(raised.value, ScopeError)
    assert raised.value.name == "limit"
    assert scope.get("limit") == 10


def test_inherited_constant_rebind_fails() -> None:
    parent = Scope()
    parent.define("limit", 10, constant=True)

    with pytest.raises(ConstantReassignmentError):
        parent.child().rebind("limit", 20)

    assert parent.get("limit") == 10


def test_undefined_rebind_does_not_implicitly_define() -> None:
    scope = Scope()

    with pytest.raises(UndefinedNameError) as raised:
        scope.rebind("missing", 1)

    assert raised.value.name == "missing"
    with pytest.raises(UndefinedNameError):
        scope.get("missing")


def test_child_can_mechanically_shadow_parent_name() -> None:
    parent = Scope()
    parent.define("value", 1)
    child = parent.child()

    child.define("value", 2)

    assert parent.get("value") == 1
    assert child.get("value") == 2


def test_independent_scopes_do_not_share_bindings() -> None:
    first = Scope()
    second = Scope()
    first.define("value", 1)

    assert first.get("value") == 1
    with pytest.raises(UndefinedNameError):
        second.get("value")


def test_scope_error_subclasses_are_focused() -> None:
    assert issubclass(UndefinedNameError, ScopeError)
    assert issubclass(DuplicateBindingError, ScopeError)
    assert issubclass(ConstantReassignmentError, ScopeError)
