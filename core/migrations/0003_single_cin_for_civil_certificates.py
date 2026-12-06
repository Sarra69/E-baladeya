from django.db import migrations


CERTIFICATE_SLUGS = (
    "birth-certificate-extract",
    "death-certificate-extract",
    "marriage-certificate-extract",
)
CIN_DOCUMENT_NAME = "CIN identity document"


def configure_certificate_documents(apps, schema_editor):
    MunicipalService = apps.get_model("core", "MunicipalService")
    RequiredDocument = apps.get_model("core", "RequiredDocument")
    database = schema_editor.connection.alias

    for slug in CERTIFICATE_SLUGS:
        service = MunicipalService.objects.using(database).filter(
            slug=slug,
        ).first()
        if service is None:
            continue

        documents = RequiredDocument.objects.using(database).filter(
            service_id=service.pk,
        ).order_by("position", "pk")
        cin_document = documents.filter(name=CIN_DOCUMENT_NAME).first()
        if cin_document is None:
            cin_document = documents.filter(required=True).first()
        if cin_document is None:
            cin_document = documents.first()

        if cin_document is None:
            cin_document = RequiredDocument.objects.using(database).create(
                service_id=service.pk,
                name=CIN_DOCUMENT_NAME,
                description=(
                    "Upload one image of the CIN required for this "
                    "certificate request."
                ),
                required=True,
                accepted_file_types="JPG, PNG",
                position=1,
            )
        else:
            documents.exclude(pk=cin_document.pk).update(required=False)
            cin_document.name = CIN_DOCUMENT_NAME
            cin_document.description = (
                "Upload one image of the CIN required for this "
                "certificate request."
            )
            cin_document.required = True
            cin_document.accepted_file_types = "JPG, PNG"
            cin_document.position = 1
            cin_document.save(update_fields=[
                "name",
                "description",
                "required",
                "accepted_file_types",
                "position",
            ])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_citizen_civilstatusrecord_familyrelationship_and_more"),
    ]

    operations = [
        migrations.RunPython(
            configure_certificate_documents,
            migrations.RunPython.noop,
        ),
    ]
