"""
Authentic Tunisian municipal services catalogue (البلدية في تونس).
Verified against official Tunisian municipal competencies (sicad.gov.tn / commune-tunis.gov.tn).
Services outside municipal jurisdiction (e.g., Police Residence Certificate, Governorate Taxi
License, ONPF Land Registry) are excluded.
"""

SERVICES = [
    # --- Civil Status (الحالة المدنية) ---
    {
        'slug': 'birth-certificate-extract',
        'name': 'Birth certificate extract',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Request an official extract from the municipal civil status birth register.',
        'eligibility': 'The person concerned, parent, or legal representative',
        'fee': '0.500 TND (fiscal stamp)',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'marriage-certificate-extract',
        'name': 'Marriage certificate extract',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Obtain an official extract of a marriage record held by the municipality.',
        'eligibility': 'Either spouse or legal representative',
        'fee': '0.500 TND (fiscal stamp)',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'death-certificate-extract',
        'name': 'Death certificate extract',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Request an official extract of a registered death record.',
        'eligibility': 'Relative or legal representative',
        'fee': '0.500 TND (fiscal stamp)',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'birth-registration',
        'name': 'Birth registration',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Declare a newborn birth within 10 days and register the official birth act.',
        'eligibility': 'Father, mother, or legal representative',
        'fee': 'Free',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'marriage-contract',
        'name': 'Marriage contract',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Submit the civil status file to conclude a marriage contract at the municipality.',
        'eligibility': 'Both future spouses',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'death-registration',
        'name': 'Death registration',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Declare a death within 3 days and establish the municipal death record.',
        'eligibility': 'Relative or declarant',
        'fee': 'Free',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'family-book-first-issuance',
        'name': 'Family book — first issuance',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Request the family book (الدفتر العائلي) after marriage registration.',
        'eligibility': 'Head of household or spouse',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'family-book-duplicate',
        'name': 'Family book — duplicate',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Request a duplicate family book in case of loss or damage.',
        'eligibility': 'Family book holder or spouse',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Civil Status Office',
    },
    {
        'slug': 'burial-authorization',
        'name': 'Burial authorization',
        'category': 'Civil status',
        'category_slug': 'civil-status',
        'description': 'Obtain a municipal burial permit within the commune territory.',
        'eligibility': 'Relative or legal representative',
        'fee': 'Free',
        'issuing_authority': 'Civil Status Office',
    },
    # --- Certification (التعريف والمطابقة) ---
    {
        'slug': 'signature-legalization',
        'name': 'Signature legalization',
        'category': 'Certification',
        'category_slug': 'certification',
        'description': 'Authenticate a personal signature on an administrative or private document.',
        'eligibility': 'The signatory in person with National ID (CIN)',
        'fee': '0.750 TND per signature',
        'issuing_authority': 'Municipal Administration',
    },
    {
        'slug': 'copy-conformity-certification',
        'name': 'Certification of conformity of copies to originals',
        'category': 'Certification',
        'category_slug': 'certification',
        'description': 'Certify that document copies conform to the original documents.',
        'eligibility': 'Document holder or representative',
        'fee': '0.750 TND per copy',
        'issuing_authority': 'Municipal Administration',
    },
    # --- Urbanism & Construction (التهيئة العمرانية والبناء) ---
    {
        'slug': 'building-permit',
        'name': 'Building permit',
        'category': 'Urbanism & construction',
        'category_slug': 'urbanism',
        'description': 'Apply for a municipal permit to build, renovate, or extend a property.',
        'eligibility': 'Property owner or mandated architect',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Urban Planning Department',
    },
    {
        'slug': 'subdivision-approval',
        'name': 'Subdivision approval',
        'category': 'Urbanism & construction',
        'category_slug': 'urbanism',
        'description': 'Submit a land subdivision project for municipal urban-planning approval.',
        'eligibility': 'Landowner or authorized developer',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Urban Planning Department',
    },
    # --- Public Space & Local Authorizations (الملك العمومي والتراخيص البلدية) ---
    {
        'slug': 'sidewalk-occupation-permit',
        'name': 'Sidewalk occupation permit',
        'category': 'Public space & traffic',
        'category_slug': 'public-space',
        'description': 'Request temporary occupation of part of a municipal sidewalk for a business or works.',
        'eligibility': 'Business operator or property owner',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Municipal Traffic & Public Space Department',
    },
    {
        'slug': 'street-naming-certificate',
        'name': 'Street naming & numbering certificate',
        'category': 'Public space & traffic',
        'category_slug': 'public-space',
        'description': 'Obtain an official municipal certificate confirming street name and building number.',
        'eligibility': 'Property owner or resident',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Municipal Administration',
    },
    {
        'slug': 'family-ceremony-authorization',
        'name': 'Family ceremony authorization',
        'category': 'Local authorizations',
        'category_slug': 'authorizations',
        'description': 'Request municipal authorization for hosting a family ceremony.',
        'eligibility': 'Adult organizer',
        'fee': 'According to municipal tariff',
        'issuing_authority': 'Municipal Administration',
    },
]

SERVICES_BY_SLUG = {service['slug']: service for service in SERVICES}

for service in SERVICES:
    service['processing_type'] = (
        'Instant service'
        if service['slug'] in {
            'birth-certificate-extract',
            'marriage-certificate-extract',
            'death-certificate-extract',
            'signature-legalization',
            'copy-conformity-certification',
        }
        else 'Administrative review'
    )

# Authentic Tunisian required documents (verified against sicad.gov.tn / commune-tunis.gov.tn)
REQUIRED_DOCUMENTS = {
    'birth-certificate-extract': [
        {
            'name': 'CIN front side',
            'description': 'Clear image of the front side of your Tunisian National ID card (CIN).',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
        {
            'name': 'CIN back side',
            'description': 'Clear image of the back side of the same Tunisian CIN.',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
    ],
    'marriage-certificate-extract': [
        {
            'name': 'CIN front side',
            'description': 'Clear image of the front side of either spouse’s Tunisian CIN.',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
        {
            'name': 'CIN back side',
            'description': 'Clear image of the back side of the same Tunisian CIN.',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
    ],
    'death-certificate-extract': [
        {
            'name': 'CIN front side',
            'description': 'Clear image of the front side of the applicant’s Tunisian CIN.',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
        {
            'name': 'CIN back side',
            'description': 'Clear image of the back side of the same Tunisian CIN.',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
    ],
    'birth-registration': [
        {
            'name': 'Medical birth certificate',
            'description': 'Birth attestation issued by the hospital, clinic, or midwife.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Parents National ID cards (CIN)',
            'description': 'Copies of both parents’ Tunisian National ID cards.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Marriage extract or family book',
            'description': 'Marriage certificate extract or family book page.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'marriage-contract': [
        {
            'name': 'Birth extracts of both spouses',
            'description': 'Recent birth certificate extracts (less than 20 days old).',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Premarital medical certificates',
            'description': 'Official premarital medical certificates for both spouses.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'CIN copies of spouses and witnesses',
            'description': 'National ID copies of both future spouses and two witnesses.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'death-registration': [
        {
            'name': 'Medical death certificate',
            'description': 'Medical certificate confirming the date and cause of death.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Deceased CIN or birth extract',
            'description': 'National ID card or birth extract of the deceased person.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Declarant National ID card (CIN)',
            'description': 'National ID card of the person declaring the death.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'family-book-first-issuance': [
        {
            'name': 'Marriage certificate extract',
            'description': 'Official extract of the registered marriage contract.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Birth extracts of both spouses',
            'description': 'Birth extracts of the husband and wife.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Head of household CIN copy',
            'description': 'Copy of the head of household’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Passport-size photograph',
            'description': 'Recent ID photograph of the head of household.',
            'required': True,
            'accepted_file_types': 'JPG, JPEG, PNG',
        },
    ],
    'family-book-duplicate': [
        {
            'name': 'Head of household CIN copy',
            'description': 'Copy of the family book holder’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Loss declaration or marriage extract',
            'description': 'Loss/damage declaration or marriage extract for re-issuance.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'burial-authorization': [
        {
            'name': 'Medical death certificate',
            'description': 'Medical certificate establishing the death.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Death certificate extract',
            'description': 'Registered municipal death extract.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Copy of the applicant’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'signature-legalization': [
        {
            'name': 'Document to legalize',
            'description': 'Document bearing the signature to be legalized.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Valid Tunisian National ID card of the signatory.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'copy-conformity-certification': [
        {
            'name': 'Original document',
            'description': 'Scan of the original official document.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Copy to certify',
            'description': 'Copy requested for conformity certification.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Valid Tunisian National ID card of the applicant.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'building-permit': [
        {
            'name': 'Property title (ONPF)',
            'description': 'Land title or official proof of ownership / right to build.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Architectural plans & technical sheet',
            'description': 'Plans signed by a registered architect and technical sheet.',
            'required': True,
            'accepted_file_types': 'PDF',
        },
        {
            'name': 'Municipal tax clearance certificate',
            'description': 'Receipt confirming payment of municipal property taxes (Quitus).',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Copy of the property owner’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'subdivision-approval': [
        {
            'name': 'Property title (ONPF)',
            'description': 'Official land ownership title for the parcel to subdivide.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Subdivision plan',
            'description': 'Technical subdivision layout and parcel plan.',
            'required': True,
            'accepted_file_types': 'PDF',
        },
        {
            'name': 'Municipal tax clearance certificate',
            'description': 'Municipal tax payment clearance certificate (Quitus).',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Copy of the landowner’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'sidewalk-occupation-permit': [
        {
            'name': 'National Business Register extract (RNE)',
            'description': 'Recent extract from the Registre National des Entreprises (RNE).',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Municipal tax clearance certificate',
            'description': 'Receipt confirming municipal tax clearance (Quitus).',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Site plan & requested area',
            'description': 'Sketch showing exact location and dimensions of occupation.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Copy of the applicant’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'street-naming-certificate': [
        {
            'name': 'Property title or STEG/SONEDE bill',
            'description': 'Property ownership proof or recent STEG / SONEDE utility bill.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Copy of the applicant’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
    'family-ceremony-authorization': [
        {
            'name': 'Applicant National ID card (CIN)',
            'description': 'Copy of the organizer’s Tunisian National ID card.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
        {
            'name': 'Signed request specifying date & venue',
            'description': 'Written request indicating ceremony date, time, and venue.',
            'required': True,
            'accepted_file_types': 'PDF, JPG, PNG',
        },
    ],
}

for service in SERVICES:
    service['required_documents'] = REQUIRED_DOCUMENTS[service['slug']]
    service['required_documents_count'] = len(service['required_documents'])

SUMMARY_DETAILS = {
    'birth-certificate-extract': [('Issued by', 'Civil Status Office'), ('Delivery', 'Online PDF + QR'), ('Processing', 'Instant after verification')],
    'marriage-certificate-extract': [('Issued by', 'Civil Status Office'), ('Delivery', 'Online PDF + QR'), ('Processing', 'Instant after verification')],
    'death-certificate-extract': [('Issued by', 'Civil Status Office'), ('Delivery', 'Online PDF + QR'), ('Processing', 'Instant after verification')],
    'birth-registration': [('Issued by', 'Civil Status Office'), ('Delivery', 'Municipal counter'), ('Processing', 'Administrative review')],
    'marriage-contract': [('Issued by', 'Civil Status Office'), ('Delivery', 'Municipal counter'), ('Processing', 'Administrative review')],
    'death-registration': [('Issued by', 'Civil Status Office'), ('Delivery', 'Municipal counter'), ('Processing', 'Administrative review')],
    'family-book-first-issuance': [('Issued by', 'Civil Status Office'), ('Delivery', 'Municipal counter'), ('Processing', 'Administrative review')],
    'family-book-duplicate': [('Issued by', 'Civil Status Office'), ('Delivery', 'Municipal counter'), ('Processing', 'Administrative review')],
    'burial-authorization': [('Issued by', 'Civil Status Office'), ('Delivery', 'Municipal counter'), ('Processing', 'Urgent administrative review')],
    'signature-legalization': [('Issued by', 'Municipal Administration'), ('Delivery', 'Online / Counter'), ('Processing', 'Instant / Counter')],
    'copy-conformity-certification': [('Issued by', 'Municipal Administration'), ('Delivery', 'Online / Counter'), ('Processing', 'Instant / Counter')],
    'building-permit': [('Issued by', 'Urban Planning Department'), ('Delivery', 'Municipal decision PDF'), ('Processing', 'Technical review')],
    'subdivision-approval': [('Issued by', 'Urban Planning Department'), ('Delivery', 'Municipal decision PDF'), ('Processing', 'Technical review')],
    'sidewalk-occupation-permit': [('Issued by', 'Traffic & Public Space Dept.'), ('Delivery', 'Municipal decision PDF'), ('Processing', 'Administrative review')],
    'street-naming-certificate': [('Issued by', 'Municipal Administration'), ('Delivery', 'Online PDF + QR'), ('Processing', 'Administrative review')],
    'family-ceremony-authorization': [('Issued by', 'Municipal Administration'), ('Delivery', 'Online PDF + QR'), ('Processing', 'Administrative review')],
}

for service in SERVICES:
    service['summary_details'] = [
        {'label': label, 'value': value}
        for label, value in SUMMARY_DETAILS[service['slug']]
    ]
