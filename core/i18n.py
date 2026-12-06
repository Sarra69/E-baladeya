SUPPORTED_LANGUAGES = ("en", "fr", "ar")
DEFAULT_LANGUAGE = "en"
SESSION_LANGUAGE_KEY = "ebaladiya_lang"

# ==============================================================================
# 1. FULL UI TRANSLATIONS (Natural Tunisian Arabic, French, English)
# ==============================================================================
TRANSLATIONS = {
    "en": {
        "lang_code": "en",
        "dir": "ltr",
        # Navigation
        "nav_services": "Services",
        "nav_how": "How it works",
        "nav_trust": "Trust & privacy",
        "nav_help": "Help",
        "nav_dashboard": "My Space",
        "nav_admin_portal": "Administration",
        "nav_analytics": "Analytics",
        "nav_notifications": "Alerts",
        "nav_profile": "Profile",
        "nav_login": "Log in",
        "nav_logout": "Log out",
        "nav_register": "Create account",
        # Homepage
        "hero_eyebrow": "Republic of Tunisia · Digital Municipal Portal",
        "hero_title_start": "The digital portal for",
        "hero_title_em": "municipal services",
        "hero_lead": "Submit civil status requests and local permits online, track municipal agent review in real time, and download certified official documents.",
        "hero_cta": "Browse municipal services",
        "hero_how": "How it works",
        "how_kicker": "Request workflow",
        "how_title": "Four clear steps from filing to delivery",
        "how_intro": "Every application is verified against the municipal civil status register before instant issuance or agent approval.",
        "step1_title": "Choose a service",
        "step1_body": "Browse municipal departments and review the exact required documents.",
        "step2_title": "Submit your file",
        "step2_body": "Complete the request details and upload your supporting documents online.",
        "step3_title": "Verification & registry check",
        "step3_body": "Automated validation of supporting files against the municipal civil status register.",
        "step4_title": "Receive your document",
        "step4_body": "Download your official QR-certified document immediately or upon agent approval.",
        "popular_kicker": "Most requested",
        "popular_title": "Popular services",
        "view_all_services": "View all services",
        "view_service": "View service",
        "popular_birth_title": "Birth certificate extract",
        "popular_birth_desc": "Official extract from the municipal civil status register.",
        "popular_birth_docs": "CIN front & back",
        "popular_res_title": "Building permit",
        "popular_res_desc": "Municipal authorization to build, renovate, or extend a property.",
        "popular_res_docs": "4 documents",
        "popular_biz_title": "Signature legalization",
        "popular_biz_desc": "Authenticate a personal signature on an official or private document.",
        "popular_biz_docs": "2 documents",
        "trust_eyebrow": "Private by design",
        "trust_title": "Public service with strict document protection.",
        "trust_body": "Uploaded identity cards and certificates are stored in private storage, never exposed publicly, and verified transparently at every step.",
        "trust_link": "Learn about data protection",
        # Services catalogue
        "catalogue_kicker": "Municipality of Tunis · Service directory",
        "catalogue_title": "Find a municipal service.",
        "catalogue_lead": "Explore Tunisian municipal procedures and view required documents before applying.",
        "services_available": "services available",
        "search_placeholder": "Search for a service...",
        "all_services": "All services",
        "view_requirements": "View requirements",
        "no_services_found": "No services found.",
        "no_services_hint": "Try another keyword or category.",
        "documents_label": "documents",
        "services_count_label": "services",
        "start_request": "Start a request",
        "all_municipal_services": "All municipal services",
        "request_details": "Request details",
        "prepare_request": "Prepare your request",
        "docs_and_reqs": "Documents and requirements",
        "docs_and_reqs_intro": "Prepare these documents before starting. Every uploaded document goes through template and database verification.",
        "accepted_types": "Accepted formats",
        "how_step_1": "Prepare",
        "how_step_1_desc": "Review the required documents before starting.",
        "how_step_2": "Verify",
        "how_step_2_desc": "Upload your files for 2-step template and database verification.",
        "how_step_3": "Download",
        "how_step_3_desc": "Receive your Tunisian extract immediately or after agent approval.",
        # Stepper
        "stepper_service": "Service",
        "stepper_documents": "Documents",
        "stepper_verification": "Verification",
        "stepper_review": "Review",
        "stepper_complete": "Complete",
        # Citizen dashboard & requests
        "citizen_space": "Citizen space",
        "good_morning": "Good morning",
        "dashboard_lead": "Track your municipal requests and download your issued documents.",
        "new_request": "+ New request",
        "active_requests": "Active requests",
        "completed_requests": "Completed",
        "action_required": "Action required",
        "my_requests": "My requests",
        "view_all_requests": "View all",
        "track_details": "Track",
        "continue_action": "Continue",
        "open_action": "Open",
        "no_requests_yet": "You have not submitted any requests yet. Your request counts will update when you create one.",
        # Application create & upload
        "new_request_title": "What procedure do you need?",
        "new_request_lead": "Select a municipal service to begin.",
        "choose_service": "Select service",
        "continue_to_upload": "Continue to document upload",
        "choose_another_service": "Choose another service",
        "required_documents": "Required documents",
        "upload_title": "Upload documents for",
        "upload_cin_lead": "Upload clear photos of both the front and back of your Tunisian National ID Card (CIN).",
        "upload_both_btn": "Upload CIN & verify",
        "upload_or_replace": "Upload / Replace",
        "your_checklist": "Your checklist",
        "start_verification": "Verify",
        "required_tag": "Required",
        "uploaded_tag": "Uploaded",
        # Verification & Review & Complete
        "verification_for": "Verification for",
        "request_label": "Request",
        "step1_template_title": "Step 1 · Document Template Verification",
        "step2_database_title": "Step 2 · Municipal Database Verification",
        "civil_registry_checks": "Civil registry checks",
        "continue_to_review": "Continue to review",
        "replace_cin_btn": "Upload new CIN images",
        "replace_docs_btn": "Replace documents",
        "review_heading": "Review your request",
        "review_lead": "Confirm the verified civil registry data before downloading your extract.",
        "verified_subject": "Verified citizen record",
        "confirm_and_continue": "Confirm & download",
        "back_to_verification": "Back to verification",
        "complete_heading": "Your document is ready.",
        "complete_lead": "Verification is complete. Download your official-layout extract below.",
        "download_certificate": "Download PDF extract",
        "verify_qr": "Verify QR status",
        "go_dashboard": "Back to dashboard",
        # Auth
        "welcome_back": "Welcome back",
        "login_heading": "Log in to E-Baladiya.",
        "login_lead": "Access your requests, notifications, and issued extracts.",
        "email_address": "Email address",
        "password": "Password",
        "new_here": "New here?",
        "already_registered": "Already registered?",
        "get_started": "Get started",
        "register_heading": "Create your account.",
        "register_lead": "One account for your Tunisian municipal procedures.",
        "first_name": "First name",
        "last_name": "Last name",
        "phone_optional": "Phone (optional)",
        "cin_optional": "CIN (8 digits, optional)",
        "create_password": "Password",
        "confirm_password": "Confirm password",
        # Employee sidebar & portal
        "admin_portal": "Administration portal",
        "side_overview": "Requests queue",
        "side_requests": "Pending review",
        "side_citizens": "Registry & citizens",
        "side_documents": "Issued documents",
        "side_analytics": "Analytics",
        "side_settings": "Settings",
        "export_csv": "Export CSV",
        "awaiting_review": "Awaiting review",
        "additional_docs": "Additional / Correction",
        "processed_today": "Decided today",
        "total_requests": "Total requests",
        "requests_queue": "Municipal requests",
        "filter_all": "All",
        "filter_manual": "Awaiting review",
        "filter_additional": "Additional docs",
        "filter_completed": "Completed",
        "filter_rejected": "Rejected",
        "filter_correction": "Correction",
        "col_reference": "Reference",
        "col_citizen": "Citizen",
        "col_service": "Service",
        "col_verification": "2-Step Check",
        "col_assigned": "Agent",
        "col_updated": "Updated",
        "col_status": "Status",
        "col_action": "Action",
        "inspect_btn": "Inspect",
        "search_label": "Search",
        "filter_btn": "Filter",
        "reset_btn": "Reset",
        "unassigned": "Unassigned",
        "assign_to_me": "Assign to me",
        # Employee review & tracking
        "review_application": "Review application",
        "request_timeline": "Request timeline",
        "verification_summary": "Verification summary",
        "uploaded_documents": "Uploaded documents",
        "generated_documents": "Issued documents",
        "download_document": "Download PDF",
        "preview_btn": "Preview",
        "cancel_request": "Cancel request",
        "back_dashboard": "My space",
        "back_requests": "Requests queue",
        "approve_title": "1 · Approve & issue document",
        "approve_btn": "Approve & issue PDF",
        "request_docs_title": "2 · Request additional documents",
        "request_docs_btn": "Request additional documents",
        "reject_title": "3 · Reject request",
        "reject_btn": "Reject application",
        "comments_title": "Comments & notes",
        "add_comment_btn": "Add comment",
        # Analytics
        "analytics_kicker": "Decision support",
        "analytics_title": "Municipal analytics.",
        "analytics_lead": "Real-time overview of requests, verification rates, and processing times.",
        "verification_success": "Verification success",
        "avg_processing": "Avg. processing time",
        "corr_rej_rate": "Correction / Rejection",
        "requests_over_time": "Requests over time",
        "auto_vs_manual": "Instant vs. Agent review",
        "top_services": "Most requested services",
        "status_breakdown": "Status & verification breakdown",
        # Notifications & Profile
        "notifications_title": "Notifications",
        "mark_all_read": "Mark all read",
        "mark_read": "Mark read",
        "no_notifications": "No notifications yet.",
        "profile_title": "My profile",
        "profile_lead": "Keep your contact and CIN details accurate.",
        "save_changes": "Save changes",
        "municipality_label": "Municipality",
        "address_label": "Address",
        # Footer
        "footer_note": "Digital Tunisian municipal procedures — clear, verified, and accessible.",
        "footer_explore": "Explore",
        "footer_support": "Support",
        "footer_built": "Built for Tunisia",
        "footer_built_note": "Designed for Tunisian citizens and municipal offices.",
        "footer_contact": "Contact",
    },
    "fr": {
        "lang_code": "fr",
        "dir": "ltr",
        # Navigation
        "nav_services": "Services",
        "nav_how": "Fonctionnement",
        "nav_trust": "Confidentialité",
        "nav_help": "Aide",
        "nav_dashboard": "Mon espace",
        "nav_admin_portal": "Administration",
        "nav_analytics": "Statistiques",
        "nav_notifications": "Alertes",
        "nav_profile": "Profil",
        "nav_login": "Connexion",
        "nav_logout": "Déconnexion",
        "nav_register": "Créer un compte",
        # Homepage
        "hero_eyebrow": "République Tunisienne · Portail Municipal",
        "hero_title_start": "Le portail numérique des",
        "hero_title_em": "services municipaux",
        "hero_lead": "Déposez vos demandes d'état civil et d'autorisations locales en ligne, suivez l'instruction de vos dossiers et téléchargez vos actes officiels certifiés.",
        "hero_cta": "Consulter les services",
        "hero_how": "Fonctionnement",
        "how_kicker": "Parcours citoyen",
        "how_title": "Quatre étapes claires et transparentes",
        "how_intro": "Chaque dossier est contrôlé au regard du registre municipal avant délivrance immédiate ou validation par un agent.",
        "step1_title": "Choisir une démarche",
        "step1_body": "Parcourez les services municipaux et consultez la liste exacte des pièces requises.",
        "step2_title": "Déposer le dossier",
        "step2_body": "Renseignez les informations demandées et joignez vos pièces justificatives en ligne.",
        "step3_title": "Contrôle et conformité",
        "step3_body": "Vérification automatisée des pièces justificatives et rapprochement avec le registre municipal.",
        "step4_title": "Télécharger l'acte officiel",
        "step4_body": "Récupérez votre document certifié par code QR immédiatement ou après validation.",
        "popular_kicker": "Les plus demandés",
        "popular_title": "Services populaires",
        "view_all_services": "Tous les services",
        "view_service": "Consulter",
        "popular_birth_title": "Extrait d'acte de naissance",
        "popular_birth_desc": "Extrait officiel du registre municipal de l'état civil.",
        "popular_birth_docs": "CIN recto & verso",
        "popular_res_title": "Permis de bâtir",
        "popular_res_desc": "Autorisation municipale de construire, rénover ou agrandir un bien.",
        "popular_res_docs": "4 pièces",
        "popular_biz_title": "Légalisation de signature",
        "popular_biz_desc": "Authentifier une signature sur un document administratif ou privé.",
        "popular_biz_docs": "2 pièces",
        "trust_eyebrow": "Protection des données",
        "trust_title": "Le service public, protégé dès la conception.",
        "trust_body": "Vos justificatifs sont conservés dans un espace privé sécurisé, inaccessibles au public et vérifiés en toute transparence.",
        "trust_link": "En savoir plus sur la confidentialité",
        # Services catalogue
        "catalogue_kicker": "Municipalité de Tunis · Répertoire des services",
        "catalogue_title": "Trouver un service municipal.",
        "catalogue_lead": "Explorez les démarches des municipalités tunisiennes et vérifiez les pièces à fournir.",
        "services_available": "services disponibles",
        "search_placeholder": "Rechercher un service...",
        "all_services": "Tous les services",
        "view_requirements": "Voir les pièces requises",
        "no_services_found": "Aucun service trouvé.",
        "no_services_hint": "Essayez un autre mot-clé ou une autre catégorie.",
        "documents_label": "pièces",
        "services_count_label": "services",
        "start_request": "Démarrer la demande",
        "all_municipal_services": "Tous les services municipaux",
        "request_details": "Informations clés",
        "prepare_request": "Préparer votre dossier",
        "docs_and_reqs": "Pièces et conditions requises",
        "docs_and_reqs_intro": "Préparez ces justificatifs avant de commencer. Chaque pièce subit une vérification du modèle et de la base de données.",
        "accepted_types": "Formats acceptés",
        "how_step_1": "Préparer",
        "how_step_1_desc": "Consultez les documents exigés pour cette démarche.",
        "how_step_2": "Vérifier",
        "how_step_2_desc": "Déposez vos pièces pour la vérification en 2 étapes.",
        "how_step_3": "Télécharger",
        "how_step_3_desc": "Obtenez votre extrait immédiatement ou après validation par l'agent.",
        # Stepper
        "stepper_service": "Service",
        "stepper_documents": "Pièces",
        "stepper_verification": "Vérification",
        "stepper_review": "Contrôle",
        "stepper_complete": "Terminé",
        # Citizen dashboard & requests
        "citizen_space": "Espace citoyen",
        "good_morning": "Bonjour",
        "dashboard_lead": "Suivez l'avancement de vos démarches et téléchargez vos documents délivrés.",
        "new_request": "+ Nouvelle demande",
        "active_requests": "En cours",
        "completed_requests": "Terminées",
        "action_required": "Action requise",
        "my_requests": "Mes demandes",
        "view_all_requests": "Tout voir",
        "track_details": "Suivre",
        "continue_action": "Compléter",
        "open_action": "Ouvrir",
        "no_requests_yet": "Vous n'avez pas encore soumis de demande.",
        # Application create & upload
        "new_request_title": "Quelle démarche souhaitez-vous effectuer ?",
        "new_request_lead": "Sélectionnez un service municipal pour commencer.",
        "choose_service": "Choisir ce service",
        "continue_to_upload": "Passer au dépôt des pièces",
        "choose_another_service": "Choisir un autre service",
        "required_documents": "Pièces exigées",
        "upload_title": "Dépôt des pièces ·",
        "upload_cin_lead": "Téléversez des photos nettes du recto et du verso de votre Carte d'Identité Nationale (CIN) tunisienne.",
        "upload_both_btn": "Déposer la CIN et vérifier",
        "upload_or_replace": "Téléverser / Remplacer",
        "your_checklist": "État de votre dossier",
        "start_verification": "Vérifier",
        "required_tag": "Requis",
        "uploaded_tag": "Déposé",
        # Verification & Review & Complete
        "verification_for": "Vérification ·",
        "request_label": "Demande",
        "step1_template_title": "Étape 1 · Vérification du modèle officiel",
        "step2_database_title": "Étape 2 · Vérification dans la base de données",
        "civil_registry_checks": "Contrôles du registre d'état civil",
        "continue_to_review": "Passer à la confirmation",
        "replace_cin_btn": "Déposer de nouvelles images CIN",
        "replace_docs_btn": "Corriger les pièces",
        "review_heading": "Vérifier votre demande",
        "review_lead": "Confirmez les données issues du registre avant le téléchargement.",
        "verified_subject": "Citoyen vérifié dans le registre",
        "confirm_and_continue": "Confirmer et télécharger",
        "back_to_verification": "Retour à la vérification",
        "complete_heading": "Votre document est prêt.",
        "complete_lead": "Les vérifications sont terminées. Téléchargez votre extrait ci-dessous.",
        "download_certificate": "Télécharger l'extrait PDF",
        "verify_qr": "Vérifier le code QR",
        "go_dashboard": "Retour à mon espace",
        # Auth
        "welcome_back": "Bon retour",
        "login_heading": "Connexion à E-Baladiya.",
        "login_lead": "Suivez vos demandes et téléchargez vos extraits municipaux.",
        "email_address": "Adresse e-mail",
        "password": "Mot de passe",
        "new_here": "Nouveau sur E-Baladiya ?",
        "already_registered": "Déjà inscrit ?",
        "get_started": "Inscription",
        "register_heading": "Créer votre compte.",
        "register_lead": "Un seul compte pour toutes vos démarches municipales.",
        "first_name": "Prénom",
        "last_name": "Nom",
        "phone_optional": "Téléphone (optionnel)",
        "cin_optional": "N° CIN (8 chiffres, optionnel)",
        "create_password": "Mot de passe",
        "confirm_password": "Confirmer le mot de passe",
        # Employee sidebar & portal
        "admin_portal": "Portail municipal",
        "side_overview": "File des demandes",
        "side_requests": "À traiter",
        "side_citizens": "Registre & citoyens",
        "side_documents": "Documents délivrés",
        "side_analytics": "Statistiques",
        "side_settings": "Paramètres",
        "export_csv": "Exporter CSV",
        "awaiting_review": "En attente d'agent",
        "additional_docs": "Compléments / Corrections",
        "processed_today": "Traitées aujourd'hui",
        "total_requests": "Total demandes",
        "requests_queue": "Demandes municipales",
        "filter_all": "Toutes",
        "filter_manual": "En attente",
        "filter_additional": "Compléments",
        "filter_completed": "Terminées",
        "filter_rejected": "Rejetées",
        "filter_correction": "Correction",
        "col_reference": "Référence",
        "col_citizen": "Citoyen",
        "col_service": "Service",
        "col_verification": "Contrôle 2 étapes",
        "col_assigned": "Agent",
        "col_updated": "Mis à jour",
        "col_status": "Statut",
        "col_action": "Action",
        "inspect_btn": "Examiner",
        "search_label": "Rechercher",
        "filter_btn": "Filtrer",
        "reset_btn": "Réinitialiser",
        "unassigned": "Non assignée",
        "assign_to_me": "Prendre en charge",
        # Employee review & tracking
        "review_application": "Examen de la demande",
        "request_timeline": "Chronologie du dossier",
        "verification_summary": "Résultat des vérifications",
        "uploaded_documents": "Pièces déposées",
        "generated_documents": "Documents délivrés",
        "download_document": "Télécharger le PDF",
        "preview_btn": "Aperçu",
        "cancel_request": "Annuler la demande",
        "back_dashboard": "Mon espace",
        "back_requests": "File des demandes",
        "approve_title": "1 · Approuver et délivrer le document",
        "approve_btn": "Approuver et générer le PDF",
        "request_docs_title": "2 · Demander des pièces complémentaires",
        "request_docs_btn": "Demander un complément",
        "reject_title": "3 · Rejeter la demande",
        "reject_btn": "Rejeter le dossier",
        "comments_title": "Notes et échanges",
        "add_comment_btn": "Ajouter une note",
        # Analytics
        "analytics_kicker": "Aide à la décision",
        "analytics_title": "Statistiques municipales.",
        "analytics_lead": "Vue en temps réel des demandes, taux de vérification et délais de traitement.",
        "verification_success": "Taux de réussite vérif.",
        "avg_processing": "Délai moyen",
        "corr_rej_rate": "Correction / Rejet",
        "requests_over_time": "Évolution des demandes",
        "auto_vs_manual": "Automatique vs. Agent",
        "top_services": "Services les plus demandés",
        "status_breakdown": "Répartition des statuts et vérifications",
        # Notifications & Profile
        "notifications_title": "Notifications",
        "mark_all_read": "Tout marquer comme lu",
        "mark_read": "Marquer lu",
        "no_notifications": "Aucune notification pour le moment.",
        "profile_title": "Mon profil",
        "profile_lead": "Maintenez vos coordonnées et votre numéro CIN à jour.",
        "save_changes": "Enregistrer",
        "municipality_label": "Municipalité",
        "address_label": "Adresse",
        # Footer
        "footer_note": "Démarches municipales tunisiennes en ligne — claires, vérifiées et sécurisées.",
        "footer_explore": "Explorer",
        "footer_support": "Assistance",
        "footer_built": "Conçu pour la Tunisie",
        "footer_built_note": "Pensé pour les citoyens et les municipalités tunisiennes.",
        "footer_contact": "Contact",
    },
    "ar": {
        "lang_code": "ar",
        "dir": "rtl",
        # Navigation (natural Tunisian administrative Arabic)
        "nav_services": "الخدمات البلدية",
        "nav_how": "كيفية الاستعمال",
        "nav_trust": "حماية المعطيات",
        "nav_help": "المساعدة",
        "nav_dashboard": "فضائي",
        "nav_admin_portal": "بوابة البلدية",
        "nav_analytics": "الإحصائيات",
        "nav_notifications": "الإشعارات",
        "nav_profile": "ملفي الشخصي",
        "nav_login": "دخول",
        "nav_logout": "خروج",
        "nav_register": "إنشاء حساب",
        # Homepage
        "hero_eyebrow": "الجمهورية التونسية · البوابة البلدية الرقمية",
        "hero_title_start": "البوابة الرقمية",
        "hero_title_em": "للخدمات البلدية",
        "hero_lead": "قدّم مطالب الحالة المدنية والتراخيص البلدية عن بُعد، وتابع معالجة ملفاتك مع أعوان البلدية واستخرج وثائقك الرسمية بختم إلكتروني معتمد.",
        "hero_cta": "تصفّح الخدمات البلدية",
        "hero_how": "كيفية الاستعمال",
        "how_kicker": "مسار معالجة المطلب",
        "how_title": "أربع خطوات واضحة لإتمام إجراءاتك",
        "how_intro": "يُعالج كل مطلب بدقّة ومطابقة مع السجل البلدي قبل الإصدار الفوري أو المصادقة الإدارية.",
        "step1_title": "اختيار الخدمة",
        "step1_body": "تصفّح المصالح البلدية واطّلع على الوثائق والشروط المطلوبة لكل إجراء.",
        "step2_title": "إيداع الملف عن بُعد",
        "step2_body": "أدخل المعطيات المطلوبة وأرفق الوثائق المؤيّدة بوضوح عبر البوابة.",
        "step3_title": "التثبّت والمطابقة",
        "step3_body": "التحقّق الآلي من صحة الوثائق ومطابقتها مع السجل البلدي قبل إصدار القرار.",
        "step4_title": "استخراج الوثيقة الرسمية",
        "step4_body": "حمّل وثيقتك المختومة إلكترونياً برمز QR فوراً أو حال مصادقة العون البلدي.",
        "popular_kicker": "الأكثر طلباً",
        "popular_title": "أبرز الخدمات البلدية",
        "view_all_services": "كل الخدمات البلدية",
        "view_service": "الاطّلاع على الخدمة",
        "popular_birth_title": "مضمون ولادة",
        "popular_birth_desc": "استخراج مضمون رسمي من دفاتر الولادات بالبلدية.",
        "popular_birth_docs": "بطاقة التعريف (وجه وخلف)",
        "popular_res_title": "رخصة بناء",
        "popular_res_desc": "تقديم ملف للحصول على رخصة بناء أو توسعة عقار.",
        "popular_res_docs": "4 وثائق",
        "popular_biz_title": "التعريف بالإمضاء",
        "popular_biz_desc": "المصادقة والتعريف بالإمضاء على الوثائق والعقود.",
        "popular_biz_docs": "وثيقتان",
        "trust_eyebrow": "حماية المعطيات الشخصية",
        "trust_title": "خدمة عمومية تحمي خصوصية المواطن.",
        "trust_body": "تُحفظ بطاقات التعريف والوثائق المودعة في خادم خاص وآمن لا يمكن الوصول إليه للعموم، مع شفافية تامة في كل مرحلة تثبّت.",
        "trust_link": "حول حماية المعطيات",
        # Services catalogue
        "catalogue_kicker": "بلدية تونس · دليل الخدمات البلدية",
        "catalogue_title": "ابحث عن خدمة بلدية.",
        "catalogue_lead": "تصفّح الخدمات الإدارية بالبلديات التونسية وتعرّف على الوثائق المطلوبة قبل تقديم المطلب.",
        "services_available": "خدمة متوفرة",
        "search_placeholder": "ابحث عن خدمة (مثلاً: مضمون ولادة، رخصة بناء)...",
        "all_services": "كل الخدمات",
        "view_requirements": "الشروط والوثائق",
        "no_services_found": "لا توجد خدمة مطابقة للبحث.",
        "no_services_hint": "جرّب كلمة أخرى أو اختر صنفاً مختلفاً.",
        "documents_label": "وثائق",
        "services_count_label": "خدمات",
        "start_request": "تقديم مطلب",
        "all_municipal_services": "العودة إلى دليل الخدمات",
        "request_details": "معطيات الخدمة",
        "prepare_request": "تحضير الملف",
        "docs_and_reqs": "الوثائق والشروط المطلوبة",
        "docs_and_reqs_intro": "يرجى تحضير الوثائق التالية قبل البدء. تخضع كل وثيقة للتثبّت من القالب الرسمي ومن قاعدة البيانات.",
        "accepted_types": "الصيغ المقبولة",
        "how_step_1": "التحضير",
        "how_step_1_desc": "تعرّف على الوثائق المطلوبة قبل إيداع المطلب.",
        "how_step_2": "التثبّت",
        "how_step_2_desc": "ارفع وثائقك لإجراء التثبّت من القالب والسجل المدني.",
        "how_step_3": "التحميل",
        "how_step_3_desc": "احصل على مضمونك فوراً أو بعد مصادقة العون البلدي.",
        # Stepper
        "stepper_service": "الخدمة",
        "stepper_documents": "الوثائق",
        "stepper_verification": "التثبّت",
        "stepper_review": "المراجعة",
        "stepper_complete": "التحميل",
        # Citizen dashboard & requests
        "citizen_space": "فضاء المواطن",
        "good_morning": "مرحباً",
        "dashboard_lead": "تابع مآل مطالبك البلدية وحمّل وثائقك الجاهزة من مكان واحد.",
        "new_request": "+ مطلب جديد",
        "active_requests": "مطالب جارية",
        "completed_requests": "مطالب جاهزة",
        "action_required": "تتطلب تدخّلاً",
        "my_requests": "مطالبي",
        "view_all_requests": "عرض الكل",
        "track_details": "متابعة",
        "continue_action": "استكمال",
        "open_action": "فتح",
        "no_requests_yet": "لم تقدّم أي مطلب بعد. ستظهر مطالبك هنا بمجرد إيداع أول طلب.",
        # Application create & upload
        "new_request_title": "ما هي الخدمة البلدية التي تحتاجها؟",
        "new_request_lead": "اختر الخدمة للبدء في إيداع مطلبك.",
        "choose_service": "اختيار الخدمة",
        "continue_to_upload": "الانتقال إلى إيداع الوثائق",
        "choose_another_service": "اختيار خدمة أخرى",
        "required_documents": "الوثائق المطلوبة",
        "upload_title": "إيداع الوثائق ·",
        "upload_cin_lead": "يرجى إيداع صورتين واضحتين لوجه وخلف بطاقة التعريف الوطنية التونسية.",
        "upload_both_btn": "إيداع البطاقة والتثبّت",
        "upload_or_replace": "رفع / تعويض الوثيقة",
        "your_checklist": "قائمة وثائق المطلب",
        "start_verification": "التثبّت",
        "required_tag": "إجبارية",
        "uploaded_tag": "تم الإيداع",
        # Verification & Review & Complete
        "verification_for": "نتائج التثبّت ·",
        "request_label": "مطلب عدد",
        "step1_template_title": "المرحلة 1 · التثبّت من قالب الوثيقة التونسية",
        "step2_database_title": "المرحلة 2 · التثبّت من المعطيات في قاعدة البيانات",
        "civil_registry_checks": "نتائج التثبّت بسجل الحالة المدنية",
        "continue_to_review": "الانتقال إلى التأكيد",
        "replace_cin_btn": "إعادة رفع صور بطاقة التعريف",
        "replace_docs_btn": "تصحيح الوثائق",
        "review_heading": "تأكيد معطيات المضمون",
        "review_lead": "تثبّت من المعطيات المستخرجة من السجل المدني قبل تحميل الوثيقة.",
        "verified_subject": "المعني بالأمر بسجل الحالة المدنية",
        "confirm_and_continue": "تأكيد وتحميل المضمون",
        "back_to_verification": "العودة إلى نتائج التثبّت",
        "complete_heading": "مضمونك جاهز للتحميل.",
        "complete_lead": "تمّت عملية التثبّت بنجاح. يمكنك تحميل الوثيقة بصيغة PDF أسفله.",
        "download_certificate": "تحميل المضمون (PDF)",
        "verify_qr": "التحقّق عبر رمز QR",
        "go_dashboard": "العودة إلى فضائي",
        # Auth
        "welcome_back": "مرحباً بعودتك",
        "login_heading": "الدخول إلى إي-بلدية.",
        "login_lead": "تابع مطالبك وحمّل مضامينك ووثائقك البلدية.",
        "email_address": "البريد الإلكتروني",
        "password": "كلمة العبور",
        "new_here": "مستخدم جديد؟",
        "already_registered": "لديك حساب مسبقاً؟",
        "get_started": "حساب جديد",
        "register_heading": "إنشاء حساب مواطن.",
        "register_lead": "حساب واحد لإنجاز جميع خدماتك البلدية في تونس.",
        "first_name": "الاسم",
        "last_name": "اللقب",
        "phone_optional": "الهاتف (اختياري)",
        "cin_optional": "رقم بطاقة التعريف (8 أرقام، اختياري)",
        "create_password": "كلمة العبور",
        "confirm_password": "تأكيد كلمة العبور",
        # Employee sidebar & portal
        "admin_portal": "بوابة العون البلدي",
        "side_overview": "قائمة المطالب",
        "side_requests": "في انتظار البتّ",
        "side_citizens": "السجل والمواطنون",
        "side_documents": "الوثائق الصادرة",
        "side_analytics": "الإحصائيات",
        "side_settings": "الإعدادات",
        "export_csv": "تصدير CSV",
        "awaiting_review": "في انتظار المراجعة",
        "additional_docs": "وثائق تكميلية / تصحيح",
        "processed_today": "تم البتّ فيها اليوم",
        "total_requests": "مجموع المطالب",
        "requests_queue": "المطالب البلدية",
        "filter_all": "الكل",
        "filter_manual": "في الانتظار",
        "filter_additional": "وثائق إضافية",
        "filter_completed": "مكتملة",
        "filter_rejected": "مرفوضة",
        "filter_correction": "تصحيح",
        "col_reference": "المرجع",
        "col_citizen": "المواطن",
        "col_service": "الخدمة",
        "col_verification": "التثبّت (مرحلتان)",
        "col_assigned": "العون المكلف",
        "col_updated": "آخر تحديث",
        "col_status": "الحالة",
        "col_action": "الإجراء",
        "inspect_btn": "معاينة الملف",
        "search_label": "بحث",
        "filter_btn": "تصفية",
        "reset_btn": "إعادة ضبط",
        "unassigned": "غير مسندة",
        "assign_to_me": "إسناد الملف لي",
        # Employee review & tracking
        "review_application": "دراسة المطلب",
        "request_timeline": "مراحل معالجة المطلب",
        "verification_summary": "ملخص التثبّت الآلي",
        "uploaded_documents": "الوثائق المودعة",
        "generated_documents": "الوثائق المسلّمة",
        "download_document": "تحميل الوثيقة",
        "preview_btn": "معاينة",
        "cancel_request": "إلغاء المطلب",
        "back_dashboard": "فضائي",
        "back_requests": "قائمة المطالب",
        "approve_title": "1 · الموافقة وإصدار الوثيقة",
        "approve_btn": "الموافقة وإصدار PDF",
        "request_docs_title": "2 · طلب وثائق تكميلية",
        "request_docs_btn": "إرسال طلب استكمال",
        "reject_title": "3 · رفض المطلب",
        "reject_btn": "رفض المطلب",
        "comments_title": "الملاحظات والمراسلات",
        "add_comment_btn": "إضافة ملاحظة",
        # Analytics
        "analytics_kicker": "لوحة القيادة",
        "analytics_title": "إحصائيات البلدية.",
        "analytics_lead": "متابعة حينية لعدد المطالب ونسب التثبّت وآجال المعالجة.",
        "verification_success": "نسبة نجاح التثبّت",
        "avg_processing": "معدل مدة المعالجة",
        "corr_rej_rate": "نسبة التصحيح / الرفض",
        "requests_over_time": "تطوّر عدد المطالب",
        "auto_vs_manual": "استخراج فوري مقابل مراجعة عون",
        "top_services": "الخدمات الأكثر طلباً",
        "status_breakdown": "توزيع الحالات ونتائج التثبّت",
        # Notifications & Profile
        "notifications_title": "الإشعارات",
        "mark_all_read": "تحديد الكل كمقروء",
        "mark_read": "مقروء",
        "no_notifications": "لا توجد إشعارات حالياً.",
        "profile_title": "ملفي الشخصي",
        "profile_lead": "احرص على تحيين رقم بطاقة التعريف وعنوانك البلدي.",
        "save_changes": "حفظ التغييرات",
        "municipality_label": "البلدية",
        "address_label": "العنوان",
        # Footer
        "footer_note": "منصة رقمية للخدمات البلدية التونسية — واضحة، موثوقة وآمنة.",
        "footer_explore": "تصفّح",
        "footer_support": "الدعم",
        "footer_built": "منصة تونسية",
        "footer_built_note": "مصمّمة خصيصاً للمواطن التونسي ومصالح البلدية.",
        "footer_contact": "اتصل بنا",
    },
}

# ==============================================================================
# 2. SERVICE CATALOGUE TRANSLATIONS (ALL 28 TUNISIAN MUNICIPAL SERVICES)
# ==============================================================================
CATEGORY_TRANSLATIONS = {
    "civil-status": {"en": "Civil status", "fr": "État civil", "ar": "الحالة المدنية"},
    "certification": {"en": "Certification", "fr": "Légalisation & certification", "ar": "التعريف والمطابقة"},
    "urbanism": {"en": "Urbanism & construction", "fr": "Urbanisme & construction", "ar": "التهيئة العمرانية والبناء"},
    "public-space": {"en": "Public space & traffic", "fr": "Domaine public & circulation", "ar": "الملك العمومي والجولان"},
    "authorizations": {"en": "Local authorizations", "fr": "Autorisations municipales", "ar": "التراخيص البلدية"},
}

SERVICE_TRANSLATIONS = {
    "birth-registration": {
        "fr": ("Déclaration de naissance", "Déclarer une naissance et établir l'acte officiel à l'état civil."),
        "ar": ("ترسيم ولادة", "التصريح بولادة وترسيمها بدفتر الحالة المدنية بالبلدية."),
    },
    "marriage-contract": {
        "fr": ("Contrat de mariage", "Préparer le dossier d'état civil pour la conclusion d'un contrat de mariage."),
        "ar": ("إبرام عقد زواج", "إعداد ملف الحالة المدنية لإبرام عقد الزواج بمقر البلدية."),
    },
    "death-registration": {
        "fr": ("Déclaration de décès", "Déclarer un décès et établir l'acte correspondant au registre municipal."),
        "ar": ("ترسيم وفاة", "التصريح بحالة وفاة وترسيمها بدفتر الوفيات البلدي."),
    },
    "birth-certificate-extract": {
        "fr": ("Extrait d'acte de naissance", "Obtenir un extrait officiel du registre des naissances."),
        "ar": ("مضمون ولادة", "استخراج مضمون رسمي من رسوم الولادات بسجل الحالة المدنية."),
    },
    "marriage-certificate-extract": {
        "fr": ("Extrait d'acte de mariage", "Obtenir un extrait officiel d'un acte de mariage enregistré."),
        "ar": ("مضمون زواج", "استخراج مضمون رسمي من رسوم الزواج المسجّلة بالبلدية."),
    },
    "death-certificate-extract": {
        "fr": ("Extrait d'acte de décès", "Obtenir un extrait officiel d'un acte de décès enregistré."),
        "ar": ("مضمون وفاة", "استخراج مضمون رسمي من رسوم الوفيات المسجّلة بالبلدية."),
    },
    "family-book-first-issuance": {
        "fr": ("Livret de famille — première délivrance", "Demander le premier livret de famille suite à l'enregistrement du mariage."),
        "ar": ("الدفتر العائلي (لأول مرة)", "طلب استخراج الدفتر العائلي لأول مرة إثر إبرام عقد الزواج."),
    },
    "family-book-duplicate": {
        "fr": ("Livret de famille — duplicata", "Demander un duplicata du livret de famille en cas de perte ou détérioration."),
        "ar": ("نظير من الدفتر العائلي", "طلب نظير من الدفتر العائلي في حالة الضياع أو التلف."),
    },
    "assignment-family-name": {
        "fr": ("Attribution d'un nom patronymique", "Soumettre une demande d'attribution de nom de famille à l'état civil."),
        "ar": ("إسناد لقب عائلي", "تقديم مطلب إسناد لقب عائلي بدفاتر الحالة المدنية."),
    },
    "burial-authorization": {
        "fr": ("Autorisation d'inhumation", "Demander un permis d'inhumer sur le territoire communal."),
        "ar": ("رخصة دفن", "طلب ترخيص للدفن داخل المنطقة البلدية."),
    },
    "signature-legalization": {
        "fr": ("Légalisation de signature", "Faire légaliser une signature officielle auprès de la municipalité."),
        "ar": ("التعريف بالإمضاء", "المصادقة والتعريف بالإمضاء على الوثائق والعقود لدى البلدية."),
    },
    "copy-conformity-certification": {
        "fr": ("Certification conforme à l'original", "Faire certifier des copies conformes aux documents originaux."),
        "ar": ("الإشهاد بمطابقة النسخ للأصل", "المصادقة على مطابقة نسخ الوثائق الإدارية لأصولها."),
    },
    "building-permit": {
        "fr": ("Permis de bâtir", "Demander l'autorisation municipale de construire, modifier ou agrandir un bâtiment."),
        "ar": ("رخصة بناء", "تقديم ملف للحصول على رخصة بناء أو توسعة أو تهيئة عقار."),
    },
    "subdivision-approval": {
        "fr": ("Approbation de lotissement", "Soumettre un projet de lotissement foncier à l'approbation municipale."),
        "ar": ("المصادقة على تقسيم عقاري", "إيداع ملف مشروع تقسيم أرض للمصادقة من مصلحة التهيئة العمرانية."),
    },
    "municipal-land-registration-certificate": {
        "fr": ("Attestation d'inscription foncière municipale", "Demander une attestation relative à l'inscription d'un bien immobilier communal."),
        "ar": ("شهادة في ترسيم عقار بالملك البلدي", "طلب شهادة إدارية تتعلق بوضعية ترسيم عقار داخل المنطقة البلدية."),
    },
    "sidewalk-occupation-permit": {
        "fr": ("Autorisation d'occupation du trottoir", "Demander l'occupation temporaire d'une partie du trottoir."),
        "ar": ("رخصة إشغال وقتي للرصيف", "طلب ترخيص لإشغال جزء من الرصيف لنشاط مهني أو تجاري."),
    },
    "vehicle-access-protection-permit": {
        "fr": ("Protection d'accès véhicule", "Demander la protection d'une entrée de garage ou accès véhicule."),
        "ar": ("رخصة حماية مدخل سيارات", "طلب ترخيص لحماية مدخل مرآب أو ممرّ خاص بالسيارات."),
    },
    "parking-space-permit": {
        "fr": ("Autorisation de place de stationnement", "Demander une place de stationnement réservée liée à un local."),
        "ar": ("رخصة تخصيص مأوى سيارات", "تقديم مطلب لتخصيص فضاء وقوف سيارات تابع لعقار أو نشاط."),
    },
    "disabled-parking-reservation": {
        "fr": ("Stationnement réservé PMR", "Demander un emplacement de stationnement réservé à une personne handicapée."),
        "ar": ("تخصيص مأوى لذوي الإعاقة", "طلب تخصيص مكان وقوف خاص بالأشخاص ذوي الإعاقة."),
    },
    "loading-unloading-zone-reservation": {
        "fr": ("Zone de chargement / déchargement", "Demander une zone temporaire pour opérations de chargement ou déchargement."),
        "ar": ("رخصة منطقة شحن وتفريغ", "طلب ترخيص لاستغلال فضاء مؤقت لعمليات الشحن والتفريغ."),
    },
    "public-parking-operation-permit": {
        "fr": ("Exploitation d'un parking public", "Demander l'autorisation d'exploiter un parc de stationnement communal."),
        "ar": ("رخصة استغلال مأوى عمومي", "تقديم ملف لطلب استغلال مأوى سيارات عمومي بالمنطقة البلدية."),
    },
    "pedestrian-zone-permit": {
        "fr": ("Accès en zone piétonne", "Demander une autorisation d'accès ou d'activité en zone piétonne."),
        "ar": ("رخصة دخول منطقة للمترجلين", "طلب ترخيص للدخول أو النشاط داخل منطقة مخصصة للمترجلين."),
    },
    "street-closure-authorization": {
        "fr": ("Autorisation de fermeture de rue", "Demander la fermeture temporaire d'une voie pour travaux ou événement."),
        "ar": ("رخصة غلق طريق بصفة وقتية", "طلب ترخيص لغلق نهج أو طريق مؤقتاً لأشغال أو تظاهرة."),
    },
    "street-naming-certificate": {
        "fr": ("Certificat de dénomination de rue", "Obtenir un certificat confirmant la dénomination officielle d'une rue ou adresse."),
        "ar": ("شهادة في تسمية نهج وعنوان", "استخراج شهادة رسمية تثبت تسمية النهج والترقيم البلدي."),
    },
    "taxi-public-transport-license": {
        "fr": ("Licence de transport public taxi", "Soumettre une demande municipale liée à l'exploitation d'un taxi."),
        "ar": ("رخصة تاكسي نقل عمومي", "إيداع مطلب بلدي يتعلّق باستغلال رخصة تاكسي."),
    },
    "family-ceremony-authorization": {
        "fr": ("Autorisation de cérémonie familiale", "Demander l'autorisation d'organiser une cérémonie familiale sur l'espace communal."),
        "ar": ("رخصة إقامة حفل عائلي", "طلب ترخيص لإقامة حفل عائلي بالمنطقة البلدية."),
    },
    "residence-certificate": {
        "fr": ("Certificat de résidence", "Demander un certificat municipal attestant votre adresse de résidence."),
        "ar": ("شهادة إقامة", "تقديم مطلب للحصول على شهادة إقامة من المصالح البلدية."),
    },
    "business-authorization": {
        "fr": ("Autorisation d'activité commerciale", "Soumettre une demande d'autorisation municipale pour exercer un commerce."),
        "ar": ("رخصة فتح محل تجاري", "تقديم ملف للحصول على ترخيص بلدي لممارسة نشاط تجاري."),
    },
}

STATUS_TRANSLATIONS = {
    "draft": {"en": "Draft", "fr": "Brouillon", "ar": "مسودة"},
    "documents_pending": {"en": "Documents pending", "fr": "Pièces attendues", "ar": "في انتظار الوثائق"},
    "verification_pending": {"en": "Verification pending", "fr": "Vérification en cours", "ar": "جاري التثبّت"},
    "correction_required": {"en": "Correction required", "fr": "Correction requise", "ar": "يتطلّب تصحيحاً"},
    "manual_review": {"en": "Manual review", "fr": "En attente d'agent", "ar": "قيد مراجعة العون"},
    "additional_documents_required": {"en": "Additional documents required", "fr": "Complément demandé", "ar": "وثائق تكميلية مطلوبة"},
    "approved": {"en": "Approved", "fr": "Approuvée", "ar": "موافق عليه"},
    "rejected": {"en": "Rejected", "fr": "Rejetée", "ar": "مرفوض"},
    "completed": {"en": "Completed", "fr": "Terminée", "ar": "جاهز"},
    "cancelled": {"en": "Cancelled", "fr": "Annulée", "ar": "ملغى"},
}

DOC_STATUS_TRANSLATIONS = {
    "pending": {"en": "Pending", "fr": "En attente", "ar": "قيد الانتظار"},
    "checking": {"en": "Checking", "fr": "Vérification", "ar": "جاري التثبّت"},
    "valid": {"en": "Valid", "fr": "Valide", "ar": "مطابق"},
    "invalid": {"en": "Invalid", "fr": "Non conforme", "ar": "غير مطابق"},
    "replaced": {"en": "Replaced", "fr": "Remplacé", "ar": "مُستبدل"},
    "incomplete": {"en": "Incomplete", "fr": "Incomplet", "ar": "ناقص"},
    "manual_review": {"en": "Manual review", "fr": "Revue manuelle", "ar": "مراجعة العون"},
}

PROCESSING_TYPE_TRANSLATIONS = {
    "automatic": {"en": "Instant service", "fr": "Délivrance immédiate", "ar": "استخراج فوري"},
    "manual_review": {"en": "Administrative review", "fr": "Validation par agent", "ar": "مراجعة العون البلدي"},
}

EVENT_TYPE_TRANSLATIONS = {
    "created": {"en": "Application created", "fr": "Demande créée", "ar": "إنشاء المطلب"},
    "submitted": {"en": "Application submitted", "fr": "Demande soumise", "ar": "إيداع المطلب"},
    "document_uploaded": {"en": "Document uploaded", "fr": "Document déposé", "ar": "إيداع وثيقة"},
    "document_replaced": {"en": "Document replaced", "fr": "Document remplacé", "ar": "تعويض وثيقة"},
    "verification_completed": {"en": "Verification completed", "fr": "Vérification terminée", "ar": "انتهاء التثبّت"},
    "status_changed": {"en": "Status updated", "fr": "Statut mis à jour", "ar": "تحديث الحالة"},
    "correction_requested": {"en": "Correction requested", "fr": "Correction demandée", "ar": "طلب تصحيح"},
    "additional_documents": {"en": "Additional documents requested", "fr": "Compléments demandés", "ar": "طلب وثائق تكميلية"},
    "assigned": {"en": "Agent assigned", "fr": "Agent assigné", "ar": "إسناد إلى عون بلدي"},
    "comment_added": {"en": "Comment added", "fr": "Note ajoutée", "ar": "إضافة ملاحظة"},
    "approved": {"en": "Application approved", "fr": "Demande approuvée", "ar": "الموافقة على المطلب"},
    "rejected": {"en": "Application rejected", "fr": "Demande rejetée", "ar": "رفض المطلب"},
    "completed": {"en": "Application completed", "fr": "Demande finalisée", "ar": "إتمام المطلب"},
    "cancelled": {"en": "Application cancelled", "fr": "Demande annulée", "ar": "إلغاء المطلب"},
}

REQUIRED_DOC_TRANSLATIONS = {
    "CIN front side": {
        "en": "CIN front side",
        "fr": "CIN — Face recto",
        "ar": "بطاقة التعريف الوطنية — الوجه الأمامي",
    },
    "CIN back side": {
        "en": "CIN back side",
        "fr": "CIN — Face verso",
        "ar": "بطاقة التعريف الوطنية — الوجه الخلفي",
    },
    "Medical birth certificate": {
        "en": "Medical birth certificate",
        "fr": "Certificat médical de naissance",
        "ar": "شهادة ولادة طبية",
    },
    "Parents National ID cards (CIN)": {
        "en": "Parents' National ID cards (CIN)",
        "fr": "Copies CIN des deux parents",
        "ar": "نسخة من بطاقة التعريف الوطنية للأبوين",
    },
    "Marriage extract or family book": {
        "en": "Marriage extract or family book",
        "fr": "Extrait de mariage ou livret de famille",
        "ar": "مضمون زواج أو نسخة من الدفتر العائلي",
    },
    "Birth extracts of both spouses": {
        "en": "Birth extracts of both spouses",
        "fr": "Extraits de naissance des deux époux",
        "ar": "مضمون ولادة لكلّ من الزوجين",
    },
    "Premarital medical certificates": {
        "en": "Premarital medical certificates",
        "fr": "Certificats médicaux prénuptiaux",
        "ar": "الشهادة الطبية السابقة للزواج للزوجين",
    },
    "CIN copies of spouses and witnesses": {
        "en": "CIN copies of spouses and two witnesses",
        "fr": "Copies CIN des époux et de deux témoins",
        "ar": "نسخة من ب.ت.و للزوجين وللشاهدين",
    },
    "Medical death certificate": {
        "en": "Medical death certificate",
        "fr": "Certificat médical de décès",
        "ar": "شهادة طبية تثبت الوفاة",
    },
    "Deceased CIN or birth extract": {
        "en": "Deceased's CIN or birth extract",
        "fr": "CIN ou extrait de naissance du défunt",
        "ar": "بطاقة التعريف أو مضمون ولادة للمتوفى",
    },
    "Declarant National ID card (CIN)": {
        "en": "Declarant's National ID card (CIN)",
        "fr": "CIN du déclarant",
        "ar": "نسخة من ب.ت.و للشخص المُعلم",
    },
    "Marriage certificate extract": {
        "en": "Marriage certificate extract",
        "fr": "Extrait d'acte de mariage",
        "ar": "مضمون زواج",
    },
    "Head of household CIN copy": {
        "en": "Head of household CIN copy",
        "fr": "Copie CIN du chef de famille",
        "ar": "نسخة من ب.ت.و لرئيس العائلة",
    },
    "Passport-size photograph": {
        "en": "Passport-size photograph",
        "fr": "Photo d'identité",
        "ar": "صورة شمسية لرئيس العائلة",
    },
    "Loss declaration or marriage extract": {
        "en": "Loss declaration or marriage extract",
        "fr": "Déclaration de perte ou extrait de mariage",
        "ar": "تصريح بالضياع أو مضمون زواج",
    },
    "Death certificate extract": {
        "en": "Death certificate extract",
        "fr": "Extrait d'acte de décès",
        "ar": "مضمون وفاة",
    },
    "Applicant National ID card (CIN)": {
        "en": "Applicant's National ID card (CIN)",
        "fr": "Copie CIN du demandeur",
        "ar": "نسخة من بطاقة التعريف الوطنية",
    },
    "Document to legalize": {
        "en": "Document to legalize",
        "fr": "Document à légaliser",
        "ar": "الوثيقة المراد التعريف بالإمضاء عليها",
    },
    "Original document": {
        "en": "Original document",
        "fr": "Document original",
        "ar": "الوثيقة الأصلية",
    },
    "Copy to certify": {
        "en": "Copy to certify",
        "fr": "Copie à certifier conforme",
        "ar": "النسخة المراد الإشهاد بمطابقتها للأصل",
    },
    "Property title (ONPF)": {
        "en": "Property title (ONPF)",
        "fr": "Titre de propriété (ONPF)",
        "ar": "شهادة ملكية أو ما يثبت حق البناء",
    },
    "Architectural plans & technical sheet": {
        "en": "Architectural plans & technical sheet",
        "fr": "Plans d'architecture et fiche technique",
        "ar": "أمثلة هندسية وبطاقة إرشادات فنية",
    },
    "Municipal tax clearance certificate": {
        "en": "Municipal tax clearance certificate (Quitus)",
        "fr": "Quitus de paiement des taxes municipales",
        "ar": "شهادة إبراء في خلاص المعاليم البلدية",
    },
    "Subdivision plan": {
        "en": "Subdivision plan",
        "fr": "Plan de lotissement et dossier technique",
        "ar": "مثال التقسيم والملف الفني",
    },
    "National Business Register extract (RNE)": {
        "en": "National Business Register extract (RNE)",
        "fr": "Extrait du Registre National des Entreprises (RNE)",
        "ar": "مضمون من السجل الوطني للمؤسسات (RNE)",
    },
    "Site plan & requested area": {
        "en": "Site plan & requested area",
        "fr": "Plan de situation et surface demandée",
        "ar": "مثال موقعي يبيّن المساحة المطلوبة",
    },
    "Property title or STEG/SONEDE bill": {
        "en": "Property title or STEG/SONEDE bill",
        "fr": "Titre de propriété ou facture STEG / SONEDE",
        "ar": "شهادة ملكية أو فاتورة STEG / SONEDE",
    },
    "Signed request specifying date & venue": {
        "en": "Signed request specifying date & venue",
        "fr": "Demande précisant la date et le lieu",
        "ar": "مطلب يبيّن التاريخ والمكان",
    },
    "Supplementary document (agent request)": {
        "en": "Supplementary document (agent request)",
        "fr": "Pièce complémentaire (demandée par l'agent)",
        "ar": "وثيقة تكميلية (بطلب من العون البلدي)",
    },
}

REQUIRED_DOC_DESC_TRANSLATIONS = {
    "CIN front side": {
        "fr": "Photo nette du recto de votre CIN tunisienne.",
        "ar": "صورة واضحة للوجه الأمامي لبطاقة التعريف الوطنية التونسية.",
    },
    "CIN back side": {
        "fr": "Photo nette du verso de la même CIN tunisienne.",
        "ar": "صورة واضحة للوجه الخلفي لنفس بطاقة التعريف الوطنية.",
    },
    "Medical birth certificate": {
        "fr": "Attestation délivrée par l'hôpital, la clinique ou la sage-femme.",
        "ar": "شهادة صادرة عن المستشفى أو المصحة أو القابلة.",
    },
    "Parents National ID cards (CIN)": {
        "fr": "Copies des cartes d'identité nationales des deux parents.",
        "ar": "نسخة من بطاقتي التعريف الوطنيتين للأب والأم.",
    },
    "Marriage extract or family book": {
        "fr": "Extrait d'acte de mariage ou page du livret de famille.",
        "ar": "مضمون زواج أو نسخة من الدفتر العائلي.",
    },
    "Birth extracts of both spouses": {
        "fr": "Extraits récents (moins de 20 jours) pour les deux époux.",
        "ar": "مضمونا ولادة حديثان (أقل من 20 يوماً) للزوجين.",
    },
    "Premarital medical certificates": {
        "fr": "Certificats médicaux prénuptiaux officiels des deux époux.",
        "ar": "الشهادة الطبية السابقة للزواج لكلا الزوجين.",
    },
    "CIN copies of spouses and witnesses": {
        "fr": "Copies des CIN des futurs époux et de deux témoins.",
        "ar": "نسخ ب.ت.و للزوجين ولشاهدين بالغين.",
    },
    "Medical death certificate": {
        "fr": "Certificat médical constatant le décès.",
        "ar": "شهادة طبية تثبت تاريخ وسبب الوفاة.",
    },
    "Deceased CIN or birth extract": {
        "fr": "Carte d'identité ou extrait de naissance du défunt.",
        "ar": "بطاقة التعريف أو مضمون ولادة للمتوفى.",
    },
    "Declarant National ID card (CIN)": {
        "fr": "Carte d'identité nationale de la personne déclarant le décès.",
        "ar": "بطاقة التعريف الوطنية للشخص المصرح بالوفاة.",
    },
    "Marriage certificate extract": {
        "fr": "Extrait officiel de l'acte de mariage enregistré.",
        "ar": "مضمون رسمي من عقد الزواج المرسّم.",
    },
    "Head of household CIN copy": {
        "fr": "Copie de la CIN tunisienne du chef de famille.",
        "ar": "نسخة من بطاقة التعريف الوطنية لرئيس العائلة.",
    },
    "Passport-size photograph": {
        "fr": "Photo d'identité récente du chef de famille.",
        "ar": "صورة شمسية حديثة لرئيس العائلة.",
    },
    "Loss declaration or marriage extract": {
        "fr": "Déclaration de perte/détérioration ou extrait de mariage.",
        "ar": "تصريح بالضياع أو التلف أو مضمون زواج.",
    },
    "Death certificate extract": {
        "fr": "Extrait officiel de l'acte de décès.",
        "ar": "مضمون وفاة مستخرج من السجل البلدي.",
    },
    "Applicant National ID card (CIN)": {
        "fr": "Copie de la CIN tunisienne du demandeur.",
        "ar": "نسخة واضحة من بطاقة التعريف الوطنية لصاحب المطلب.",
    },
    "Document to legalize": {
        "fr": "Document portant la signature à légaliser.",
        "ar": "الوثيقة الحاملة للإمضاء المراد التعريف به.",
    },
    "Original document": {
        "fr": "Copie numérique du document original.",
        "ar": "الوثيقة الأصلية للمقارنة.",
    },
    "Copy to certify": {
        "fr": "Copie à certifier conforme à l'original.",
        "ar": "النسخة المطلوب الإشهاد بمطابقتها للأصل.",
    },
    "Property title (ONPF)": {
        "fr": "Titre foncier ou justificatif officiel de propriété.",
        "ar": "شهادة ملكية أو رسم عقاري أو ما يثبت حق البناء.",
    },
    "Architectural plans & technical sheet": {
        "fr": "Plans signés par un architecte inscrit et fiche technique.",
        "ar": "الأمثلة الهندسية الممضاة من مهندس معماري وبطاقة الإرشادات الفنية.",
    },
    "Municipal tax clearance certificate": {
        "fr": "Quitus attestant le paiement des taxes municipales (TCL / TIB).",
        "ar": "وصل أو شهادة إبراء تثبت خلاص المعاليم البلدية المستوجبة.",
    },
    "Subdivision plan": {
        "fr": "Plan de lotissement et dossier technique complet.",
        "ar": "مثال التقسيم العقاري والملف الفني.",
    },
    "National Business Register extract (RNE)": {
        "fr": "Extrait récent du Registre National des Entreprises (RNE).",
        "ar": "مضمون حديث من السجل الوطني للمؤسسات (RNE).",
    },
    "Site plan & requested area": {
        "fr": "Croquis indiquant l'emplacement et la surface souhaitée.",
        "ar": "مثال موقعي يحدّد المكان والمساحة المطلوبة بدقة.",
    },
    "Property title or STEG/SONEDE bill": {
        "fr": "Titre de propriété ou facture récente STEG / SONEDE.",
        "ar": "شهادة ملكية أو فاتورة حديثة لـ STEG أو SONEDE.",
    },
    "Signed request specifying date & venue": {
        "fr": "Demande signée indiquant la date, l'heure et le lieu.",
        "ar": "مطلب ممضى يحدّد تاريخ وتوقيت ومكان الحفل.",
    },
}

CHECK_TYPE_TRANSLATIONS = {
    "cin_identity": {"en": "CIN identity", "fr": "Identité CIN", "ar": "التثبّت من بطاقة التعريف"},
    "step1_template_match": {"en": "Step 1 · Template", "fr": "Étape 1 · Modèle officiel", "ar": "المرحلة 1 · مطابقة القالب الرسمي"},
    "step2_database_match": {"en": "Step 2 · Database", "fr": "Étape 2 · Base de données", "ar": "المرحلة 2 · قاعدة البيانات"},
    "cross_document_consistency": {"en": "Consistency", "fr": "Cohérence du dossier", "ar": "تناسق الوثائق"},
    "official_format": {"en": "Official format", "fr": "Format officiel", "ar": "الشكل الرسمي"},
    "document_type": {"en": "Document type", "fr": "Type de document", "ar": "نوع الوثيقة"},
    "issuing_authority": {"en": "Issuing authority", "fr": "Autorité émettrice", "ar": "الجهة المصدرة"},
    "reference_identifier": {"en": "Reference", "fr": "Référence", "ar": "المرجع الرسمي"},
    "completeness": {"en": "Completeness", "fr": "Complétude", "ar": "اكتمال الملف"},
}

REGISTRY_OP_TRANSLATIONS = {
    "identity": {"en": "Identity", "fr": "Identité", "ar": "الهوية"},
    "family_relationship": {"en": "Family relationship", "fr": "Lien de parenté", "ar": "القرابة العائلية"},
    "civil_status": {"en": "Civil status", "fr": "État civil", "ar": "سجل الحالة المدنية"},
    "eligibility": {"en": "Eligibility", "fr": "Éligibilité", "ar": "شروط الاستحقاق"},
}

REGISTRY_OUTCOME_TRANSLATIONS = {
    "valid": {"en": "Valid", "fr": "Valide", "ar": "مطابق"},
    "invalid": {"en": "Invalid", "fr": "Non conforme", "ar": "غير مطابق"},
    "manual_review": {"en": "Manual review", "fr": "Revue par agent", "ar": "مراجعة العون"},
}

AUTHORITY_TRANSLATIONS = {
    "Civil Status Office": {"fr": "Service de l'État Civil", "ar": "مصلحة الحالة المدنية"},
    "Municipal Administration": {"fr": "Administration municipale", "ar": "الإدارة البلدية"},
    "Urban Planning Department": {"fr": "Service de l'Urbanisme", "ar": "مصلحة التهيئة العمرانية"},
    "Municipal Traffic & Public Space Department": {"fr": "Service du Domaine Public", "ar": "مصلحة الملك العمومي والجولان"},
}

FEE_TRANSLATIONS = {
    "0.500 TND (fiscal stamp)": {"fr": "0,500 DT (timbre fiscal)", "ar": "0.500 د.ت (طابع جبائي)"},
    "0.750 TND per signature": {"fr": "0,750 DT par signature", "ar": "0.750 د.ت عن كل إمضاء"},
    "0.750 TND per copy": {"fr": "0,750 DT par copie", "ar": "0.750 د.ت عن كل نسخة"},
    "Free": {"fr": "Gratuit", "ar": "مجاني"},
    "According to municipal tariff": {"fr": "Selon le tarif municipal", "ar": "حسب التعريفة البلدية"},
}

EXACT_MESSAGE_TRANSLATIONS = {
    "Both CIN images were received. Verifying the identity now.": {
        "fr": "Les deux faces de la CIN ont été reçues. Vérification de l'identité en cours.",
        "ar": "تم استلام صورتي بطاقة التعريف الوطنية. جاري التثبّت من الهوية الآن.",
    },
    "More than one eligible registry match exists. Select the exact subject or record to continue.": {
        "fr": "Plusieurs actes correspondants ont été trouvés. Sélectionnez la personne ou l'acte souhaité pour continuer.",
        "ar": "يوجد أكثر من سجل مطابق في دفتر الحالة المدنية. يرجى اختيار المعني بالأمر أو الرسم للمواصلة.",
    },
    "Select an eligible registry option to continue.": {
        "fr": "Veuillez sélectionner une option valide pour continuer.",
        "ar": "يرجى اختيار أحد الخيارات المسجّلة للمواصلة.",
    },
    "The detected CIN matched a simulated registry citizen.": {
        "fr": "Le numéro CIN détecté correspond à un citoyen enregistré dans le registre civil.",
        "ar": "تمّت مطابقة رقم بطاقة التعريف الوطنية مع سجل الحالة المدنية بنجاح.",
    },
    "CIN identity matched the simulated registry.": {
        "fr": "L'identité CIN correspond au registre civil.",
        "ar": "تطابقت بطاقة التعريف الوطنية مع سجل الحالة المدنية.",
    },
    "The registered birth record is available.": {
        "fr": "L'acte de naissance enregistré est disponible.",
        "ar": "رسم الولادة متوفّر بالسجل المدني.",
    },
    "The family relationship and registered death record are valid.": {
        "fr": "Le lien de parenté et l'acte de décès sont valides.",
        "ar": "تم التثبّت من صلة القرابة ورسم الوفاة بنجاح.",
    },
    "The registered marriage record is available.": {
        "fr": "L'acte de mariage enregistré est disponible.",
        "ar": "رسم الزواج متوفّر بالسجل المدني.",
    },
    "No registered birth record exists for the selected citizen.": {
        "fr": "Aucun acte de naissance enregistré n'a été trouvé pour cette personne.",
        "ar": "لا يوجد رسم ولادة مسجّل للشخص المحدّد.",
    },
    "No registered death record was found for a parent or child of the identified applicant.": {
        "fr": "Aucun acte de décès enregistré n'a été trouvé pour un parent ou un enfant du demandeur.",
        "ar": "لا يوجد رسم وفاة مسجّل لأحد الوالدين أو الأبناء في السجل المدني.",
    },
    "No registered marriage record exists for this spouse.": {
        "fr": "Aucun acte de mariage enregistré n'existe pour cet époux.",
        "ar": "لا يوجد رسم زواج مسجّل لهذا المواطن في السجل المدني.",
    },
    "The uploaded image does not match the official Tunisian National ID card (CIN) template. Please upload clear photos of your real Tunisian CIN.": {
        "fr": "L'image déposée ne correspond pas au modèle officiel de la CIN tunisienne. Veuillez téléverser des photos nettes de votre vraie CIN tunisienne.",
        "ar": "الصورة المودعة لا تطابق قالب بطاقة التعريف الوطنية التونسية. يرجى رفع صورتين واضحتين لبطاقة تعريفك الوطنية الحقيقية.",
    },
    "The uploaded image does not match a readable Tunisian National ID card (CIN). Please upload clear photos of your real Tunisian CIN.": {
        "fr": "L'image déposée ne correspond pas à une CIN tunisienne lisible. Veuillez téléverser des photos nettes de votre vraie CIN tunisienne.",
        "ar": "الصورة المودعة لا تطابق بطاقة تعريف وطنية تونسية واضحة. يرجى رفع صورتين واضحتين لبطاقة تعريفك الحقيقية.",
    },
    "Please upload clear photos of your real Tunisian National ID card (CIN) so the 8-digit number can be verified.": {
        "fr": "Veuillez téléverser des photos nettes de votre vraie CIN tunisienne afin de vérifier le numéro à 8 chiffres.",
        "ar": "يرجى رفع صورتين واضحتين لبطاقة تعريفك الوطنية الحقيقية حتى يتسنّى قراءة الرقم ذي 8 أرقام.",
    },
    "Your dossier has been sent to a municipal agent for manual verification (max 24 hours).": {
        "fr": "Votre dossier a été transmis à un agent municipal pour vérification manuelle (délai maximum : 24 heures).",
        "ar": "تمت إحالة ملفك إلى عون البلدية للتثبّت اليدوي (الأجل الأقصى: 24 ساعة).",
    },
    "Step 1 PASSED: Tunisian National ID Card (CIN) official template matched.": {
        "fr": "Modèle officiel de la carte d'identité nationale (CIN) reconnu.",
        "ar": "تم التعرّف على بطاقة التعريف الوطنية التونسية بنجاح.",
    },
    "Step 1 PASSED: Official Tunisian municipal document template recognized.": {
        "fr": "Modèle officiel du document tunisien reconnu.",
        "ar": "تم التعرّف على القالب الرسمي للوثيقة التونسية بنجاح.",
    },
    "Step 2 skipped because Step 1 (document template) failed.": {
        "fr": "Vérification des données non effectuée car le format du document n'est pas conforme.",
        "ar": "تعذّر التثبّت من المعطيات في السجل لأن قالب الوثيقة غير مطابق.",
    },
    "Step 1 FAILED: Uploaded PDF does not match a recognized Tunisian official document template (missing Republic of Tunisia / municipal authority header).": {
        "fr": "Ce fichier PDF ne correspond pas à un document officiel tunisien reconnu. Veuillez déposer un document conforme.",
        "ar": "ملف PDF المودع لا يطابق وثيقة رسمية تونسية معترف بها. يرجى إيداع وثيقة رسمية واضحة.",
    },
    "Distinct file uploaded for this required document.": {
        "fr": "Fichier distinct déposé pour cette pièce requise.",
        "ar": "وثيقة مستقلة وواضحة لهذا المطلب.",
    },
    "Upload the distinct back-side image, not the front image again.": {
        "fr": "Veuillez déposer la face verso de la CIN et non la face recto une seconde fois.",
        "ar": "يرجى رفع صورة الوجه الخلفي للبطاقة وليس الوجه الأمامي مرّة أخرى.",
    },
    "Step 1 PASSED: Clear passport-style portrait image verified.": {
        "fr": "Photo d'identité claire et conforme.",
        "ar": "تم التثبّت من وضوح وصلاحية الصورة الشمسية.",
    },
    "Step 2 PASSED: Photo dimensions and quality conform to municipal requirements.": {
        "fr": "Dimensions et qualité de la photo conformes aux exigences municipales.",
        "ar": "أبعاد وجودة الصورة مطابقة لشروط الدفتر العائلي.",
    },
    "The certificate was generated from the simulated registry.": {
        "fr": "Votre extrait a été généré avec succès et est prêt à être consulté.",
        "ar": "تم إعداد المضمون بنجاح وهو جاهز للمراجعة والتحميل.",
    },
    "Upload all required documents before verification.": {
        "fr": "Veuillez déposer toutes les pièces requises avant la vérification.",
        "ar": "يرجى إيداع جميع الوثائق المطلوبة قبل إطلاق التثبّت.",
    },
    "Your account has been created successfully. You can now log in.": {
        "fr": "Votre compte a été créé avec succès. Vous pouvez maintenant vous connecter.",
        "ar": "تم إنشاء حسابك بنجاح. يمكنك تسجيل الدخول الآن.",
    },
    "You have been logged out successfully.": {
        "fr": "Vous avez été déconnecté avec succès.",
        "ar": "تم تسجيل الخروج بنجاح.",
    },
    "Your profile has been updated.": {
        "fr": "Votre profil a été mis à jour.",
        "ar": "تم تحيين معطياتك الشخصية بنجاح.",
    },
    "Comment added successfully.": {
        "fr": "Note ajoutée avec succès.",
        "ar": "تمت إضافة الملاحظة بنجاح.",
    },
    "Please enter a valid comment.": {
        "fr": "Veuillez saisir une note valide.",
        "ar": "يرجى كتابة ملاحظة صحيحة.",
    },
    "Please provide an explanation of the required additional documents.": {
        "fr": "Veuillez préciser les pièces complémentaires demandées.",
        "ar": "يرجى توضيح الوثائق التكميلية المطلوبة.",
    },
    "A rejection reason is mandatory.": {
        "fr": "Le motif de rejet est obligatoire.",
        "ar": "ذكر سبب الرفض إجباري.",
    },
    "This certificate is already revoked.": {
        "fr": "Ce document est déjà révoqué.",
        "ar": "هذه الوثيقة ملغاة مسبقاً.",
    },
    "This request cannot be transferred to manual review in its current state.": {
        "fr": "Cette demande ne peut pas être transférée en revue manuelle dans son état actuel.",
        "ar": "لا يمكن إحالة هذا المطلب إلى المراجعة في حالته الحالية.",
    },
    "Documents uploaded successfully.": {
        "fr": "Toutes vos pièces ont été déposées avec succès.",
        "ar": "تم إيداع جميع الوثائق بنجاح.",
    },
    "Please select the required documents to upload.": {
        "fr": "Veuillez sélectionner les pièces requises à déposer.",
        "ar": "يرجى اختيار الوثائق المطلوبة قبل الإيداع.",
    },
    "Unique document content verified across request.": {
        "fr": "Contenu unique vérifié pour l'ensemble du dossier.",
        "ar": "تم التثبّت من عدم تكرار الوثيقة داخل المطلب.",
    },
    "Not evaluated: an authoritative reference template and service-specific comparison rules have not been configured.": {
        "fr": "En attente de vérification manuelle par un agent municipal.",
        "ar": "في انتظار المراجعة من طرف العون البلدي.",
    },
    "Application created for database municipal service.": {
        "fr": "Demande créée sur la plateforme municipale.",
        "ar": "تم إنشاء المطلب عبر البوابة البلدية.",
    },
    "Application created for document upload.": {
        "fr": "Demande créée pour le dépôt des pièces.",
        "ar": "تم إنشاء المطلب لإيداع الوثائق.",
    },
    "Request created online by citizen.": {
        "fr": "Demande déposée en ligne par le citoyen.",
        "ar": "تم تقديم المطلب عن بُعد من طرف المواطن.",
    },
    "Validated documents routed to employee manual review.": {
        "fr": "Pièces vérifiées et dossier transmis à l'agent municipal.",
        "ar": "تم التثبّت من الوثائق وإحالة الملف لمراجعة العون البلدي.",
    },
    "Automated checks passed; routed to municipal agent queue.": {
        "fr": "Vérifications automatiques réussies ; dossier transmis à l'agent municipal.",
        "ar": "نجح التثبّت الآلي وتمت إحالة الملف إلى العون البلدي.",
    },
    "Automatic service routed to document generation.": {
        "fr": "Validation automatique réussie et document généré.",
        "ar": "تمت المصادقة الآلية وإصدار الوثيقة.",
    },
    "Citizen requested manual verification by a municipal agent (max 24 hours).": {
        "fr": "Le citoyen a demandé une vérification manuelle par un agent municipal (24h max).",
        "ar": "طلب المواطن إحالة الملف لمراجعة العون البلدي (الأجل الأقصى: 24 ساعة).",
    },
    "Request cancelled by the citizen.": {
        "fr": "Demande annulée par le citoyen.",
        "ar": "تم إلغاء المطلب من طرف المواطن.",
    },
    "You have been logged out successfully.": {
        "fr": "Vous avez été déconnecté avec succès.",
        "ar": "تم تسجيل الخروج بنجاح.",
    },
    "Your account has been created successfully. You can now log in.": {
        "fr": "Votre compte a été créé avec succès. Vous pouvez vous connecter.",
        "ar": "تم إنشاء حسابك بنجاح. يمكنك الآن تسجيل الدخول.",
    },
    "Internal agent note added.": {
        "fr": "Note interne ajoutée par l'agent.",
        "ar": "تمت إضافة ملاحظة داخلية من طرف العون البلدي.",
    },
    "Please upload the required document file(s) before submitting.": {
        "fr": "Veuillez joindre les pièces justificatives requises avant de valider.",
        "ar": "يرجى إرفاق الوثائق المطلوبة قبل الإرسال.",
    },
    "Your profile has been updated.": {
        "fr": "Votre profil a été mis à jour.",
        "ar": "تم تحيين بياناتك الشخصية بنجاح.",
    },
    "Comment added.": {
        "fr": "Commentaire ajouté.",
        "ar": "تمت إضافة الملاحظة بنجاح.",
    },
    "Your dossier has been sent to a municipal agent for manual verification (max 24 hours).": {
        "fr": "Votre dossier a été transmis à un agent municipal pour vérification manuelle (24h max).",
        "ar": "تم إرسال ملفك إلى العون البلدي للتثبّت اليدوي (الأجل الأقصى: 24 ساعة).",
    },
    "This request cannot be transferred to manual review in its current state.": {
        "fr": "Cette demande ne peut pas être transférée en revue manuelle dans son état actuel.",
        "ar": "لا يمكن إحالة هذا المطلب للمراجعة اليدوية في حالته الحالية.",
    },
    "Required documents missing": {
        "fr": "Pièces obligatoires manquantes",
        "ar": "وثائق مطلوبة ناقصة",
    },
    "Supplementary document sent to the municipal agent for review.": {
        "fr": "Pièce complémentaire envoyée à l'agent municipal pour examen.",
        "ar": "تم إرسال الوثيقة التكميلية إلى العون البلدي للمراجعة.",
    },
    "Supplementary document submitted for municipal agent review.": {
        "fr": "Pièce complémentaire déposée pour examen par l'agent municipal.",
        "ar": "تم إيداع وثيقة تكميلية وإحالة الملف لمراجعة العون البلدي.",
    },
    "Please select a supplementary file to upload.": {
        "fr": "Veuillez sélectionner un fichier complémentaire à joindre.",
        "ar": "يرجى اختيار الوثيقة التكميلية المراد إرسالها.",
    },
    "Please enter a valid email address.": {
        "fr": "Veuillez saisir une adresse e-mail valide.",
        "ar": "يرجى إدخال بريد إلكتروني صحيح.",
    },
    "Password must be at least 8 characters long.": {
        "fr": "Le mot de passe doit contenir au moins 8 caractères.",
        "ar": "يجب أن تحتوي كلمة العبور على 8 أحرف على الأقل.",
    },
    "An account with this email address already exists.": {
        "fr": "Un compte existe déjà avec cette adresse e-mail.",
        "ar": "يوجد حساب مسجّل مسبقاً بهذا البريد الإلكتروني.",
    },
    "First name, last name, and valid birth date are required.": {
        "fr": "Le prénom, le nom et une date de naissance valide sont obligatoires.",
        "ar": "الاسم واللقب وتاريخ ولادة صحيح مطلوبة.",
    },
    "CIN must be exactly 8 digits (or leave empty for minors).": {
        "fr": "La CIN doit contenir exactement 8 chiffres (ou rester vide pour les mineurs).",
        "ar": "يجب أن يتكوّن رقم بطاقة التعريف الوطنية من 8 أرقام (أو يُترك فارغاً للقُصّر).",
    },
    "A citizen with this CIN already exists in the civil registry.": {
        "fr": "Un citoyen avec cette CIN existe déjà dans le registre civil.",
        "ar": "يوجد مواطن مسجّل مسبقاً بنفس رقم بطاقة التعريف الوطنية.",
    },
}

DATE_RANGE_TRANSLATIONS = {
    "7": {"en": "Last 7 days", "fr": "7 derniers jours", "ar": "آخر 7 أيام"},
    "30": {"en": "Last 30 days", "fr": "30 derniers jours", "ar": "آخر 30 يوماً"},
    "90": {"en": "Last 90 days", "fr": "90 derniers jours", "ar": "آخر 90 يوماً"},
    "all": {"en": "All time", "fr": "Tout", "ar": "الكل"},
}


def localize_dynamic_message(text, lang="en"):
    if not text:
        return ""
    raw = str(text).strip()
    if raw.startswith("[IN_PERSON]"):
        cleaned = raw[len("[IN_PERSON]"):].strip()
        if lang == "ar":
            return f"حضورياً لدى أقرب دائرة بلدية: {cleaned}"
        if lang == "fr":
            return f"En personne à la municipalité : {cleaned}"
        return f"In person at nearest municipality: {cleaned}"

    import re
    from .municipal_registry import localize_citizen_names_in_text

    def _loc_names(val: str) -> str:
        return localize_citizen_names_in_text(val, lang)

    # Bidirectional translation for persisted Step 3 dossier business-rule messages
    # so switching EN <-> FR <-> AR on the verification page updates BOTH sentence & citizen names!
    # 1. Declared person/deceased mismatch (AR / FR / EN)
    for pat in (
        r"^الاسم المصرّح به \((.+?)\) لا يطابق (?:الشخص الوارد|الشخص|اسم المتوفى) بهذه الوثيقة \((.+?)\)\.?$",
        r"^Declared (?:person|deceased) \((.+?)\) does not match the citizen on this document \((.+?)\)\.?$",
        r"^(?:Le défunt déclaré|La personne déclarée) \((.+?)\) ne correspond pas (?:au citoyen sur ce document|à ce document) \((.+?)\)\.?$",
    ):
        m = re.match(pat, raw)
        if m:
            a_name = _loc_names(m.group(1).strip())
            b_name = _loc_names(m.group(2).strip())
            if lang == "ar":
                return f"الاسم المصرّح به ({a_name}) لا يطابق الشخص الوارد بهذه الوثيقة ({b_name})."
            if lang == "fr":
                return f"La personne déclarée ({a_name}) ne correspond pas au citoyen sur ce document ({b_name})."
            return f"Declared person ({a_name}) does not match the citizen on this document ({b_name})."

    # 2. Death already registered (AR / FR / EN)
    for pat in (
        r"^وفاة «(.+?)» مرسّمة مسبقاً بالسجل المدني \(بتاريخ ([^)]+)\) — .+$",
        r"^Death of (.+?) is already registered \(([^)]+)\) — .+$",
        r"^Le décès de (.+?) est déjà enregistré \(([^)]+)\) — .+$",
    ):
        m = re.match(pat, raw)
        if m:
            cname = _loc_names(m.group(1).strip())
            dt = m.group(2).strip()
            if lang == "ar":
                return f"وفاة «{cname}» مرسّمة مسبقاً بالسجل المدني (بتاريخ {dt}) — لا يمكن ترسيم وفاة شخص مرتين."
            if lang == "fr":
                return f"Le décès de {cname} est déjà enregistré ({dt}) — double enregistrement interdit."
            return f"Death of {cname} is already registered ({dt}) — cannot register a death twice."

    # 3. Burial living citizen (AR / FR / EN)
    for pat in (
        r"^المواطن\(ة\) «(.+?)» على قيد الحياة ولا يوجد له رسم وفاة مسجّل — .+$",
        r"^(.+?) has no registered death record — .+$",
        r"^(.+?) n'a aucun acte de décès enregistré — .+$",
    ):
        m = re.match(pat, raw)
        if m:
            cname = _loc_names(m.group(1).strip())
            if lang == "ar":
                return f"المواطن(ة) «{cname}» على قيد الحياة ولا يوجد له رسم وفاة مسجّل — لا يمكن إصدار رخصة دفن لشخص حيّ."
            if lang == "fr":
                return f"{cname} n'a aucun acte de décès enregistré — impossible de délivrer une autorisation d'inhumation pour une personne vivante."
            return f"{cname} has no registered death record — cannot issue a burial authorization for a living citizen."

    # 4. Burial already authorized (AR / FR / EN)
    for pat in (
        r"^تم إصدار رخصة دفن مسبقاً للمتوفى «(.+?)» \(المرجع: ([^)]+)\) — .+$",
        r"^A burial authorization has already been issued for (.+?) \(Ref\. ([^)]+)\) — .+$",
        r"^Une autorisation d'inhumation a déjà été délivrée pour (.+?) \(Réf\. ([^)]+)\) — .+$",
    ):
        m = re.match(pat, raw)
        if m:
            cname = _loc_names(m.group(1).strip())
            ref = m.group(2).strip()
            if lang == "ar":
                return f"تم إصدار رخصة دفن مسبقاً للمتوفى «{cname}» (المرجع: {ref}) — لا يمكن منح رخصة دفن ثانية لنفس المتوفى."
            if lang == "fr":
                return f"Une autorisation d'inhumation a déjà été délivrée pour {cname} (Réf. {ref}) — impossible d'en délivrer une seconde."
            return f"A burial authorization has already been issued for {cname} (Ref. {ref}) — cannot issue a second burial permit."

    # Smooth citizen-friendly rendering for Step 1 / Step 2 messages in ALL languages (EN, FR, AR)
    m = re.search(r"Reference ([A-Z0-9-]+) does NOT exist", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"لم يتم العثور على الوثيقة ذات المرجع {ref} في السجلات البلدية التونسية."
        if lang == "fr":
            return f"Le document portant la référence {ref} est introuvable dans les registres municipaux."
        return f"Document reference {ref} was not found in the municipal registry."

    m = re.search(r"CIN (\d{8}).*does NOT exist", raw)
    if m:
        cin = m.group(1)
        if lang == "ar":
            return f"رقم بطاقة التعريف {cin} غير مسجّل في السجل المدني التونسي."
        if lang == "fr":
            return f"Le numéro CIN {cin} n'est pas enregistré dans le registre civil tunisien."
        return f"CIN number {cin} was not found in the Tunisian civil registry."

    if lang == "en":
        cleaned_en = re.sub(r"^Step [12]\s+(?:FAILED|PASSED):\s*", "", raw)
        return _loc_names(cleaned_en)
    if raw in EXACT_MESSAGE_TRANSLATIONS:
        return _loc_names(EXACT_MESSAGE_TRANSLATIONS[raw].get(lang, raw))

    # Extracted official identifier: XXX
    m = re.match(r"^Extracted official identifier:\s*(.+)$", raw)
    if m:
        ref = m.group(1).strip()
        if lang == "ar":
            return f"المرجع الرسمي المستخرج: {ref}"
        if lang == "fr":
            return f"Référence officielle extraite : {ref}"

    # All N required document(s) uploaded.
    m = re.match(r"^All (\d+) required document\(s\) uploaded\.?$", raw)
    if m:
        n = m.group(1)
        if lang == "ar":
            return f"تم إيداع جميع الوثائق المطلوبة ({n})."
        if lang == "fr":
            return f"Toutes les pièces requises ({n}) ont été déposées."

    # Uploaded <doc name> as version N.
    m = re.match(r"^Uploaded (.+) as version (\d+)\.$", raw)
    if m:
        doc_en, ver = m.group(1).strip(), m.group(2)
        doc_loc = REQUIRED_DOC_TRANSLATIONS.get(doc_en, {}).get(lang, doc_en)
        if lang == "ar":
            return f"تم إيداع وثيقة ({doc_loc}) — النسخة {ver}."
        if lang == "fr":
            return f"Pièce déposée ({doc_loc}) — version {ver}."

    # Approved by <employee>. Document reference: <ref>.
    m = re.match(r"^Approved by (.+?)\.\s*Document reference:\s*([^.]+)\.?$", raw)
    if m:
        agent_name, doc_ref = m.group(1).strip(), m.group(2).strip()
        if lang == "ar":
            return f"تمت الموافقة من طرف العون البلدي ({agent_name}). مرجع الوثيقة: {doc_ref}."
        if lang == "fr":
            return f"Approuvée par {agent_name}. Référence du document : {doc_ref}."

    # Approved and certificate ... generated.
    if raw.startswith("Approved and certificate"):
        return "تمت الموافقة وإصدار الوثيقة الرسمية." if lang == "ar" else "Demande approuvée et document officiel généré."

    # Documents routed to employee manual review...
    if raw.startswith("Documents routed to employee manual review"):
        return "تمت إحالة الوثائق لمراجعة العون البلدي." if lang == "ar" else "Documents transmis à l'agent municipal."

    # "<Document name> uploaded successfully."
    m = re.match(r"^(.+) uploaded successfully\.$", raw)
    if m:
        doc_en = m.group(1).strip()
        doc_loc = REQUIRED_DOC_TRANSLATIONS.get(doc_en, {}).get(lang, doc_en)
        if lang == "ar":
            return f"تم إيداع وثيقة ({doc_loc}) بنجاح."
        if lang == "fr":
            return f"Document ({doc_loc}) déposé avec succès."

    # Request REQ-... is ready.
    m = re.match(r"^Request (REQ-[\w-]+) is ready\.$", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تم إنشاء المطلب عدد {ref} بنجاح."
        if lang == "fr":
            return f"La demande {ref} est prête."

    # Request REQ-... has been cancelled.
    m = re.match(r"^Request (REQ-[\w-]+) has been cancelled\.$", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تم إلغاء المطلب عدد {ref}."
        if lang == "fr":
            return f"La demande {ref} a été annulée."

    # Request REQ-... is now assigned to you.
    m = re.match(r"^Request (REQ-[\w-]+) is now assigned to you\.$", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تم إسناد المطلب عدد {ref} لك."
        if lang == "fr":
            return f"La demande {ref} vous est désormais assignée."

    # Request REQ-... approved...
    m = re.match(r"^Request (REQ-[\w-]+) approved\.", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تمت الموافقة على المطلب {ref} وإصدار الوثيقة وإشعار المواطن."
        if lang == "fr":
            return f"Demande {ref} approuvée et document délivré au citoyen."

    # Citizen rejection notification title & body
    m = re.match(r"^Update on your request (REQ-[\w-]+)$", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تحديث بخصوص مطلبك {ref}"
        if lang == "fr":
            return f"Mise à jour de votre demande {ref}"

    m = re.match(
        r"^Your request (REQ-[\w-]+) for (.+?) was rejected by the municipality\.\s*Reason:\s*(.+)$",
        raw,
        flags=re.DOTALL,
    )
    if m:
        ref, svc_en, reason_txt = m.group(1), m.group(2).strip(), m.group(3).strip()
        if lang == "ar":
            return f"تم رفض مطلبك {ref} من قبل البلدية.\n\nسبب الرفض: {reason_txt}"
        if lang == "fr":
            return f"Votre demande {ref} a été rejetée par la municipalité.\n\nMotif du rejet : {reason_txt}"

    # Request REQ-... rejected...
    m = re.match(r"^Request (REQ-[\w-]+) rejected", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تم رفض المطلب {ref} وإشعار المواطن."
        if lang == "fr":
            return f"Demande {ref} rejetée et citoyen notifié."

    # Citizen notified to provide additional documents for REQ-...
    m = re.match(r"^Citizen notified to provide additional documents for (REQ-[\w-]+)\.", raw)
    if m:
        ref = m.group(1)
        if lang == "ar":
            return f"تم إشعار المواطن بطلب الوثائق التكميلية للمطلب {ref}."
        if lang == "fr":
            return f"Citoyen notifié pour fournir des pièces complémentaires ({ref})."

    # Marked X notification(s) as read.
    if raw.startswith("Marked ") and "notification" in raw:
        if lang == "ar":
            return "تم تحديد الإشعارات كمقروءة."
        if lang == "fr":
            return "Notifications marquées comme lues."

    # Certificate ... has been revoked.
    if raw.startswith("Certificate ") and raw.endswith("has been revoked."):
        if lang == "ar":
            return "تم إلغاء الوثيقة بنجاح."
        if lang == "fr":
            return "Le document a été révoqué."

    # Updated user role / service / account
    if raw.startswith("Updated ") and " role to " in raw:
        return "تم تحيين صفة المستخدم بنجاح." if lang == "ar" else "Rôle utilisateur mis à jour."
    if raw.startswith("Account ") and raw.endswith("created successfully."):
        return "تم إنشاء الحساب بنجاح وإضافته لقاعدة البيانات." if lang == "ar" else "Compte créé et enregistré dans la base."
    if raw.startswith("Citizen '") and raw.endswith("added to the civil registry."):
        return "تمت إضافة المواطن إلى قاعدة بيانات السجل المدني بنجاح." if lang == "ar" else "Citoyen ajouté au registre civil."
    if raw.startswith("Account ") and ("activated" in raw or "deactivated" in raw):
        return "تم تحيين حالة الحساب بنجاح." if lang == "ar" else "Statut du compte mis à jour."
    if raw.startswith("Municipal service '") and raw.endswith("created successfully."):
        return "تمت إضافة الخدمة البلدية الجديدة بنجاح وهي متاحة الآن للمواطنين." if lang == "ar" else "Nouveau service municipal ajouté avec succès."
    if raw == "Please enter a municipal service name.":
        return "يرجى إدخال اسم الخدمة البلدية." if lang == "ar" else "Veuillez saisir le nom du service municipal."
    if raw.startswith("Updated municipal service"):
        return "تم تحيين إعدادات الخدمة البلدية بنجاح." if lang == "ar" else "Service municipal mis à jour."

    # CIN XXXXXXXX is not registered in the Tunisian civil registry database...
    m = re.search(r"CIN (\d{8}) is not registered", raw)
    if m:
        cin = m.group(1)
        if lang == "ar":
            return f"بطاقة التعريف عدد {cin} غير مسجّلة في قاعدة بيانات السجل المدني التونسي (غير مرسّم أو غير مقيم بتونس)."
        if lang == "fr":
            return f"La CIN n° {cin} n'est pas enregistrée dans le registre civil tunisien (non inscrit ou non résident en Tunisie)."

    # Reference XXX verified in database (...)
    m = re.search(r"Reference ([A-Z0-9-]+) verified in database \((.+)\)\.", raw)
    if m:
        ref, detail = m.group(1), _loc_names(m.group(2))
        if lang == "ar":
            return f"تم التثبّت من صحة المرجع {ref} في السجلات البلدية ({detail})."
        if lang == "fr":
            return f"Référence {ref} vérifiée dans les registres municipaux ({detail})."

    # CIN XXXXXXXX verified/matched
    m = re.search(r"Step 2 PASSED: CIN (\d{8})", raw)
    if m:
        cin = m.group(1)
        if lang == "ar":
            return f"تم التثبّت من بطاقة التعريف عدد {cin} في السجل المدني بنجاح."
        if lang == "fr":
            return f"La CIN n° {cin} a été vérifiée avec succès dans le registre civil."

    # Step 1 FAILED (Invalid Tunisian CIN template)
    if "Wrong document type: uploaded '" in raw:
        m = re.match(r"^Wrong document type: uploaded '([^']+)' instead of '([^']+)'\.$", raw)
        if m:
            from .business_rules import DOC_TYPE_LABELS
            en_to_loc = {v["en"]: v.get(lang, v["en"]) for v in DOC_TYPE_LABELS.values()}
            actual_en, expected_en = m.group(1), m.group(2)
            actual_loc = en_to_loc.get(actual_en, actual_en)
            expected_loc = " / ".join(en_to_loc.get(p.strip(), p.strip()) for p in expected_en.split("/"))
            if lang == "ar":
                return f"نوع الوثيقة غير مطابق: تم إيداع «{actual_loc}» بدل «{expected_loc}»."
            if lang == "fr":
                return f"Type de document incorrect : « {actual_loc} » déposé au lieu de « {expected_loc} »."

    if raw.startswith("Wrong document type:"):
        m = re.search(r"'([^']+)'\.$", raw)
        expected = m.group(1) if m else ""
        if expected:
            from .business_rules import DOC_TYPE_LABELS
            en_to_loc = {v["en"]: v.get(lang, v["en"]) for v in DOC_TYPE_LABELS.values()}
            expected_loc = " / ".join(en_to_loc.get(p.strip(), p.strip()) for p in expected.split("/"))
            if lang == "ar":
                return f"نوع الوثيقة غير مطابق: هذه الخانة تتطلّب «{expected_loc}»."
            if lang == "fr":
                return f"Type de document incorrect : ce champ requiert « {expected_loc} »."
        return "نوع الوثيقة المودعة غير مطابق للوثيقة المطلوبة." if lang == "ar" else "Le document déposé ne correspond pas au type requis."

    if "requires an official Tunisian National ID Card (CIN) image" in raw:
        if lang == "ar":
            return "هذه الخانة تتطلّب صورة رسمية لبطاقة التعريف الوطنية التونسية (JPG أو PNG) وليس ملف PDF."
        if lang == "fr":
            return "Ce champ requiert une image officielle de la CIN tunisienne (JPG/PNG), pas un PDF."

    if "No registered death record exists in the civil registry" in raw:
        if lang == "ar":
            return "لا يوجد رسم وفاة مسجّل في السجل المدني لهذا المواطن."
        if lang == "fr":
            return "Aucun acte de décès enregistré dans le registre civil pour ce citoyen."

    if "No registered marriage record exists in the civil registry" in raw:
        if lang == "ar":
            return "لا يوجد رسم زواج مسجّل في السجل المدني لهذا المواطن."
        if lang == "fr":
            return "Aucun acte de mariage enregistré dans le registre civil pour ce citoyen."

    if "Duplicate file bytes uploaded" in raw:
        if lang == "ar":
            return "تم إيداع نفس الملف المكرّر في أكثر من خانة. يرجى رفع الوثيقة المناسبة لكل خانة."
        if lang == "fr":
            return "Le même fichier a été déposé dans plusieurs champs. Veuillez fournir chaque pièce distinctement."

    if "Passport photograph must be a JPG or PNG" in raw or "passport-photo requirements" in raw:
        if lang == "ar":
            return "يجب إرفاق صورة شمسية واضحة (JPG أو PNG) مطابقة لمقاييس الصورة التعريفية."
        if lang == "fr":
            return "Veuillez joindre une photo d'identité portrait claire au format JPG ou PNG."

    if "Uploaded document appears empty or unreadable" in raw or "does not contain valid municipal request content" in raw:
        if lang == "ar":
            return "الوثيقة المودعة فارغة أو غير مقروءة أو لا تحتوي على محتوى إداري صالح."
        if lang == "fr":
            return "Le document déposé est vide, illisible ou ne contient pas de contenu administratif valide."

    if "Step 1 FAILED" in raw:
        if lang == "ar":
            return "الوثيقة المودعة لا تطابق القالب الرسمي التونسي المطلوب. يرجى رفع وثيقة رسمية صحيحة وواضحة."
        if lang == "fr":
            return "Le document déposé ne correspond pas au modèle officiel tunisien requis. Veuillez joindre un document valide."

    # Both front and back images of the same CIN are required
    if "Both front and back images of the same CIN are required" in raw:
        if lang == "ar":
            return "يرجى رفع صورتي الوجه الأمامي والوجه الخلفي لنفس بطاقة التعريف الوطنية."
        if lang == "fr":
            return "Les faces recto et verso de la même CIN tunisienne sont obligatoires."

    # Assigned to municipal agent ...
    m = re.match(r"^Assigned to municipal agent (.+)\.$", raw)
    if m:
        agent_name = m.group(1).strip()
        if lang == "ar":
            return f"تم إسناد الملف إلى العون البلدي: {agent_name}."
        if lang == "fr":
            return f"Assigné à l'agent municipal : {agent_name}."

    # Public note sent to citizen: ...
    m = re.match(r"^Public note sent to citizen:\s*(.+)$", raw)
    if m:
        note = m.group(1).strip()
        if lang == "ar":
            return f"رسالة موجهة للمواطن: {note}"
        if lang == "fr":
            return f"Message envoyé au citoyen : {note}"

    # Notification titles & bodies
    def _loc_service_en_name(en_name):
        key = en_name.strip().lower()
        for slug, entry in SERVICE_TRANSLATIONS.items():
            # match by English slug words
            if slug.replace("-", " ") == key:
                return entry.get(lang, (en_name,))[0]
        # fallback partial match
        fallback_map = {
            "birth certificate extract": "birth-certificate-extract",
            "marriage certificate extract": "marriage-certificate-extract",
            "death certificate extract": "death-certificate-extract",
            "birth registration": "birth-registration",
            "marriage contract": "marriage-contract",
            "death registration": "death-registration",
            "family book (first issuance)": "family-book-first-issuance",
            "family book (duplicate)": "family-book-duplicate",
            "burial authorization": "burial-authorization",
            "signature legalization": "signature-legalization",
            "copy conformity certification": "copy-conformity-certification",
            "building permit": "building-permit",
            "subdivision approval": "subdivision-approval",
            "sidewalk occupation permit": "sidewalk-occupation-permit",
            "street naming certificate": "street-naming-certificate",
            "family ceremony authorization": "family-ceremony-authorization",
            "residence certificate": "residence-certificate",
        }
        slug = fallback_map.get(key)
        if slug and slug in SERVICE_TRANSLATIONS and lang in SERVICE_TRANSLATIONS[slug]:
            return SERVICE_TRANSLATIONS[slug][lang][0]
        return en_name

    m = re.match(r"^Your (.+) is approved and ready$", raw)
    if m:
        svc = _loc_service_en_name(m.group(1))
        return f"تمت الموافقة على مطلب ({svc}) والوثيقة جاهزة" if lang == "ar" else f"Votre demande ({svc}) est approuvée et prête"

    m = re.match(r"^Your (.+) is ready$", raw)
    if m:
        svc = _loc_service_en_name(m.group(1))
        return f"وثيقة ({svc}) جاهزة للتحميل" if lang == "ar" else f"Votre document ({svc}) est prêt"

    m = re.match(r"^Good news! Your request (REQ-[\w-]+) for (.+) has been approved by the municipality\. Your document \(reference ([^)]+)\)", raw)
    if m:
        req_ref, svc_en, doc_ref = m.group(1), m.group(2), m.group(3)
        svc = _loc_service_en_name(svc_en)
        if lang == "ar":
            return f"تمت الموافقة على مطلبكم عدد {req_ref} ({svc}) من طرف البلدية. الوثيقة الرسمية (المرجع {doc_ref}) جاهزة الآن للتحميل من فضاء المواطن."
        if lang == "fr":
            return f"Votre demande {req_ref} ({svc}) a été approuvée par la municipalité. Votre document ({doc_ref}) est disponible au téléchargement."

    m = re.match(r"^Automatic verification succeeded for (REQ-[\w-]+)\. Your document \(([^)]+)\) is ready to download\.$", raw)
    if m:
        req_ref, doc_ref = m.group(1), m.group(2)
        if lang == "ar":
            return f"نجح التثبّت الآلي للمطلب {req_ref}. الوثيقة ({doc_ref}) جاهزة للتحميل."
        if lang == "fr":
            return f"Vérification automatique réussie pour {req_ref}. Votre document ({doc_ref}) est prêt au téléchargement."

    m = re.match(r"^Verification passed for request (REQ-[\w-]+)\. Your (.+) is ready for review and download\.$", raw)
    if m:
        req_ref, svc_en = m.group(1), m.group(2)
        svc = _loc_service_en_name(svc_en)
        if lang == "ar":
            return f"نجح التثبّت للمطلب {req_ref}. وثيقة ({svc}) جاهزة للمعاينة والتحميل."
        if lang == "fr":
            return f"Vérification réussie pour {req_ref}. Votre document ({svc}) est prêt."

    m = re.match(r"^Missing documents:\s*(.+)$", raw)
    if m:
        parts = [p.strip() for p in m.group(1).split(",") if p.strip()]
        loc_parts = [REQUIRED_DOC_TRANSLATIONS.get(p, {}).get(lang, p) for p in parts]
        joined = "، ".join(loc_parts) if lang == "ar" else ", ".join(loc_parts)
        return f"وثائق ناقصة: {joined}" if lang == "ar" else f"Pièces manquantes : {joined}"

    m = re.match(r"^Additional documents (?:needed|requested) for (REQ-[\w-]+)$", raw)
    if m:
        ref = m.group(1)
        return f"وثائق تكميلية مطلوبة للمطلب {ref}" if lang == "ar" else f"Pièces complémentaires demandées pour {ref}"

    m = re.match(r"^Document correction needed for (REQ-[\w-]+)$", raw)
    if m:
        ref = m.group(1)
        return f"مطلوب تصحيح وثائق المطلب {ref}" if lang == "ar" else f"Correction de pièces requise pour {ref}"

    m = re.match(r"^Update on your request (REQ-[\w-]+)$", raw)
    if m:
        ref = m.group(1)
        return f"تحديث بخصوص المطلب {ref}" if lang == "ar" else f"Mise à jour de votre demande {ref}"

    m = re.match(r"^Message regarding (REQ-[\w-]+)$", raw)
    if m:
        ref = m.group(1)
        return f"رسالة بخصوص المطلب {ref}" if lang == "ar" else f"Message concernant la demande {ref}"

    m = re.match(r"^Your request (REQ-[\w-]+) was approved\. Download certificate ([^.]+)\.$", raw)
    if m:
        req_ref, doc_ref = m.group(1), m.group(2)
        return f"تمت الموافقة على المطلب {req_ref}. يمكنك تحميل الوثيقة ({doc_ref})." if lang == "ar" else f"Votre demande {req_ref} a été approuvée. Téléchargez {doc_ref}."

    # Uploaded ...
    if raw.startswith("Document uploaded") or raw.startswith("Uploaded "):
        if lang == "ar":
            return "تم إيداع الوثيقة بنجاح."
        if lang == "fr":
            return "Document déposé avec succès."

    return _loc_names(raw)


def get_language(request):
    lang = request.session.get(SESSION_LANGUAGE_KEY, DEFAULT_LANGUAGE)
    if lang not in SUPPORTED_LANGUAGES:
        return DEFAULT_LANGUAGE
    return lang


def get_translations(lang):
    return TRANSLATIONS.get(lang, TRANSLATIONS[DEFAULT_LANGUAGE])
