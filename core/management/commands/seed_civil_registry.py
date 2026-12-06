from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import (
    Citizen,
    CivilStatusRecord,
    FamilyRelationship,
)


CITIZENS = (
    ("01", "Hedi", "Ben Salem", date(1940, 3, 12), "Tunis", "Retired", True),
    ("02", "Najet", "Ben Salem", date(1943, 7, 4), "Tunis", "Retired", False),
    ("03", "Sami", "Ben Salem", date(1964, 5, 16), "Tunis", "Teacher", False),
    ("04", "Leila", "Ben Salem", date(1967, 9, 21), "Tunis", "Nurse", False),
    ("05", "Amel", "Trabelsi", date(1966, 2, 8), "Sfax", "Accountant", False),
    ("06", "Youssef", "Ben Salem", date(1988, 1, 25), "Tunis", "Engineer", False),
    ("07", "Mariem", "Ben Salem", date(1992, 4, 11), "Tunis", "Designer", False),
    ("08", "Karim", "Mansour", date(1990, 6, 3), "Sousse", "Pharmacist", False),
    ("09", "Amina", "Ben Salem", date(2013, 10, 9), "Tunis", "", False),
    ("10", "Nabil", "Kallel", date(1965, 12, 1), "Monastir", "Merchant", False),
    ("11", "Walid", "Kallel", date(1988, 8, 14), "Tunis", "Accountant", False),
    ("12", "Ines", "Kallel", date(1991, 11, 6), "Tunis", "Lawyer", False),
    ("13", "Hana", "Jaziri", date(1990, 2, 17), "Sfax", "Doctor", False),
    ("14", "Lina", "Ben Salem", date(2020, 3, 5), "Tunis", "", False),
    ("15", "Adam", "Ben Salem", date(2022, 7, 19), "Tunis", "", False),
    ("16", "Salim", "Mansour", date(2018, 1, 30), "Sousse", "", False),
    ("17", "Rim", "Gharbi", date(1990, 9, 27), "Nabeul", "Accountant", False),
    ("18", "Yasmine", "Kallel", date(2021, 5, 22), "Tunis", "", False),
    ("19", "Mehdi", "Ayari", date(1989, 4, 2), "Kairouan", "Architect", False),
    ("20", "Nour", "Kallel", date(2023, 2, 13), "Tunis", "", False),
)

# Parent is stored as person; child is stored as related_person.
PARENT_LINKS = (
    ("01", "03", FamilyRelationship.RelationshipType.FATHER),
    ("02", "03", FamilyRelationship.RelationshipType.MOTHER),
    ("01", "04", FamilyRelationship.RelationshipType.FATHER),
    ("02", "04", FamilyRelationship.RelationshipType.MOTHER),
    ("03", "06", FamilyRelationship.RelationshipType.FATHER),
    ("05", "06", FamilyRelationship.RelationshipType.MOTHER),
    ("03", "07", FamilyRelationship.RelationshipType.FATHER),
    ("05", "07", FamilyRelationship.RelationshipType.MOTHER),
    ("03", "09", FamilyRelationship.RelationshipType.FATHER),
    ("05", "09", FamilyRelationship.RelationshipType.MOTHER),
    ("10", "11", FamilyRelationship.RelationshipType.FATHER),
    ("04", "11", FamilyRelationship.RelationshipType.MOTHER),
    ("10", "12", FamilyRelationship.RelationshipType.FATHER),
    ("04", "12", FamilyRelationship.RelationshipType.MOTHER),
    ("06", "14", FamilyRelationship.RelationshipType.FATHER),
    ("13", "14", FamilyRelationship.RelationshipType.MOTHER),
    ("06", "15", FamilyRelationship.RelationshipType.FATHER),
    ("13", "15", FamilyRelationship.RelationshipType.MOTHER),
    ("08", "16", FamilyRelationship.RelationshipType.FATHER),
    ("07", "16", FamilyRelationship.RelationshipType.MOTHER),
    ("11", "18", FamilyRelationship.RelationshipType.FATHER),
    ("17", "18", FamilyRelationship.RelationshipType.MOTHER),
    ("19", "20", FamilyRelationship.RelationshipType.FATHER),
    ("12", "20", FamilyRelationship.RelationshipType.MOTHER),
)

MARRIAGES = (
    ("01", "02", date(1962, 6, 14)),
    ("03", "05", date(1986, 8, 23)),
    ("04", "10", date(1988, 4, 9)),
    ("06", "13", date(2015, 9, 12)),
    ("07", "08", date(2016, 5, 21)),
    ("11", "17", date(2014, 7, 19)),
    ("12", "19", date(2015, 10, 3)),
)


class Command(BaseCommand):
    help = "Seed the connected, fictional 20-citizen civil registry."

    @transaction.atomic
    def handle(self, *args, **options):
        citizens_by_code = {}
        for code, first_name, last_name, dob, birth_place, occupation, _ in CITIZENS:
            cin = f"100000{int(code):02d}" if dob.year <= 2008 else None
            lookup = (
                {"cin": cin}
                if cin
                else {
                    "first_name": first_name,
                    "last_name": last_name,
                    "date_of_birth": dob,
                }
            )
            citizen, _ = Citizen.objects.update_or_create(
                **lookup,
                defaults={
                    "cin": cin,
                    "first_name": first_name,
                    "last_name": last_name,
                    "date_of_birth": dob,
                    "place_of_birth": birth_place,
                    "occupation": occupation,
                },
            )
            citizens_by_code[code] = citizen

        for parent_code, child_code, relation_type in PARENT_LINKS:
            FamilyRelationship.objects.update_or_create(
                person=citizens_by_code[parent_code],
                related_person=citizens_by_code[child_code],
                defaults={"relationship_type": relation_type},
            )

        for first_code, second_code, _ in MARRIAGES:
            first = citizens_by_code[first_code]
            second = citizens_by_code[second_code]
            if first.pk > second.pk:
                first, second = second, first
            FamilyRelationship.objects.update_or_create(
                person=first,
                related_person=second,
                defaults={
                    "relationship_type":
                        FamilyRelationship.RelationshipType.SPOUSE
                },
            )

        for code, citizen in citizens_by_code.items():
            CivilStatusRecord.objects.update_or_create(
                reference_number=f"SIM-BIRTH-{code}",
                defaults={
                    "record_type": CivilStatusRecord.RecordType.BIRTH,
                    "citizen": citizen,
                    "related_citizen": None,
                    "event_date": citizen.date_of_birth,
                    "status": CivilStatusRecord.Status.REGISTERED,
                },
            )

        deceased = citizens_by_code["01"]
        CivilStatusRecord.objects.update_or_create(
            reference_number="SIM-DEATH-01",
            defaults={
                "record_type": CivilStatusRecord.RecordType.DEATH,
                "citizen": deceased,
                "related_citizen": None,
                "event_date": date(2018, 2, 11),
                "status": CivilStatusRecord.Status.REGISTERED,
            },
        )

        for index, (first_code, second_code, event_date) in enumerate(
            MARRIAGES,
            start=1,
        ):
            CivilStatusRecord.objects.update_or_create(
                reference_number=f"SIM-MARRIAGE-{index:02d}",
                defaults={
                    "record_type": CivilStatusRecord.RecordType.MARRIAGE,
                    "citizen": citizens_by_code[first_code],
                    "related_citizen": citizens_by_code[second_code],
                    "event_date": event_date,
                    "status": CivilStatusRecord.Status.REGISTERED,
                },
            )

        seeded_citizens = list(citizens_by_code.values())
        seeded_count = len({citizen.pk for citizen in seeded_citizens})
        with_cin_count = sum(
            citizen.cin is not None
            for citizen in seeded_citizens
        )
        without_cin_count = seeded_count - with_cin_count
        if (
            seeded_count != 20
            or with_cin_count != 14
            or without_cin_count != 6
        ):
            raise CommandError(
                "The seeded registry must contain 20 unique citizens, "
                "including 14 with CIN and 6 without CIN."
            )

        self.stdout.write(self.style.SUCCESS(
            "Fictional civil registry seeded successfully."
        ))
        self.stdout.write(
            "Citizens: 20 (14 with CIN, 6 minors without CIN)"
        )
        self.stdout.write(
            f"Parent-child relationships: {len(PARENT_LINKS)}"
        )
        self.stdout.write(
            f"Spouse relationships: {len(MARRIAGES)}"
        )
        self.stdout.write("Birth records: 20; death records: 1; marriage records: 7")
