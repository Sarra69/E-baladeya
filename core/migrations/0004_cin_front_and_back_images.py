from django.db import migrations


CERTIFICATE_SLUGS = (
    "birth-certificate-extract",
    "death-certificate-extract",
    "marriage-certificate-extract",
)


def configure_cin_side_documents(apps, schema_editor):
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
        )
        front = documents.filter(name="CIN front side").first()
        if front is None:
            front = documents.filter(
                name="CIN identity document",
            ).order_by("pk").first()
        if front is None:
            front = documents.filter(required=True).order_by("position", "pk").first()
        if front is None:
            front = RequiredDocument.objects.using(database).create(
                service_id=service.pk,
                name="CIN front side",
                description="Front-side image of the CIN identity document.",
                required=True,
                accepted_file_types="JPG, JPEG, PNG",
                position=1,
            )

        documents.exclude(pk=front.pk).update(required=False)
        front.name = "CIN front side"
        front.description = "Front-side image of the CIN identity document."
        front.required = True
        front.accepted_file_types = "JPG, JPEG, PNG"
        front.position = 1
        front.save(update_fields=[
            "name",
            "description",
            "required",
            "accepted_file_types",
            "position",
        ])

        back, _ = RequiredDocument.objects.using(database).update_or_create(
            service_id=service.pk,
            name="CIN back side",
            defaults={
                "description": "Back-side image of the CIN identity document.",
                "required": True,
                "accepted_file_types": "JPG, JPEG, PNG",
                "position": 2,
            },
        )
        documents.exclude(pk__in=(front.pk, back.pk)).update(required=False)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0003_single_cin_for_civil_certificates"),
    ]

    operations = [
        migrations.RunPython(
            configure_cin_side_documents,
            migrations.RunPython.noop,
        ),
    ]
