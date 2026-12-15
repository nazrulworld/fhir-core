import platform

import lxml.etree  # type: ignore

from fhir_core import xml_utils
from tests.fixtures.resources.patient import Patient

from .fixtures import (
    STATIC_PATH_JSON_EXAMPLES,
    STATIC_PATH_XML_EXAMPLES,
    STATIC_PATH_XML_SCHEMA,
    FhirPrimitiveTypesModel,
    should_ignore_xml_schema_test,
)

__author__ = "Md Nazrul Islam"
__email__ = "email2nazrul@gmail.com>"


def test_xml_represent():
    """ """
    model = FhirPrimitiveTypesModel(
        booleanTypeRequired=False,
        stringTypeRequired="My String",
        stringListTypeRequired=["line"],
        uuidTypeRequired="0f617818-ee6a-4d11-86ff-cf5924038f27",
        dateTypeRequired="1970-01-01",
        base64BinaryTypeRequired="QUxMLUlOLU9ORQ==",
        urlTypeNotRequired="https://schemas.xmlsoap.org/soap/encoding/",
    )
    assert (
        xml_utils.xml_represent(
            model.__class__.model_fields["booleanTypeRequired"],
            model.booleanTypeRequired,
        )
        == "false"
    )
    assert (
        xml_utils.xml_represent(
            model.__class__.model_fields["base64BinaryTypeRequired"],
            model.base64BinaryTypeRequired,
        ).strip()
        == "QUxMLUlOLU9ORQ=="
    )

    assert (
        xml_utils.xml_represent(
            model.__class__.model_fields["uuidTypeRequired"], model.uuidTypeRequired
        )
        == "urn:uuid:0f617818-ee6a-4d11-86ff-cf5924038f27"
    )
    assert (
        xml_utils.xml_represent(
            model.__class__.model_fields["urlTypeNotRequired"], model.urlTypeNotRequired
        )
        == "https://schemas.xmlsoap.org/soap/encoding/"
    )
    assert (
        xml_utils.xml_represent(
            model.__class__.model_fields["dateTypeRequired"], model.dateTypeRequired
        )
        == "1970-01-01"
    )


def test_xml_node_patient_resource():
    """ """
    patient_fhir = Patient.model_validate_json(
        (STATIC_PATH_JSON_EXAMPLES / "patient-example.json").read_bytes()
    )
    patient_node = xml_utils.Node.from_fhir_obj(patient_fhir)
    if should_ignore_xml_schema_test():
        return 1 == 1
    schema = lxml.etree.XMLSchema(file=str(STATIC_PATH_XML_SCHEMA / "patient.xsd"))
    xmlparser = lxml.etree.XMLParser(schema=schema)
    try:
        patient_node.validate(patient_node, xmlparser=xmlparser)
    except ValueError:
        raise AssertionError("code should not come here!")


def test_xml_node_from_subclass_of_versioned_model():
    """A user subclass keeps its parent's FHIR version prefix.

    Regression test for nazrulworld/fhir.resources#209: the version prefix was
    taken from the model's own module, so a subclass declared outside the
    generated package resolved to no version and model_dump_xml raised
    ValueError.
    """

    class MyPatient(Patient):
        pass

    patient = MyPatient.model_validate_json(
        (STATIC_PATH_JSON_EXAMPLES / "patient-example.json").read_bytes()
    )
    # Raised ValueError before the fix
    node = xml_utils.Node.from_fhir_obj(patient)
    assert node.name == "Patient"


def test_element_to_node():
    """ """
    from tests.fixtures.resources.patient import Patient

    if should_ignore_xml_schema_test():
        return 1 == 1
    schema = lxml.etree.XMLSchema(file=str(STATIC_PATH_XML_SCHEMA / "patient.xsd"))
    xmlparser = lxml.etree.XMLParser(schema=schema)
    element = lxml.etree.fromstring(
        (
            STATIC_PATH_XML_EXAMPLES / "patient-example-f001-pieter(f001).xml"
        ).read_bytes(),
        parser=xmlparser,
    )
    patient_node = xml_utils.Node.from_element(element, fhir_class=Patient)
    try:
        patient_node.validate(patient_node.to_xml(), xmlparser=xmlparser)
    except ValueError:
        raise AssertionError("Code should not come here!")


def test_model_obj_xml_file():
    """ """
    patient = xml_utils.xml_loads(
        Patient,
        (
            STATIC_PATH_XML_EXAMPLES
            / "patient-example-sex-and-gender(patient-example-sex-and-gender).xml"
        ).read_bytes(),
    )
    if should_ignore_xml_schema_test():
        return 1 == 1
    # with parser parameter
    schema = lxml.etree.XMLSchema(file=str(STATIC_PATH_XML_SCHEMA / "patient.xsd"))
    xmlparser = lxml.etree.XMLParser(schema=schema)
    patient2 = xml_utils.xml_loads(
        Patient,
        (
            STATIC_PATH_XML_EXAMPLES
            / "patient-example-sex-and-gender(patient-example-sex-and-gender).xml"
        ).read_bytes(),
        xmlparser,
    )
    patient3 = xml_utils.xml_loads(
        Patient,
        (
            STATIC_PATH_XML_EXAMPLES
            / "patient-example-sex-and-gender(patient-example-sex-and-gender).xml"
        ).read_bytes(),
    )
    assert patient == patient2
    patient3.text = None
    patient.text = None
    # patient.contained[0].text = None
    # patient3.contained[0].text = None
    assert patient3 == patient


def test_xml_node_patient_resource_with_summary_mode():
    """ """
    patient_fhir = Patient.model_validate_json(
        (STATIC_PATH_JSON_EXAMPLES / "patient-example.json").read_bytes()
    )
    patient_fhir.__fhir_serialization_summary_only__ = True
    patient_node = xml_utils.Node.from_fhir_obj(patient_fhir)
    pat_byte = patient_node.to_string()

    assert b"<text>" not in pat_byte

    patient_fhir.__fhir_serialization_summary_only__ = False
    patient_node = xml_utils.Node.from_fhir_obj(patient_fhir)
    pat_byte2 = patient_node.to_string()
    assert b"<text>" in pat_byte2


def test_xml_repeating_primitive_with_only_extensions():
    """A repeating primitive element may carry extensions and no value.

    ``<given>`` below has an extension but no ``value`` attribute, which is
    ``"_given": [{"extension": [...]}]`` without ``given`` in JSON. Loading it
    raised ``KeyError: 'given'``.
    """
    xml = (
        b'<Patient xmlns="http://hl7.org/fhir"><name><family value="Doe"/>'
        b'<given><extension url="http://example.org/fhir/ext">'
        b'<valueCode value="unknown"/></extension></given></name></Patient>'
    )
    patient = xml_utils.xml_loads(Patient, xml)
    name = patient.name[0]
    assert name.given is None
    assert len(name.given__ext) == 1
    assert name.given__ext[0].extension[0].valueCode == "unknown"
    assert patient.model_dump_xml(xml_declaration=False) == xml


def test_xml_repeating_primitive_extension_keeps_its_position():
    """An extension on a value-less entry stays on that entry, not the next one."""
    xml = (
        b'<Patient xmlns="http://hl7.org/fhir"><name><family value="Doe"/>'
        b'<given><extension url="http://example.org/fhir/ext">'
        b'<valueCode value="unknown"/></extension></given>'
        b'<given value="Ann"/></name></Patient>'
    )
    patient = xml_utils.xml_loads(Patient, xml)
    name = patient.name[0]
    assert name.given == [None, "Ann"]
    assert name.given__ext[0].extension[0].valueCode == "unknown"
    assert name.given__ext[1] is None
    assert patient.model_dump_xml(xml_declaration=False) == xml


def test_xml_primitive_element_id_is_an_attribute():
    """The id of a primitive element is an ``id`` attribute in XML.

    It is ``"_birthDate": {"id": ...}`` in JSON. It was dropped when writing
    XML and ignored when reading it.
    """
    xml = (
        b'<Patient xmlns="http://hl7.org/fhir"><active value="true" id="a1"/>'
        b'<name><given value="Ann"/><given value="Bo" id="g2"/></name>'
        b'<birthDate value="1970-03-30" id="b1"/></Patient>'
    )
    patient = xml_utils.xml_loads(Patient, xml)
    assert patient.active__ext.id == "a1"
    assert patient.name[0].given__ext[0] is None
    assert patient.name[0].given__ext[1].id == "g2"
    assert patient.birthDate__ext.id == "b1"
    assert patient.model_dump_xml(xml_declaration=False) == xml


def test_xml_complex_element_id_is_an_attribute():
    """The id of a complex element is an ``id`` attribute, not an ``<id>`` child.

    A resource id stays an ``<id>`` element, also for contained resources.
    """
    patient = Patient.model_validate(
        {
            "resourceType": "Patient",
            "id": "p1",
            "contained": [{"resourceType": "Patient", "id": "c1"}],
            "name": [{"id": "n1", "family": "Doe"}],
        }
    )
    xml = (
        b'<Patient xmlns="http://hl7.org/fhir"><id value="p1"/>'
        b'<contained><Patient><id value="c1"/></Patient></contained>'
        b'<name id="n1"><family value="Doe"/></name></Patient>'
    )
    assert patient.model_dump_xml(xml_declaration=False) == xml
    assert xml_utils.xml_loads(Patient, xml) == patient
    if should_ignore_xml_schema_test():
        return
    schema = lxml.etree.XMLSchema(file=str(STATIC_PATH_XML_SCHEMA / "patient.xsd"))
    assert schema.validate(lxml.etree.fromstring(xml))


def test_xml_narrative_keeps_non_ascii_text():
    """Loading an XHTML narrative from XML keeps non-ASCII characters as text.

    ``etree.tostring`` without an encoding writes ASCII and turns every other
    character into a numeric character reference (``&#29579;`` for ``王``).
    """
    div = '<div xmlns="http://www.w3.org/1999/xhtml">合成範例：王小明 Zoë</div>'
    patient = Patient.model_validate(
        {
            "resourceType": "Patient",
            "id": "p1",
            "text": {"status": "generated", "div": div},
        }
    )
    xml = patient.model_dump_xml(xml_declaration=False)
    assert "合成範例：王小明 Zoë".encode("utf-8") in xml
    loaded = xml_utils.xml_loads(Patient, xml)
    assert loaded.text.div == div
    assert "&#" not in loaded.text.div
    assert loaded == patient
