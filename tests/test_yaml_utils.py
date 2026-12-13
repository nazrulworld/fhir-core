from fhir_core.yaml_utils import yaml_dumps, yaml_loads
from tests.fixtures import STATIC_PATH_JSON_EXAMPLES
from tests.fixtures.resources.account import Account
from tests.fixtures.resources.activitydefinition import ActivityDefinition
from tests.fixtures.resources.auditevent import AuditEvent

__author__ = "Md Nazrul Islam"
__email__ = "email2nazrul@gmail.com"


def test_account_loads_and_dumps():
    """"""
    account_model = Account.model_validate_json(
        (STATIC_PATH_JSON_EXAMPLES / "account-example.json").read_bytes()
    )
    yaml_str = yaml_dumps(account_model.model_dump())
    account_model2 = Account.model_validate(yaml_loads(yaml_str))
    assert account_model.model_dump() == account_model2.model_dump()


def test_audit_event_loads_and_dumps():
    """ """
    audit_model = AuditEvent.model_validate_json(
        (STATIC_PATH_JSON_EXAMPLES / "audit-event-example-search.json").read_bytes()
    )
    yaml_str = yaml_dumps(audit_model.model_dump())
    audit_model2 = AuditEvent.model_validate(yaml_loads(yaml_str))
    assert audit_model.model_dump() == audit_model2.model_dump()


def test_activitydefinition_loads_and_dumps():
    """ """
    activitydefinition_model = ActivityDefinition.model_validate_json(
        (
            STATIC_PATH_JSON_EXAMPLES
            / "activitydefinition-medicationorder-example.json"
        ).read_bytes()
    )
    yaml_str = yaml_dumps(activitydefinition_model.model_dump())
    activitydefinition_model2 = ActivityDefinition.model_validate(yaml_loads(yaml_str))
    assert (
        activitydefinition_model.model_dump() == activitydefinition_model2.model_dump()
    )


def test_yaml_dumps_keeps_non_ascii_text():
    """Non-ASCII text is written as-is, not as ``\\uXXXX`` escapes."""
    data = {"text": "王小明 Zoë", "city": "臺北市"}
    dumped = yaml_dumps(data, return_bytes=False)
    assert "王小明 Zoë" in dumped
    assert "\\u" not in dumped
    assert yaml_loads(dumped) == data
    assert "王小明".encode("utf-8") in yaml_dumps(data)
    escaped = yaml_dumps(data, return_bytes=False, allow_unicode=False)
    assert "王" not in escaped
    assert yaml_loads(escaped) == data
