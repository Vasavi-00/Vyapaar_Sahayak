from datetime import date

from django.core.management.base import BaseCommand

from government_services.models import (
    DocumentRequirement,
    GovernmentService,
    ServiceSource,
)

VERIFIED_DATE = date(2026, 12, 1)

SEED_DATA = [
    {
        "slug": "udyam-registration",
        "name": "Udyam Registration",
        "name_hi": "उद्यम पंजीकरण (MSME)",
        "name_te": "ఉద్యమ్ రిజిస్ట్రేషన్ (MSME)",
        "category": "registration",
        "short_description": (
            "Official MSME registration for Micro, Small, and Medium Enterprises in India "
            "to access government schemes, priority lending, and procurement benefits."
        ),
        "short_description_hi": (
            "भारत में सूक्ष्म, लघु और मध्यम उद्यमों के लिए आधिकारिक MSME पंजीकरण, "
            "जिससे सरकारी योजनाओं और प्राथमिकता ऋण का लाभ मिल सके।"
        ),
        "short_description_te": (
            "ప్రభుత్వ పథకాలు, ప్రాధాన్యత రుణాల కోసం భారతదేశంలోని సూక్ష్మ, చిన్న, మధ్యతరహా "
            "పరిశ్రమలకు అధికారిక MSME రిజిస్ట్రేషన్."
        ),
        "detailed_description": (
            "Udyam Registration is a paperless, self-declaration online registration provided "
            "by the Ministry of Micro, Small and Medium Enterprises. Classification into Micro, "
            "Small, or Medium is based on composite investment in plant and machinery/equipment "
            "and annual turnover criteria notified by the Government of India."
        ),
        "applicable_categories": ["manufacturing", "trading", "services", "retail", "food"],
        "eligibility_summary": (
            "Enterprises engaged in manufacturing, services, or eligible retail/wholesale trading "
            "falling within current Ministry of MSME investment and turnover limits. Verify the "
            "latest notified MSME thresholds on the official Udyam portal before applying."
        ),
        "required_information": [
            "Enterprise name and legal entity type (Proprietorship, Partnership, LLP, Pvt Ltd, etc.)",
            "Principal business activity and NIC code(s)",
            "Official address and state/district details",
            "Date of incorporation / commencement of business",
            "Investment in plant & machinery / equipment (as per latest ITR/self-declaration)",
            "Annual turnover and employee count",
            "Bank account details (entered only on the official portal)",
        ],
        "step_by_step_guide": [
            {
                "step": 1,
                "title": "Visit the official Udyam portal",
                "description": "Open https://udyamregistration.gov.in/ and confirm the .gov.in domain before entering any details.",
            },
            {
                "step": 2,
                "title": "Choose registration category",
                "description": "Select 'For New Entrepreneurs who are not Registered yet as MSME' (or migrate an earlier EM-II/UAM if applicable).",
            },
            {
                "step": 3,
                "title": "Complete identity verification on the portal",
                "description": "Enter proprietor/authorized signatory identity details ONLY on the official Udyam portal — never share them in Vyapaar Sahayak chat.",
            },
            {
                "step": 4,
                "title": "Enter business, NIC, investment & turnover details",
                "description": "Provide accurate enterprise address, NIC activity codes, bank details, and investment/turnover figures.",
            },
            {
                "step": 5,
                "title": "Submit and save your Udyam Registration Number",
                "description": "After official submission, download and save the e-certificate for future applications and schemes.",
            },
        ],
        "fees_info": "Zero government fee on the official Udyam portal (beware of paid third-party lookalike websites).",
        "processing_info": "Self-declaration online process; certificate generation timeline should be checked on the official portal.",
        "official_portal_url": "https://udyamregistration.gov.in/",
        "availability_status": "available",
        "is_featured": True,
        "last_verified_date": VERIFIED_DATE,
        "verification_notes": "Official portal confirmed; verify latest MSME investment/turnover thresholds if revised by notification.",
        "sources": [
            {
                "title": "Official Udyam Registration Portal (Ministry of MSME)",
                "url": "https://udyamregistration.gov.in/",
                "source_type": "official_portal",
            },
            {
                "title": "India National Portal — MSME Services",
                "url": "https://www.india.gov.in/",
                "source_type": "guideline",
            },
        ],
        "documents": [
            {
                "name": "PAN details of enterprise / proprietor",
                "name_hi": "व्यवसाय / प्रोपराइटर का पैन विवरण",
                "name_te": "వ్యాపారం / యజమాని PAN వివరాలు",
                "reason": "Used by the official portal to link ITR/turnover information where applicable.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "Entered directly on official portal",
                "instructions": "Do NOT upload or paste PAN numbers into Vyapaar Sahayak chat.",
                "is_sensitive": True,
                "display_order": 1,
            },
            {
                "name": "Aadhaar verification (proprietor / authorized signatory)",
                "name_hi": "आधार सत्यापन (केवल आधिकारिक पोर्टल पर)",
                "name_te": "ఆధార్ ధృవీకరణ (అధికారిక పోర్టల్‌లో మాత్రమే)",
                "reason": "Required by the Ministry of MSME portal for identity verification.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "OTP verification on official portal only",
                "instructions": "Never share Aadhaar numbers or OTPs in this app or with unknown intermediaries.",
                "is_sensitive": True,
                "display_order": 2,
            },
            {
                "name": "GSTIN (if GST-registered)",
                "name_hi": "GSTIN (यदि GST पंजीकृत है)",
                "name_te": "GSTIN (GST నమోదైతే)",
                "reason": "Linked automatically if your enterprise is already required to hold GST registration.",
                "requirement_type": "conditional",
                "condition_description": "Required only if GST registration is applicable to your business.",
                "accepted_formats": "Entered directly on official portal",
                "instructions": "Verify GST applicability before applying if unsure.",
                "is_sensitive": False,
                "display_order": 3,
            },
            {
                "name": "Bank account details (IFSC & account number)",
                "name_hi": "बैंक खाता विवरण",
                "name_te": "బ్యాంక్ ఖాతా వివరాలు",
                "reason": "Recorded in the official Udyam enterprise profile.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "Entered directly on official portal",
                "instructions": "Never share bank credentials or OTPs in chat.",
                "is_sensitive": True,
                "display_order": 4,
            },
        ],
    },
    {
        "slug": "gst-registration",
        "name": "GST Registration",
        "name_hi": "GST पंजीकरण",
        "name_te": "GST రిజిస్ట్రేషన్",
        "category": "tax",
        "short_description": (
            "Goods and Services Tax registration required for businesses exceeding notified "
            "turnover thresholds or falling under compulsory registration scenarios."
        ),
        "short_description_hi": (
            "अधिसूचित टर्नओवर सीमा से अधिक वाले या अनिवार्य पंजीकरण श्रेणियों में आने वाले व्यवसायों के लिए GST पंजीकरण।"
        ),
        "short_description_te": (
            "నిర్దేశిత టర్నోవర్ పరిమితిని దాటిన లేదా తప్పనిసరి రిజిస్ట్రేషన్ వర్గాల వ్యాపారాలకు GST రిజిస్ట్రేషన్."
        ),
        "detailed_description": (
            "GST Registration provides a unique Goods and Services Tax Identification Number (GSTIN). "
            "Applicability depends on aggregate annual turnover, whether you operate in a special "
            "category state, whether supplies are goods or services, interstate taxable supplies, "
            "and e-commerce operations."
        ),
        "applicable_categories": ["manufacturing", "trading", "services", "retail", "food"],
        "eligibility_summary": (
            "Generally triggered when aggregate turnover crosses state-specific thresholds or in "
            "compulsory scenarios (such as certain interstate taxable supplies or e-commerce selling). "
            "Exceptions apply — verify current CBIC notifications and consult a qualified professional."
        ),
        "required_information": [
            "Legal name of business, trade name, and constitution type",
            "State and district of principal place of business",
            "Nature of business (goods, services, or both) and HSN/SAC codes",
            "Aggregate turnover estimate and date of liability",
            "Whether making interstate taxable supplies or selling via e-commerce operators",
            "Details of promoters/partners/directors and authorized signatory",
        ],
        "step_by_step_guide": [
            {
                "step": 1,
                "title": "Confirm applicability on the official GST portal / rules",
                "description": "Review turnover thresholds for your state and check compulsory registration rules (e.g., interstate/e-commerce).",
            },
            {
                "step": 2,
                "title": "Open https://www.gst.gov.in/",
                "description": "Navigate to Services → Registration → New Registration to generate a Temporary Reference Number (TRN).",
            },
            {
                "step": 3,
                "title": "Complete Part B of Form GST REG-01",
                "description": "Fill business details, promoters, authorized signatory, and principal place of business on the official portal.",
            },
            {
                "step": 4,
                "title": "Upload supporting documents & submit",
                "description": "Attach address proof, constitution documents, and bank proof as specified on the portal, then complete portal verification (DSC/EVC).",
            },
            {
                "step": 5,
                "title": "Track Application Reference Number (ARN)",
                "description": "Keep your ARN safe to track queries or approval status directly on gst.gov.in.",
            },
        ],
        "fees_info": "No government fee to apply on the official GST portal (professional/CA fees, if hired, are separate).",
        "processing_info": "Varies depending on verification/queries; track live status using your ARN on gst.gov.in.",
        "official_portal_url": "https://www.gst.gov.in/",
        "availability_status": "available",
        "is_featured": True,
        "last_verified_date": VERIFIED_DATE,
        "verification_notes": "Verify current state-wise threshold exemptions and e-commerce notifications on gst.gov.in.",
        "sources": [
            {
                "title": "Official GST Portal (Government of India)",
                "url": "https://www.gst.gov.in/",
                "source_type": "official_portal",
            },
        ],
        "documents": [
            {
                "name": "PAN of business / applicant",
                "name_hi": "व्यवसाय / आवेदक का पैन",
                "name_te": "వ్యాపారం / దరఖాస్తుదారుడి PAN",
                "reason": "Mandatory tax identifier linked to GSTIN.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "Entered directly on GST portal",
                "instructions": "Never share PAN in AI chat.",
                "is_sensitive": True,
                "display_order": 1,
            },
            {
                "name": "Proof of principal place of business",
                "name_hi": "मुख्य व्यवसाय स्थल का प्रमाण",
                "name_te": "ప్రధాన వ్యాపార స్థల రుజువు",
                "reason": "Confirms where business operations are registered (e.g., electricity bill, rent agreement with NOC, property tax receipt).",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / JPEG (check portal size limits)",
                "instructions": "Ensure name and address match the application.",
                "is_sensitive": False,
                "display_order": 2,
            },
            {
                "name": "Business constitution proof",
                "name_hi": "व्यवसाय गठन प्रमाण (पार्टनरशिप डीड / COI)",
                "name_te": "వ్యాపార సంస్థ రుజువు",
                "reason": "Verifies legal structure for partnerships, LLPs, and companies.",
                "requirement_type": "conditional",
                "condition_description": "Required for Partnerships, LLPs, Companies, Societies, and Trusts.",
                "accepted_formats": "PDF (check portal size limits)",
                "instructions": "Not required for sole proprietorships.",
                "is_sensitive": False,
                "display_order": 3,
            },
            {
                "name": "Bank account proof",
                "name_hi": "बैंक खाता प्रमाण (कैंसिल्ड चेक / स्टेटमेंट)",
                "name_te": "బ్యాంక్ ఖాతా రుజువు",
                "reason": "Verifies bank account details associated with the business.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / JPEG",
                "instructions": "Verify exact current timing and format requirements on gst.gov.in.",
                "is_sensitive": True,
                "display_order": 4,
            },
            {
                "name": "Letter of Authorization / Board Resolution",
                "name_hi": "प्राधिकरण पत्र / बोर्ड प्रस्ताव",
                "name_te": "అధికార పత్రం / బోర్డు తీర్మానం",
                "reason": "Confirms authority of the person signing GST filings.",
                "requirement_type": "conditional",
                "condition_description": "Required when appointing an authorized signatory other than proprietor.",
                "accepted_formats": "PDF",
                "instructions": "Signed by partners/directors as applicable.",
                "is_sensitive": False,
                "display_order": 5,
            },
        ],
    },
    {
        "slug": "fssai-registration",
        "name": "FSSAI Registration & Licensing",
        "name_hi": "FSSAI पंजीकरण और लाइसेंस",
        "name_te": "FSSAI రిజిస్ట్రేషన్ & లైసెన్సింగ్",
        "category": "licensing",
        "short_description": (
            "Mandatory food safety registration or license for Food Business Operators (FBOs) "
            "in manufacturing, catering, restaurants, retail, storage, and distribution."
        ),
        "short_description_hi": (
            "खाद्य निर्माण, कैटरिंग, रेस्टोरेंट, रिटेल और वितरण से जुड़े व्यवसायों के लिए FSSAI पंजीकरण या लाइसेंस।"
        ),
        "short_description_te": (
            "ఆహార తయారీ, క్యాటరింగ్, రెస్టారెంట్లు, రిటైల్, పంపిణీ వ్యాపారాలకు FSSAI రిజిస్ట్రేషన్ లేదా లైసెన్స్."
        ),
        "detailed_description": (
            "The Food Safety and Standards Authority of India (FSSAI) governs food safety compliance "
            "across India through Basic Registration, State License, and Central License categories "
            "depending on food business activity, capacity, turnover, and multi-state presence."
        ),
        "applicable_categories": ["food", "manufacturing", "retail"],
        "eligibility_summary": (
            "Applies to most Food Business Operators (FBOs). Basic Registration, State License, "
            "or Central License is determined by business category, production capacity, and turnover. "
            "Verify exact classification in the official FoSCoS portal eligibility checker."
        ),
        "required_information": [
            "Kind of business (e.g., petty retailer, restaurant, catering, manufacturing, storage)",
            "Food product categories to be handled",
            "Annual turnover estimate and production/storage capacity (if applicable)",
            "Single-state vs multi-state operation",
            "Premises address and layout (for licensed units)",
        ],
        "step_by_step_guide": [
            {
                "step": 1,
                "title": "Check license type on FoSCoS",
                "description": "Visit https://foscos.fssai.gov.in/ and use the official eligibility guidance to choose Basic Registration, State License, or Central License.",
            },
            {
                "step": 2,
                "title": "Prepare food-safety documents",
                "description": "Gather premises proof, food category list, and conditional documents (such as layout plan or water testing report for manufacturing).",
            },
            {
                "step": 3,
                "title": "Submit Form A (Registration) or Form B (License) on FoSCoS",
                "description": "Complete application details and pay the applicable government fee directly on the official portal.",
            },
            {
                "step": 4,
                "title": "Respond to inspections or queries",
                "description": "Track application status on FoSCoS and respond to any food safety officer clarification or inspection requests.",
            },
        ],
        "fees_info": "Varies by registration/license type (Basic, State, Central) and validity period — verify current fee on foscos.fssai.gov.in.",
        "processing_info": "Varies by category and inspection requirements; track on the official FoSCoS portal.",
        "official_portal_url": "https://www.fssai.gov.in/",
        "availability_status": "available",
        "is_featured": True,
        "last_verified_date": VERIFIED_DATE,
        "verification_notes": "Official FSSAI & FoSCoS portals confirmed; verify category-specific documentation on FoSCoS.",
        "sources": [
            {
                "title": "Official FSSAI Portal",
                "url": "https://www.fssai.gov.in/",
                "source_type": "official_portal",
            },
            {
                "title": "FoSCoS — Food Safety Compliance System",
                "url": "https://foscos.fssai.gov.in/",
                "source_type": "official_portal",
            },
        ],
        "documents": [
            {
                "name": "Photo ID and passport-size photograph of applicant",
                "name_hi": "आवेदक का फोटो पहचान पत्र और फोटो",
                "name_te": "దరఖాస్తుదారుడి ఫోటో గుర్తింపు కార్డు & ఫోటో",
                "reason": "Identifies the Food Business Operator responsible for compliance.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / JPG",
                "instructions": "Upload only on the official FoSCoS portal — not in AI chat.",
                "is_sensitive": True,
                "display_order": 1,
            },
            {
                "name": "Proof of possession of business premises",
                "name_hi": "व्यावसायिक परिसर का प्रमाण",
                "name_te": "వ్యాపార స్థల రుజువు",
                "reason": "Verifies the food handling/retail/manufacturing location.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / JPG",
                "instructions": "Examples include rent agreement, utility bill, or sale deed.",
                "is_sensitive": False,
                "display_order": 2,
            },
            {
                "name": "List of food products / categories",
                "name_hi": "खाद्य उत्पादों की सूची",
                "name_te": "ఆహార ఉత్పత్తుల జాబితా",
                "reason": "Determines exact regulatory category and safety standards.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / Portal selection",
                "instructions": "Match items carefully to FoSCoS categories.",
                "is_sensitive": False,
                "display_order": 3,
            },
            {
                "name": "Layout plan & machinery/equipment list",
                "name_hi": "लेआउट प्लान और मशीनरी सूची",
                "name_te": "లేఅవుట్ ప్లాన్ & యంత్రాల జాబితా",
                "reason": "Checks hygiene layout and installed processing capacity.",
                "requirement_type": "conditional",
                "condition_description": "Required for State/Central manufacturing and processing licenses.",
                "accepted_formats": "PDF",
                "instructions": "Verify current FoSCoS checklist for your food category.",
                "is_sensitive": False,
                "display_order": 4,
            },
            {
                "name": "Water testing report (from recognized lab)",
                "name_hi": "जल परीक्षण रिपोर्ट",
                "name_te": "నీటి పరీక్ష నివేదిక",
                "reason": "Confirms potability of water used as an ingredient or in processing.",
                "requirement_type": "conditional",
                "condition_description": "Required for food manufacturing/processing units using water.",
                "accepted_formats": "PDF",
                "instructions": "Obtain from an accredited lab as required by FoSCoS.",
                "is_sensitive": False,
                "display_order": 5,
            },
        ],
    },
    {
        "slug": "shops-and-establishments",
        "name": "Shops and Establishments Registration",
        "name_hi": "दुकान और स्थापना पंजीकरण",
        "name_te": "షాప్స్ అండ్ ఎస్టాబ్లిష్‌మెంట్స్ రిజిస్ట్రేషన్",
        "category": "labor",
        "short_description": (
            "State-specific registration regulating working conditions, hours, holidays, "
            "and employee welfare for shops, offices, and commercial establishments."
        ),
        "short_description_hi": (
            "दुकानों, कार्यालयों और वाणिज्यिक प्रतिष्ठानों के लिए राज्य-विशिष्ट पंजीकरण।"
        ),
        "short_description_te": (
            "దుకాణాలు, కార్యాలయాలు, వాణిజ్య సంస్థలకు రాష్ట్ర స్థాయి రిజిస్ట్రేషన్."
        ),
        "detailed_description": (
            "Every Indian state and union territory administers its own Shops and Establishments Act "
            "through its Labour Department portal. Rules, deadlines after commencing business, fees, "
            "and renewal cycles vary by state and employee count."
        ),
        "applicable_categories": ["retail", "services", "trading", "food", "other"],
        "eligibility_summary": (
            "Generally applicable to commercial premises, retail shops, offices, eateries, and "
            "service establishments. Exact applicability, exemptions (e.g., for small headcount), "
            "and filing deadlines depend entirely on your State's Act."
        ),
        "required_information": [
            "State and district of establishment",
            "Name of shop/establishment and nature of business",
            "Name of employer/manager and address",
            "Date of commencement of business",
            "Number of employees (male/female breakdown where required)",
        ],
        "step_by_step_guide": [
            {
                "step": 1,
                "title": "Locate your State Labour Department portal",
                "description": "Use https://www.india.gov.in/ to verify the official State Labour Department portal for your state (avoid unofficial agents).",
            },
            {
                "step": 2,
                "title": "Check state-specific filing timelines & exemptions",
                "description": "Confirm how many days after opening you must register and whether employee-count slabs apply.",
            },
            {
                "step": 3,
                "title": "Complete application & upload premises/employer documents",
                "description": "Submit business details, employee counts, and supporting proofs on your state portal.",
            },
            {
                "step": 4,
                "title": "Download registration certificate",
                "description": "Save and display the certificate at your premises as required by state rules.",
            },
        ],
        "fees_info": "Varies by state and number of employees — verify directly on your State Labour Department portal.",
        "processing_info": "Varies by state portal and local labour officer verification.",
        "official_portal_url": "https://www.india.gov.in/",
        "availability_status": "available",
        "is_featured": True,
        "last_verified_date": VERIFIED_DATE,
        "verification_notes": "State-specific rules differ widely; always check the official portal for your state.",
        "sources": [
            {
                "title": "India National Portal (State Services Directory)",
                "url": "https://www.india.gov.in/",
                "source_type": "official_portal",
            },
        ],
        "documents": [
            {
                "name": "Address proof of commercial premises",
                "name_hi": "व्यावसायिक परिसर का पता प्रमाण",
                "name_te": "వ్యాపార స్థల చిరునామా రుజువు",
                "reason": "Confirms shop/office location within the state jurisdiction.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / JPG",
                "instructions": "Commonly rent agreement/NOC, electricity bill, or ownership proof.",
                "is_sensitive": False,
                "display_order": 1,
            },
            {
                "name": "Employer identity proof & photograph",
                "name_hi": "नियोक्ता का पहचान प्रमाण और फोटो",
                "name_te": "యజమాని గుర్తింపు రుజువు & ఫోటో",
                "reason": "Identifies the responsible employer/manager.",
                "requirement_type": "mandatory",
                "condition_description": "",
                "accepted_formats": "PDF / JPG",
                "instructions": "Submit only on your State Labour Department portal.",
                "is_sensitive": True,
                "display_order": 2,
            },
            {
                "name": "Employee details register",
                "name_hi": "कर्मचारी विवरण सूची",
                "name_te": "ఉద్యోగుల వివరాల జాబితా",
                "reason": "Required by many states to determine fee slab and labor compliance.",
                "requirement_type": "conditional",
                "condition_description": "Required when employing staff.",
                "accepted_formats": "Portal form / PDF",
                "instructions": "Check your state's format requirements.",
                "is_sensitive": False,
                "display_order": 3,
            },
        ],
    },
    # Future roadmap services (marked coming_soon — no unverified legal rules)
    {
        "slug": "trade-license",
        "name": "Trade License",
        "name_hi": "ट्रेड लाइसेंस",
        "name_te": "ట్రేడ్ లైసెన్స్",
        "category": "licensing",
        "short_description": "Municipal/local body permission to operate specific trades or commercial activities.",
        "official_portal_url": "https://www.india.gov.in/",
        "availability_status": "coming_soon",
        "is_featured": False,
    },
    {
        "slug": "professional-tax",
        "name": "Professional Tax Registration",
        "name_hi": "पेशेवर कर पंजीकरण",
        "name_te": "ప్రొఫెషనల్ ట్యాక్స్ రిజిస్ట్రేషన్",
        "category": "tax",
        "short_description": "State-level tax registration applicable to businesses and employers in notified states.",
        "official_portal_url": "https://www.india.gov.in/",
        "availability_status": "coming_soon",
        "is_featured": False,
    },
    {
        "slug": "import-export-code",
        "name": "Import Export Code (IEC)",
        "name_hi": "आयात निर्यात कोड (IEC)",
        "name_te": "దిగుమతి ఎగుమతి కోడ్ (IEC)",
        "category": "registration",
        "short_description": "DGFT registration required for businesses importing or exporting goods/services.",
        "official_portal_url": "https://www.dgft.gov.in/",
        "availability_status": "coming_soon",
        "is_featured": False,
    },
    {
        "slug": "startup-india",
        "name": "Startup India (DPIIT Recognition)",
        "name_hi": "स्टार्टअप इंडिया मान्यता",
        "name_te": "స్టార్టప్ ఇండియా గుర్తింపు",
        "category": "scheme",
        "short_description": "Recognition for eligible innovative startups seeking DPIIT benefits and schemes.",
        "official_portal_url": "https://www.startupindia.gov.in/",
        "availability_status": "coming_soon",
        "is_featured": False,
    },
    {
        "slug": "epfo-registration",
        "name": "EPFO Registration",
        "name_hi": "EPFO पंजीकरण",
        "name_te": "EPFO రిజిస్ట్రేషన్",
        "category": "labor",
        "short_description": "Employees' Provident Fund registration applicable when employee thresholds are met.",
        "official_portal_url": "https://www.epfindia.gov.in/",
        "availability_status": "coming_soon",
        "is_featured": False,
    },
    {
        "slug": "esic-registration",
        "name": "ESIC Registration",
        "name_hi": "ESIC पंजीकरण",
        "name_te": "ESIC రిజిస్ట్రేషన్",
        "category": "labor",
        "short_description": "Employees' State Insurance registration for eligible establishments and workers.",
        "official_portal_url": "https://www.esic.gov.in/",
        "availability_status": "coming_soon",
        "is_featured": False,
    },
]


class Command(BaseCommand):
    help = "Seed official government services, sources, and document requirements idempotently."

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for entry in SEED_DATA:
            sources = entry.get("sources", [])
            documents = entry.get("documents", [])

            defaults = {
                "name": entry["name"],
                "name_hi": entry.get("name_hi", ""),
                "name_te": entry.get("name_te", ""),
                "category": entry["category"],
                "short_description": entry["short_description"],
                "short_description_hi": entry.get("short_description_hi", ""),
                "short_description_te": entry.get("short_description_te", ""),
                "detailed_description": entry.get("detailed_description", ""),
                "applicable_categories": entry.get("applicable_categories", []),
                "eligibility_summary": entry.get("eligibility_summary", ""),
                "required_information": entry.get("required_information", []),
                "step_by_step_guide": entry.get("step_by_step_guide", []),
                "fees_info": entry.get(
                    "fees_info", "Verify current official fee on the government portal."
                ),
                "processing_info": entry.get(
                    "processing_info", "Timelines vary; check official portal status updates."
                ),
                "official_portal_url": entry["official_portal_url"],
                "availability_status": entry["availability_status"],
                "is_featured": entry.get("is_featured", False),
                "last_verified_date": entry.get("last_verified_date"),
                "verification_notes": entry.get("verification_notes", ""),
            }

            service, created = GovernmentService.objects.update_or_create(
                slug=entry["slug"],
                defaults=defaults,
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

            # Sync sources cleanly if defined
            if sources:
                service.sources.all().delete()
                for src in sources:
                    ServiceSource.objects.create(
                        service=service,
                        title=src["title"],
                        url=src["url"],
                        source_type=src.get("source_type", "official_portal"),
                        last_verified_date=entry.get("last_verified_date"),
                        is_verified=True,
                    )

            # Sync document requirements cleanly if defined
            if documents:
                for doc in documents:
                    DocumentRequirement.objects.update_or_create(
                        service=service,
                        name=doc["name"],
                        defaults={
                            "name_hi": doc.get("name_hi", ""),
                            "name_te": doc.get("name_te", ""),
                            "reason": doc["reason"],
                            "requirement_type": doc.get("requirement_type", "mandatory"),
                            "condition_description": doc.get("condition_description", ""),
                            "accepted_formats": doc.get("accepted_formats", ""),
                            "instructions": doc.get("instructions", ""),
                            "is_sensitive": doc.get("is_sensitive", False),
                            "display_order": doc.get("display_order", 0),
                        },
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded government services successfully: {created_count} created, {updated_count} updated."
            )
        )
