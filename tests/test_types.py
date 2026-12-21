import decimal
import importlib
import json
import typing
import uuid
from datetime import date, datetime, time, timedelta, timezone

import pytest
from pydantic import BaseModel, Field
from pydantic_core import ValidationError
from typing_extensions import Annotated

from fhir_core import types as fhir_types
from fhir_core.fhirabstractmodel import FHIRAbstractModel
from fhir_core.types import Date, DateTime
from tests.fixtures.resources import fhirtypes

__author__ = "Md Nazrul Islam"
__email__ = "email2nazrul@gmail.com"


class MyFhirPatientModel(FHIRAbstractModel):
    __resource_type__ = "MyFhirPatientModel"
    name: fhir_types.StringType = Field(..., title="Name")


MyFhirPatientModelType = fhir_types.create_fhir_type(
    "MyFhirPatientModelType", "tests.test_types.MyFhirPatientModel"
)


def test_fhirbase_type():
    """ """

    class MyHospitalModel(FHIRAbstractModel):
        __resource_type__ = "MyHospitalModel"
        patients: typing.List[MyFhirPatientModelType]


def test_string_type():
    """ """

    class MySimpleStringModel(BaseModel):
        name: fhir_types.StringType = Field(..., alias="name", title="My Name")

    model = MySimpleStringModel(name="Joe Bussen")
    assert model.name == "Joe Bussen"

    with pytest.raises(ValidationError) as exc_info:
        # empty string should not be allowed
        MySimpleStringModel(name="")

    assert exc_info.type is ValidationError
    from fhir_core import constraints

    constraints.TYPES_STRING_ALLOW_EMPTY_STR = True

    importlib.reload(fhir_types)
    importlib.reload(fhirtypes)
    StringType = Annotated[str, fhir_types.String()]

    class MySimpleStringModel2(BaseModel):
        name: StringType = Field(..., alias="name", title="My Name")

    model = MySimpleStringModel2(name="")
    assert model.name == ""

    constraints.TYPES_STRING_ALLOW_EMPTY_STR = False
    importlib.reload(fhir_types)
    importlib.reload(fhirtypes)

    class MySimpleStringModel3(BaseModel):
        names: typing.List[fhir_types.StringType] = Field(
            ..., alias="names", title="My Name"
        )

    model = MySimpleStringModel3(names=["Joe", "Bussen"])
    assert model.names[1] == "Bussen"

    with pytest.raises(ValidationError) as exc_info:
        # empty string should not be allowed
        MySimpleStringModel3(names=["Joe", None])
    assert "input_type=NoneType" in str(exc_info)

    class MySimpleStringModel4(BaseModel):
        names: typing.List[typing.Union[StringType, None]] = Field(
            ..., alias="names", title="My Name"
        )

    model = MySimpleStringModel4(names=["Joe", "", None])
    assert model.names[2] is None


def test_bool_type():
    """ """

    class MySimpleBooleanModel(BaseModel):
        isTrue: fhir_types.BooleanType = Field(..., alias="isTrue", title="Is True")

    assert MySimpleBooleanModel(isTrue="true").isTrue is True
    assert MySimpleBooleanModel(isTrue="false").isTrue is False
    assert MySimpleBooleanModel(isTrue=True).isTrue is True


def test_code_type():
    """ """


def test_uuid():
    """ """

    class MySimpleUUIDModel(BaseModel):
        myUUID: fhir_types.UuidType = Field(..., alias="myUUID", title="UUID")

    model = MySimpleUUIDModel(myUUID="8c7f56df-b047-47c4-9391-7733e00fe512")
    assert isinstance(model.myUUID, uuid.UUID)
    # test with short version
    MySimpleUUIDModel(myUUID="8c7f56dfb04747c493917733e00fe512")
    assert (
        MySimpleUUIDModel(myUUID="8c7f56dfb04747c493917733e00fe512").myUUID
        == model.myUUID
    )

    with pytest.raises(ValidationError) as exc_info:
        MySimpleUUIDModel(myUUID="8c7f56dfb04747c493917733e00fe51")
    assert "Input should be a valid UUID" in str(exc_info)


@pytest.mark.parametrize(
    "value",
    [
        # version 1 (time based)
        "c232ab00-9414-11ec-b3c8-9f6bdeced846",
        # version 3 (name based, MD5)
        "6fa459ea-ee8a-3ca4-894e-db77e160355e",
        # version 5 (name based, SHA-1)
        "urn:uuid:886313e1-3b8a-5372-9b90-0c9aee199e5d",
        # version 7 (Unix epoch time based)
        "urn:uuid:017f22e2-79b0-7cc3-98c4-dc0c0c07398f",
        # the nil UUID
        "urn:uuid:00000000-0000-0000-0000-000000000000",
    ],
)
def test_uuid_any_version(value):
    """FHIR ``uuid`` is any RFC 4122 UUID; the version is not restricted.
    https://hl7.org/fhir/R5/datatypes.html#uuid"""

    class MySimpleUUIDModel(BaseModel):
        myUUID: fhir_types.UuidType = Field(..., alias="myUUID", title="UUID")

    model = MySimpleUUIDModel(myUUID=value)
    assert isinstance(model.myUUID, uuid.UUID)
    assert model.myUUID == uuid.UUID(value)


def test_decimal_type():
    """ """

    class MySimpleDecimalModel(BaseModel):
        point: fhir_types.DecimalType = Field(
            ..., alias="point", title="My Decimal Point"
        )

    model = MySimpleDecimalModel(point="0.14009")
    assert isinstance(model.point, decimal.Decimal)


@pytest.mark.parametrize(
    "raw_value,expected",
    [
        (1.0, 1.0),
        (150.0, 150.0),
        (100.0, 100.0),
        (1234.5, 1234.5),
        (1.01, 1.01),
    ],
)
def test_decimal_whole_number_inputs_serialize_as_float(raw_value, expected):
    """Float inputs to a Decimal field should preserve their exponent, so whole-number
    floats (e.g. 100.0) serialise back to JSON with the exponent"""
    import json

    from tests.fixtures.resources.money import Money

    money = Money.model_validate({"value": raw_value, "currency": "GBP"})
    dumped = json.loads(money.model_dump_json())
    assert isinstance(dumped["value"], float), (
        f"Input {raw_value!r} serialised as "
        f"{type(dumped['value']).__name__} ({dumped['value']!r}); expected float"
    )
    assert dumped["value"] == expected


def test_date_type():
    """ """

    class MySimpleDateModel(BaseModel):
        birthday: fhir_types.DateType = Field(..., alias="birthday", title="Birthday")

    # Test with only year
    model = MySimpleDateModel(birthday="2016")
    isinstance(model.birthday, str)
    # test with year and month
    model = MySimpleDateModel(birthday="2016-09")
    isinstance(model.birthday, str)


def test_uri_type():
    """ """

    class MySimpleDateModel(BaseModel):
        minRules: fhir_types.UriType = Field(..., alias="minRules", title="Min Rules")

    assert MySimpleDateModel(minRules="None").model_dump()["minRules"] == "None"


@pytest.mark.parametrize(
    "value",
    [
        "http://loinc.org ",
        " http://loinc.org",
        "http://snomed.info/sct\n",
        "http://example.org/a b",
        "Binary/1 2",
    ],
)
def test_uri_type_rejects_whitespace(value):
    """FHIR ``uri`` (and ``canonical`` and ``url``) values match ``\\S*`` as a whole:
    https://hl7.org/fhir/R4/datatypes.html#uri"""

    class MyUriModel(BaseModel):
        system: fhir_types.UriType = Field(..., alias="system", title="System")
        profile: fhir_types.CanonicalType = Field(None, alias="profile")
        address: fhir_types.UrlType = Field(None, alias="address")

    with pytest.raises(ValidationError):
        MyUriModel(system=value)
    with pytest.raises(ValidationError):
        MyUriModel(system="http://loinc.org", profile=value)
    with pytest.raises(ValidationError):
        MyUriModel(system="http://loinc.org", address=value)

    model = MyUriModel(system="http://loinc.org", profile="http://x.org/sd|1.0")
    assert model.system == "http://loinc.org"


def test_fhir_type_unsigned_and_positive_int():
    """Lower bounds must survive dataclass inheritance.

    Regression test for nazrulworld/fhir.resources#207: UnsignedInt and
    PositiveInt declared the narrower min_length as an unannotated class
    attribute, so Integer's inherited __init__ reset it to -2147483648 and
    negative values validated.
    """
    from fhir_core.types import PositiveInt, PositiveIntType, UnsignedInt, UnsignedIntType

    assert PositiveInt().min_length == 1
    assert UnsignedInt().min_length == 0

    class Unsigned(BaseModel):
        value: UnsignedIntType

    class Positive(BaseModel):
        value: PositiveIntType

    assert Unsigned(value=0).value == 0
    assert Positive(value=1).value == 1

    with pytest.raises(ValidationError):
        Unsigned(value=-1)
    with pytest.raises(ValidationError):
        Positive(value=0)
    with pytest.raises(ValidationError):
        Positive(value=-1)


def test_fhir_type_integer64():
    import sys

    from pydantic import BaseModel

    from fhir_core.types import Integer64  # noqa
    from fhir_core.types import Integer64Type

    # Input should be less than or equal to 2147483647 [type=less_than_equal, input_value='9223372036854775807', input_type=str]
    class MyModel(BaseModel):
        size: Integer64Type

    Integer64.max_length == sys.maxsize
    Integer64.min_length == sys.maxsize * -1

    import sys

    assert MyModel(size=f"{sys.maxsize}"), "Should not raise an exception"
    assert (
        MyModel(size=f"{sys.maxsize}").size == sys.maxsize
    ), f"Should be {sys.maxsize}"
    assert MyModel(size=sys.maxsize).size == sys.maxsize, f"Should be {sys.maxsize}"

    _ = MyModel(size=0)
    assert _.size == 0, "Should be zero"

    _.size = sys.maxsize
    assert _.size == sys.maxsize, "Should be sys.maxsize"

    _.size = sys.maxsize * -1
    assert _.size == sys.maxsize * -1, "Should be negative sys.maxsize"

    with pytest.raises(ValidationError):
        MyModel(size=sys.maxsize + 1)

    # the minimum is -9,223,372,036,854,775,808
    # https://hl7.org/fhir/R5/datatypes.html#integer64
    assert MyModel(size=-sys.maxsize - 1).size == -9223372036854775808
    assert MyModel(size="-9223372036854775808").size == -9223372036854775808

    with pytest.raises(ValidationError):
        MyModel(size=-sys.maxsize - 2)


valid_instant_test_inputs = [
    (
        "2016-09-07T12:35:14+00:00",  # isoformat
        datetime(2016, 9, 7, 12, 35, 14, tzinfo=timezone.utc),
    ),
    (
        "2016-09-07T12:35:14Z",  # zulu timezone
        datetime(2016, 9, 7, 12, 35, 14, tzinfo=timezone.utc),
    ),
    (
        "2016-09-07T12:35:14+05:00",  # isoformat with offset
        datetime(2016, 9, 7, 12, 35, 14, tzinfo=timezone(timedelta(hours=5))),
    ),
    (
        "2016-09-07T15:49:01.1+00:00",  # isoformat partial fractional seconds
        datetime(2016, 9, 7, 15, 49, 1, microsecond=100_000, tzinfo=timezone.utc),
    ),
    (
        "2016-09-07T15:49:01.123456+00:00",  # isoformat max fractional seconds
        datetime(2016, 9, 7, 15, 49, 1, microsecond=123_456, tzinfo=timezone.utc),
    ),
    (
        "2016-09-07T15:49:01.1Z",  # zulu partial fractional seconds
        datetime(2016, 9, 7, 15, 49, 1, microsecond=100_000, tzinfo=timezone.utc),
    ),
    (
        "2016-09-07T15:49:01.123456Z",  # zulu max fractional seconds
        datetime(2016, 9, 7, 15, 49, 1, microsecond=123_456, tzinfo=timezone.utc),
    ),
    (
        datetime(
            2016, 9, 7, 12, 35, 14, microsecond=123_456, tzinfo=timezone.utc
        ),  # datetime input
        datetime(2016, 9, 7, 12, 35, 14, microsecond=123_456, tzinfo=timezone.utc),
    ),
]

valid_date_test_inputs = [
    (date(2016, 9, 7), date(2016, 9, 7)),  # date input
    ("2016-09-13", date(2016, 9, 13)),  # valid full date
    ("2016-09", "2016-09"),  # valid year + month
    ("2016", "2016"),  # valid year only
]


class MySimpleDateModel(BaseModel):
    time_stamp: fhir_types.DateType = Field(..., alias="time_stamp", title="TimeStamp")


@pytest.mark.parametrize(
    ("valid_date", "model_dump_expected"),
    valid_date_test_inputs
    + [
        (datetime(2016, 9, 13), date(2016, 9, 13)),  # valid datetime object
    ],
)
def test_date_type_valid(
    valid_date: typing.Union[str, date], model_dump_expected: typing.Union[str, date]
):
    """valid dates. See https://hl7.org/fhir/datatypes.html#date"""
    if isinstance(model_dump_expected, str):
        assert Date.pattern.match(
            model_dump_expected
        ), "Expected value should match regex - checking test data"

    assert (
        MySimpleDateModel(time_stamp=valid_date).model_dump()["time_stamp"]
        == model_dump_expected
    )

    assert json.loads(MySimpleDateModel(time_stamp=valid_date).model_dump_json()) == {
        "time_stamp": model_dump_expected.isoformat()
        if isinstance(model_dump_expected, date)
        else model_dump_expected,
    }


class MySimpleDateTimeModel(BaseModel):
    time_stamp: fhir_types.DateTimeType = Field(
        ..., alias="time_stamp", title="TimeStamp"
    )


@pytest.mark.parametrize(
    ("datetime_value", "model_dump_expected"),
    valid_instant_test_inputs
    + valid_date_test_inputs
    + [
        (
            datetime(2016, 9, 13, tzinfo=timezone.utc),
            datetime(2016, 9, 13, tzinfo=timezone.utc),
        ),  # valid datetime object
    ],
)
def test_datetime_type_valid(
    datetime_value: typing.Union[str, datetime],
    model_dump_expected: typing.Union[str, date, datetime],
):
    """ """
    if isinstance(model_dump_expected, str):
        assert DateTime.pattern.match(
            model_dump_expected
        ), "Expected value should match regex - checking test data"

    assert json.loads(
        MySimpleDateTimeModel(time_stamp=datetime_value).model_dump_json()
    ) == {
        "time_stamp": model_dump_expected.isoformat()
        if isinstance(model_dump_expected, (date, datetime))
        else model_dump_expected,
    }

    assert (
        MySimpleDateTimeModel(time_stamp=datetime_value).model_dump()["time_stamp"]
        == model_dump_expected
    )


@pytest.mark.parametrize(
    ("datetime_value", "error_message"),
    [
        (
            "2016-09-07T12:35:14",  # missing timezone
            "DateTime value string does not match spec regex",
        ),
        (
            "2016-09-07T12:35",  # missing minutes
            "DateTime value string does not match spec regex",
        ),
        (
            datetime.now(),  # missing timezone info
            "DateTime must be timezone aware",
        ),
    ],
)
def test_datetime_type_invalid(
    datetime_value: typing.Union[str, datetime], error_message: str
):
    """The time SHALL specified at least to the second and SHALL include a timezone offset. See https://hl7.org/fhir/datatypes.html#dateTime"""
    with pytest.raises(ValidationError, match=error_message):
        MySimpleDateTimeModel(time_stamp=datetime_value)


class MySimpleInstantModel(BaseModel):
    instant: fhir_types.InstantType = Field(..., alias="instant", title="Instant")


@pytest.mark.parametrize(
    ("instant_value", "model_dump_expected"),
    valid_instant_test_inputs,
)
def test_instant_type_valid(
    instant_value: typing.Union[str, datetime], model_dump_expected: datetime
):
    """ """
    assert (
        MySimpleInstantModel(instant=instant_value).model_dump()["instant"]
        == model_dump_expected
    )
    assert json.loads(
        MySimpleInstantModel(instant=instant_value).model_dump_json()
    ) == {"instant": model_dump_expected.isoformat()}


@pytest.mark.parametrize(
    ("instant_value", "error_message"),
    [
        (
            "2016-09-07T12:35:14",  # missing timezone
            "Instant value string does not match spec regex",
        ),
        (
            "2016-09-07T12:35",  # missing minutes
            "Instant value string does not match spec regex",
        ),
        (
            datetime.now(),  # missing timezone info
            "Instant must be timezone aware",
        ),
        (
            datetime.now().date(),  # missing timezone info
            "Instant must be timezone aware",
        ),
    ],
)
def test_instant_type_invalid(
    instant_value: typing.Union[str, datetime], error_message: str
):
    """The time SHALL specified at least to the second and SHALL include a timezone offset. See https://hl7.org/fhir/datatypes.html#instant"""
    with pytest.raises(ValidationError, match=error_message):
        MySimpleInstantModel(instant=instant_value)


class MySimpleTimeModel(BaseModel):
    time_value: fhir_types.TimeType = Field(..., alias="time_value", title="Time")


@pytest.mark.parametrize(
    ("time_value", "model_dump_expected"),
    [
        ("12:30:15", time(12, 30, 15)),
        ("12:30:15.250", time(12, 30, 15, 250000)),
        (time(12, 30, 15), time(12, 30, 15)),  # valid time object
    ],
)
def test_time_type_valid(
    time_value: typing.Union[str, time], model_dump_expected: time
):
    """valid times. See https://hl7.org/fhir/datatypes.html#time"""
    assert (
        MySimpleTimeModel(time_value=time_value).model_dump()["time_value"]
        == model_dump_expected
    )
    assert json.loads(MySimpleTimeModel(time_value=time_value).model_dump_json()) == {
        "time_value": model_dump_expected.isoformat()
    }


@pytest.mark.parametrize(
    ("model_class", "field_name", "leap_second_value"),
    [
        (MySimpleDateTimeModel, "time_stamp", "2016-12-31T23:59:60Z"),
        (MySimpleDateTimeModel, "time_stamp", "2016-12-31T23:59:60.500+00:00"),
        (MySimpleDateTimeModel, "time_stamp", "2016-12-31T18:59:60-05:00"),
        (MySimpleInstantModel, "instant", "2016-12-31T23:59:60Z"),
        (MySimpleInstantModel, "instant", "2016-12-31T23:59:60.500+00:00"),
        (MySimpleInstantModel, "instant", "2017-01-01T08:59:60+09:00"),
        (MySimpleTimeModel, "time_value", "23:59:60"),
        (MySimpleTimeModel, "time_value", "23:59:60.123"),
    ],
)
def test_leap_second_valid(
    model_class: typing.Type[BaseModel], field_name: str, leap_second_value: str
):
    """Leap seconds are allowed in dateTime, instant and time. Python's datetime
    cannot represent a second of 60, so the original string is kept and
    round-trips unchanged. See https://hl7.org/fhir/datatypes.html#primitive
    and nazrulworld/fhir.resources#212"""
    model = model_class(**{field_name: leap_second_value})
    assert model.model_dump()[field_name] == leap_second_value
    assert json.loads(model.model_dump_json()) == {field_name: leap_second_value}


@pytest.mark.parametrize(
    ("model_class", "field_name", "invalid_value", "error_message"),
    [
        (
            MySimpleTimeModel,
            "time_value",
            "23:60:60",  # invalid minutes
            "Time value string does not match spec regex",
        ),
        (
            MySimpleDateTimeModel,
            "time_stamp",
            "2016-12-31T23:59:61Z",  # only 60 is allowed as a leap second
            "DateTime value string does not match spec regex",
        ),
        (
            MySimpleDateTimeModel,
            "time_stamp",
            "2016-12-31T24:59:60Z",  # invalid hours
            "DateTime value string does not match spec regex",
        ),
        (
            MySimpleDateTimeModel,
            "time_stamp",
            "2016-02-30T23:59:60Z",  # invalid date
            "day value is outside expected range",
        ),
        (
            MySimpleInstantModel,
            "instant",
            "2016-12-31T23:59:60",  # missing timezone
            "Instant value string does not match spec regex",
        ),
        (
            MySimpleInstantModel,
            "instant",
            "2016-02-30T23:59:60Z",  # invalid date
            "day value is outside expected range",
        ),
    ],
)
def test_leap_second_invalid(
    model_class: typing.Type[BaseModel],
    field_name: str,
    invalid_value: str,
    error_message: str,
):
    """A leap second does not bypass the other date, time and timezone checks."""
    with pytest.raises(ValidationError, match=error_message):
        model_class(**{field_name: invalid_value})


@pytest.mark.parametrize(
    ("model_class", "field_name", "type_name"),
    [
        (MySimpleDateModel, "time_stamp", "Date"),
        (MySimpleDateTimeModel, "time_stamp", "DateTime"),
        (MySimpleInstantModel, "instant", "Instant"),
        (MySimpleTimeModel, "time_value", "Time"),
    ],
)
@pytest.mark.parametrize(
    "number_value",
    [0, 1.10, 202510, 20251001, decimal.Decimal("20251001")],
)
def test_date_time_types_reject_numbers(
    model_class: typing.Type[BaseModel],
    field_name: str,
    type_name: str,
    number_value: typing.Union[int, float, decimal.Decimal],
):
    """FHIR date, dateTime, instant and time values are strings. A number used
    to be read as a Unix timestamp, so 20251001 became 1970-08-23T09:16:41Z.
    See nazrulworld/fhir.resources#192"""
    with pytest.raises(
        ValidationError, match=f"{type_name} value must be a string, not a number"
    ):
        model_class(**{field_name: number_value})


def test_fhir_type_quantity():
    """Ensure that Quantity is correctly handled"""
    from pydantic import BaseModel

    from tests.fixtures.resources.quantity import Quantity

    class MyModel(BaseModel):
        size: Quantity

    _ = MyModel(size={"value": 10.101, "unit": "kg"})

    assert float(_.size.value) == 10.101, "Should be 10.101"
    serialized = _.size.model_dump_json()
    assert (
        '"10.101"' not in serialized
    ), f"Decimal values should not have quotes {serialized}"
