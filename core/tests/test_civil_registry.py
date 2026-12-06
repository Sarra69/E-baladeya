from datetime import date

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from core.models import (
    Application,
    Citizen,
    CivilStatusRecord,
    FamilyRelationship,
    MunicipalService,
    RegistryVerification,
    User,
)


class CivilRegistryModelTests(TestCase):

    def make_citizen(self, name, cin=None, dob=date(1980, 1, 1)):
        return Citizen.objects.create(
            cin=cin,
            first_name=name,
            last_name="Test",
            date_of_birth=dob,
            place_of_birth="Tunis",
        )

    def test_cin_must_be_eight_digits_and_unique(self):
        first = self.make_citizen("First", "12345678")

        with self.assertRaises(ValidationError):
            self.make_citizen("Duplicate", "12345678")

        with self.assertRaises(ValidationError):
            self.make_citizen("Short", "1234567")

        with self.assertRaises(ValidationError):
            self.make_citizen("Letters", "1234AB78")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Citizen.objects.bulk_create([
                    Citizen(
                        cin="12345678",
                        first_name="Database",
                        last_name="Duplicate",
                        date_of_birth=date(1980, 1, 1),
                        place_of_birth="Tunis",
                    )
                ])

        self.assertEqual(Citizen.objects.get(cin="12345678"), first)

    def test_multiple_citizens_can_have_no_cin(self):
        first = self.make_citizen("Minor One")
        second = self.make_citizen("Minor Two")

        self.assertIsNone(first.cin)
        self.assertIsNone(second.cin)
        self.assertEqual(Citizen.objects.filter(cin__isnull=True).count(), 2)

    def test_gender_is_persisted_with_citizen(self):
        citizen = self.make_citizen("Male Citizen", "12345670")
        citizen.gender = Citizen.Gender.MALE
        citizen.save()

        self.assertEqual(
            Citizen.objects.get(pk=citizen.pk).gender,
            Citizen.Gender.MALE,
        )

    def test_parent_relationship_and_derived_grandparent(self):
        grandparent = self.make_citizen("Grandparent", "12345671")
        parent = self.make_citizen("Parent", "12345672")
        child = self.make_citizen("Child", dob=date(2010, 1, 1))

        FamilyRelationship.objects.create(
            person=grandparent,
            related_person=parent,
            relationship_type=FamilyRelationship.RelationshipType.FATHER,
        )
        FamilyRelationship.objects.create(
            person=parent,
            related_person=child,
            relationship_type=FamilyRelationship.RelationshipType.MOTHER,
        )

        self.assertQuerySetEqual(child.parents.all(), [parent], transform=lambda x: x)
        self.assertQuerySetEqual(
            child.grandparents.all(),
            [grandparent],
            transform=lambda x: x,
        )

    def test_self_and_duplicate_relationships_are_rejected(self):
        first = self.make_citizen("First", "12345671")
        second = self.make_citizen("Second", "12345672")
        relationship_type = FamilyRelationship.RelationshipType.FATHER

        with self.assertRaises(ValidationError):
            FamilyRelationship.objects.create(
                person=first,
                related_person=first,
                relationship_type=relationship_type,
            )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                FamilyRelationship.objects.bulk_create([
                    FamilyRelationship(
                        person=first,
                        related_person=first,
                        relationship_type=relationship_type,
                    )
                ])

        FamilyRelationship.objects.create(
            person=first,
            related_person=second,
            relationship_type=relationship_type,
        )
        with self.assertRaises(ValidationError):
            FamilyRelationship.objects.create(
                person=first,
                related_person=second,
                relationship_type=relationship_type,
            )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                FamilyRelationship.objects.bulk_create([
                    FamilyRelationship(
                        person=first,
                        related_person=second,
                        relationship_type=relationship_type,
                    )
                ])

    def test_parent_relationship_cycle_is_rejected(self):
        parent = self.make_citizen("Parent", "12345671")
        child = self.make_citizen("Child", "12345672")

        FamilyRelationship.objects.create(
            person=parent,
            related_person=child,
            relationship_type=FamilyRelationship.RelationshipType.FATHER,
        )
        with self.assertRaises(ValidationError):
            FamilyRelationship.objects.create(
                person=child,
                related_person=parent,
                relationship_type=FamilyRelationship.RelationshipType.MOTHER,
            )

    def test_spouse_relationship_is_stored_once_and_reads_both_directions(self):
        first = self.make_citizen("First", "12345671")
        second = self.make_citizen("Second", "12345672")

        relationship = FamilyRelationship.objects.create(
            person=second,
            related_person=first,
            relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
        )

        with self.assertRaises(ValidationError):
            FamilyRelationship.objects.create(
                person=first,
                related_person=second,
                relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
            )

        self.assertLess(relationship.person_id, relationship.related_person_id)
        self.assertQuerySetEqual(
            first.spouses.all(),
            [second],
            transform=lambda x: x,
        )
        self.assertQuerySetEqual(
            second.spouses.all(),
            [first],
            transform=lambda x: x,
        )
        self.assertEqual(FamilyRelationship.objects.count(), 1)

    def test_birth_record_must_match_citizens_date_of_birth(self):
        citizen = self.make_citizen("Birth", "12345671")
        with self.assertRaises(ValidationError):
            CivilStatusRecord.objects.create(
                record_type=CivilStatusRecord.RecordType.BIRTH,
                citizen=citizen,
                event_date=date(1980, 1, 2),
                reference_number="TEST-BIRTH-BAD",
            )

        record = CivilStatusRecord.objects.create(
            record_type=CivilStatusRecord.RecordType.BIRTH,
            citizen=citizen,
            event_date=citizen.date_of_birth,
            reference_number="TEST-BIRTH-GOOD",
        )
        self.assertEqual(record.citizen, citizen)

    def test_death_record_is_source_of_truth_for_alive_status(self):
        citizen = self.make_citizen("Deceased", "12345671")
        self.assertTrue(citizen.is_alive)
        self.assertIsNone(citizen.date_of_death)

        death = CivilStatusRecord.objects.create(
            record_type=CivilStatusRecord.RecordType.DEATH,
            citizen=citizen,
            event_date=date(2020, 1, 1),
            reference_number="TEST-DEATH-GOOD",
        )
        citizen.refresh_from_db()
        self.assertFalse(citizen.is_alive)
        self.assertEqual(citizen.date_of_death, death.event_date)

        with self.assertRaises(ValidationError):
            CivilStatusRecord.objects.create(
                record_type=CivilStatusRecord.RecordType.DEATH,
                citizen=citizen,
                event_date=date(1979, 1, 1),
                reference_number="TEST-DEATH-BEFORE-BIRTH",
            )

    def test_marriage_record_requires_matching_spouse_relationship(self):
        first = self.make_citizen("First", "12345671")
        second = self.make_citizen("Second", "12345672")
        marriage_fields = {
            "record_type": CivilStatusRecord.RecordType.MARRIAGE,
            "citizen": first,
            "related_citizen": second,
            "event_date": date(2005, 1, 1),
        }

        with self.assertRaises(ValidationError):
            CivilStatusRecord.objects.create(
                reference_number="TEST-MARRIAGE-NO-LINK",
                **marriage_fields,
            )

        FamilyRelationship.objects.create(
            person=first,
            related_person=second,
            relationship_type=FamilyRelationship.RelationshipType.SPOUSE,
        )
        record = CivilStatusRecord.objects.create(
            reference_number="TEST-MARRIAGE-GOOD",
            **marriage_fields,
        )
        self.assertEqual(record.related_citizen, second)

    def test_marriage_record_rejects_same_citizen(self):
        citizen = self.make_citizen("Solo", "12345671")
        with self.assertRaises(ValidationError):
            CivilStatusRecord.objects.create(
                record_type=CivilStatusRecord.RecordType.MARRIAGE,
                citizen=citizen,
                related_citizen=citizen,
                event_date=date(2005, 1, 1),
                reference_number="TEST-MARRIAGE-SELF",
            )

    def test_registry_verification_links_application_and_registry_people(self):
        user = User.objects.create_user(
            email="registry-test@example.com",
            password="TestPassword!123",
        )
        service = MunicipalService.objects.create(
            name="Registry Test",
            slug="registry-test",
            category="Test",
            category_slug="test",
            description="Test service",
        )
        application = Application.objects.create(
            applicant=user,
            service=service,
        )
        citizen = self.make_citizen("Matched", "12345671")
        verification = RegistryVerification.objects.create(
            application=application,
            operation=RegistryVerification.Operation.IDENTITY,
            outcome=RegistryVerification.Outcome.VALID,
            subject_citizen=citizen,
            matched_citizen=citizen,
            details={"identifier_type": "CIN"},
        )

        self.assertEqual(application.registry_verifications.get(), verification)
        self.assertEqual(citizen.registry_verifications_as_subject.get(), verification)


class CivilRegistrySeedTests(TestCase):

    def test_seed_command_is_idempotent_and_creates_connected_records(self):
        call_command("seed_civil_registry")
        call_command("seed_civil_registry")

        self.assertEqual(Citizen.objects.count(), 20)
        self.assertEqual(
            Citizen.objects.filter(cin__isnull=True).count(),
            6,
        )
        self.assertEqual(
            FamilyRelationship.objects.filter(
                relationship_type__in=[
                    FamilyRelationship.RelationshipType.FATHER,
                    FamilyRelationship.RelationshipType.MOTHER,
                ]
            ).count(),
            24,
        )
        self.assertEqual(
            FamilyRelationship.objects.filter(
                relationship_type=FamilyRelationship.RelationshipType.SPOUSE
            ).count(),
            7,
        )
        self.assertEqual(CivilStatusRecord.objects.count(), 28)
        self.assertEqual(
            CivilStatusRecord.objects.filter(
                record_type=CivilStatusRecord.RecordType.BIRTH,
                status=CivilStatusRecord.Status.REGISTERED,
            ).count(),
            20,
        )
        self.assertEqual(
            CivilStatusRecord.objects.filter(
                record_type=CivilStatusRecord.RecordType.DEATH,
                status=CivilStatusRecord.Status.REGISTERED,
            ).count(),
            1,
        )
        self.assertEqual(
            CivilStatusRecord.objects.filter(
                record_type=CivilStatusRecord.RecordType.MARRIAGE,
                status=CivilStatusRecord.Status.REGISTERED,
            ).count(),
            7,
        )

        deceased = Citizen.objects.get(cin="10000001")
        self.assertFalse(deceased.is_alive)
        self.assertEqual(deceased.date_of_death, date(2018, 2, 11))

        for citizen in Citizen.objects.exclude(cin__isnull=True):
            self.assertRegex(citizen.cin, r"^[0-9]{8}$")
        self.assertTrue(
            Citizen.objects.get(cin="10000006").grandparents.filter(
                cin="10000001"
            ).exists()
        )
