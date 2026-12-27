"""Source of truth for the evaluation set; writes data/eval/questions.jsonl.

Each question has:
  gold_units   EUR-Lex provision ids that contain the answer (empty = unanswerable)
  key_facts    list of "any-of" groups; a good answer mentions one phrase from each
               group. The FIRST phrase of each group is copied verbatim from the
               legal text, and tests/test_questions.py checks that it really
               appears in one of the gold provisions.
  category     for per-category analysis
  split        "dev" (used for tuning) or "test" (only for final numbers)

The dev questions were written by hand and checked against the Official Journal text
(OJ L 2024/1689). Edit here, then run: python scripts/build_questions.py
"""

import json
from pathlib import Path

Q = []
SPLIT = "dev"


def q(category, question, gold, *facts, note=""):
    Q.append(
        {
            "id": f"q{len(Q) + 1:03d}",
            "category": category,
            "split": SPLIT,
            "question": question,
            "gold_units": gold,
            "key_facts": [list(f) if isinstance(f, tuple) else [f] for f in facts],
            "answerable": bool(gold),
            "note": note,
        }
    )


# --- Definitions (Article 3) -------------------------------------------------
q("definition", "How does the AI Act define an 'AI system'?", ["art_3"],
  "machine-based system", "varying levels of autonomy", ("infers", "inference"))
q("definition", "What is a 'deployer' under the AI Act?", ["art_3"],
  "under its authority", ("personal non-professional activity", "personal, non-professional"))
q("definition", "Who counts as a 'provider' of an AI system?", ["art_3"],
  ("develops an AI system", "develops"), ("under its own name or trademark", "own name or trademark"))
q("definition", "What is a deep fake according to the AI Act?", ["art_3"],
  "image, audio or video content", ("falsely appear", "authentic or truthful"))
q("definition", "What does 'substantial modification' of an AI system mean?", ["art_3"],
  "not foreseen or planned")
q("definition", "How is a general-purpose AI model defined?", ["art_3"],
  "significant generality", ("wide range of distinct tasks", "wide range of tasks"))
q("definition", "What does the regulation mean by 'AI literacy'?", ["art_3"],
  ("skills, knowledge and understanding", "skills", "knowledge"))
q("definition", "What is the AI Office?", ["art_3", "art_64"],
  ("Commission", "European Commission"), ("implementation, monitoring and supervision", "supervision"))

# --- Prohibited practices (Article 5) ----------------------------------------
q("prohibited", "Is social scoring with AI allowed under the AI Act?", ["art_5"],
  "social behaviour", ("detrimental or unfavourable treatment", "unfavourable treatment"))
q("prohibited", "Can employers use AI to recognise the emotions of their employees?", ["art_5"],
  ("emotions", "emotion"), "workplace", ("medical or safety reasons", "medical", "safety"))
q("prohibited", "Is it allowed to build a facial recognition database by scraping images from the internet?",
  ["art_5"], "untargeted scraping", ("CCTV footage", "CCTV"))
q("prohibited", "Under what conditions may the police use real-time remote biometric identification in public spaces?",
  ["art_5"], ("strictly necessary", "necessary"), ("abduction", "missing persons", "victims"), ("terrorist attack", "terrorist"))
q("prohibited", "Does the AI Act ban AI that predicts whether a person will commit a crime?", ["art_5"],
  ("profiling of a natural person", "profiling"), ("personality traits", "personality"))
q("prohibited", "Which manipulative AI techniques are prohibited?", ["art_5"],
  "subliminal techniques", "significant harm")
q("prohibited", "Is biometric categorisation that infers someone's political opinions or sexual orientation permitted?",
  ["art_5"], "political opinions", "sexual orientation")

# --- Scope (Article 2) --------------------------------------------------------
q("scope", "Does the AI Act apply to AI systems used only for military purposes?", ["art_2"],
  ("military, defence or national security", "military"))
q("scope", "Does the AI Act apply to AI developed solely for scientific research?", ["art_2"],
  ("sole purpose of scientific research and development", "scientific research"))
q("scope", "Are AI systems released under open-source licences exempt from the AI Act?", ["art_2"],
  ("free and open-source licences", "open-source", "open source"), ("high-risk", "high risk"))
q("scope", "Does the AI Act apply to someone using an AI chatbot privately for personal tasks?", ["art_2"],
  ("purely personal non-professional activity", "personal non-professional", "non-professional"))
q("scope", "Does the AI Act apply to providers established outside the EU?", ["art_2"],
  ("third country", "outside the Union", "outside the EU"), ("used in the Union", "in the Union"))

# --- High-risk classification (Article 6, 7, Annex III) ----------------------
q("high-risk", "When is an AI system considered high-risk?", ["art_6"],
  "safety component", "Annex III")
q("high-risk", "Can an AI system listed in Annex III escape the high-risk classification?", ["art_6"],
  ("significant risk of harm", "significant risk"), "profiling")
q("high-risk", "Are AI systems that decide on admission to universities high-risk?", ["anx_III"],
  "admission", ("educational and vocational training", "education"))
q("high-risk", "Is CV screening software used in recruitment high-risk?", ["anx_III"],
  ("recruitment or selection", "recruitment"), ("filter job applications", "job applications"))
q("high-risk", "Is AI credit scoring considered high-risk under the AI Act?", ["anx_III"],
  "creditworthiness", ("detecting financial fraud", "financial fraud", "fraud"))
q("high-risk", "Which areas does Annex III list as high-risk?", ["anx_III"],
  "Biometrics", "Critical infrastructure", ("Migration, asylum and border control management", "migration"),
  ("Law enforcement", "law enforcement"))
q("high-risk", "Can the Commission add new high-risk use cases to the list in Annex III?", ["art_7"],
  "delegated acts", ("amend Annex III", "Annex III"))

# --- Requirements for high-risk AI (Articles 9-15) ---------------------------
q("requirements", "What must a risk management system for high-risk AI look like?", ["art_9"],
  ("continuous iterative process", "iterative"), ("entire lifecycle", "lifecycle"))
q("requirements", "What quality requirements apply to the training data of high-risk AI systems?", ["art_10"],
  ("sufficiently representative", "representative"), ("free of errors", "errors"), "complete")
q("requirements", "Can providers process sensitive personal data to detect bias in high-risk AI systems?", ["art_10"],
  ("special categories of personal data", "special categories"), ("bias detection and correction", "bias"))
q("multi-hop", "Which article requires technical documentation for high-risk AI systems, and where is its content listed?",
  ["art_11", "anx_IV"], "Annex IV", ("general description of the AI system", "general description"))
q("requirements", "What logging capabilities must high-risk AI systems have?", ["art_12"],
  ("automatic recording of events", "automatic recording", "automatically record"), "logs")
q("requirements", "What information must the instructions for use of a high-risk AI system contain?", ["art_13"],
  "intended purpose", ("level of accuracy", "accuracy"))
q("requirements", "What does human oversight of high-risk AI systems require?", ["art_14"],
  ("automation bias", "over-relying"), ("‘stop’ button", "stop button", "stop"))
q("requirements", "For remote biometric identification, how many people must verify a match before acting on it?",
  ["art_14"], ("at least two natural persons", "two natural persons", "two persons", "two people"))
q("requirements", "What does the AI Act require regarding accuracy, robustness and cybersecurity?", ["art_15"],
  ("appropriate level of accuracy, robustness, and cybersecurity", "accuracy", "robustness"),
  ("data poisoning", "poisoning", "adversarial"))

# --- Obligations of providers, deployers and others ---------------------------
q("obligations", "How long must providers keep the technical documentation of a high-risk AI system?", ["art_18"],
  ("10 years", "ten years"))
q("obligations", "How long must deployers keep the logs generated by a high-risk AI system?", ["art_26"],
  ("at least six months", "six months", "6 months"))
q("obligations", "What are the main obligations of deployers of high-risk AI systems?", ["art_26"],
  "instructions for use", "human oversight")
q("obligations", "Who has to carry out a fundamental rights impact assessment?", ["art_27"],
  ("bodies governed by public law", "public law", "public bodies"),
  ("private entities providing public services", "public services"))
q("obligations", "What must a provider's quality management system include?", ["art_17"],
  ("strategy for regulatory compliance", "regulatory compliance"))
q("obligations", "When does a distributor, importer or deployer become the provider of a high-risk AI system?",
  ["art_25"], ("name or trademark", "trademark"), "substantial modification")
q("obligations", "What does a provider based outside the EU need before offering a high-risk AI system in the Union?",
  ["art_22"], "authorised representative")
q("obligations", "What must importers verify before placing a high-risk AI system on the market?", ["art_23"],
  "conformity assessment", "CE marking")
q("obligations", "Which conformity assessment procedures exist for high-risk AI systems?", ["art_43"],
  "internal control", ("Annex VI", "Annex VII", "quality management system"))
q("obligations", "How must the CE marking be affixed to high-risk AI systems?", ["art_48"],
  ("visibly, legibly and indelibly", "visibly", "legibly"))
q("obligations", "Where must high-risk AI systems be registered?", ["art_49", "art_71"],
  "EU database")
q("multi-hop", "What information goes into the EU declaration of conformity?", ["art_47", "anx_V"],
  "Annex V")
q("obligations", "Do providers and deployers have to make sure their staff understand AI?", ["art_4"],
  "AI literacy")

# --- Transparency (Article 50) ------------------------------------------------
q("transparency", "Do chatbots have to tell users that they are talking to an AI?", ["art_50"],
  ("interacting with an AI system", "interacting with an AI"))
q("transparency", "Must AI-generated images and text be marked as AI-generated?", ["art_50"],
  ("machine-readable format", "machine-readable"), ("detectable as artificially generated or manipulated", "artificially generated"))
q("transparency", "What must someone who publishes a deep fake disclose?", ["art_50"],
  ("artificially generated or manipulated", "artificially generated"))

# --- General-purpose AI models (Articles 51-56) -------------------------------
q("gpai", "When is a general-purpose AI model presumed to have systemic risk?", ["art_51"],
  ("10^25", "10 25", "10²⁵", "10e25", "1e25"), ("floating point operations", "FLOP"))
q("gpai", "What obligations do providers of general-purpose AI models have?", ["art_53"],
  "technical documentation", "copyright", ("sufficiently detailed summary", "summary"))
q("gpai", "Which extra obligations apply to general-purpose AI models with systemic risk?", ["art_55"],
  "adversarial testing", "serious incidents", ("cybersecurity protection", "cybersecurity"))
q("gpai", "How quickly must a provider notify the Commission once its general-purpose AI model meets the systemic-risk threshold?",
  ["art_52"], ("two weeks", "2 weeks"))
q("gpai", "By when should the codes of practice for general-purpose AI models be ready?", ["art_56"],
  "2 May 2025")

# --- Governance and innovation ------------------------------------------------
q("governance", "Who sits on the European Artificial Intelligence Board?", ["art_65"],
  ("one representative per Member State", "Member State"))
q("governance", "Do Member States have to set up AI regulatory sandboxes, and by when?", ["art_57"],
  ("at least one AI regulatory sandbox", "sandbox"), "2 August 2026")
q("governance", "Can high-risk AI systems be tested in real-world conditions outside a sandbox?", ["art_60"],
  ("real-world testing plan", "testing plan"), ("market surveillance authority", "market surveillance"))

# --- Enforcement and remedies ------------------------------------------------
q("enforcement", "What are the maximum fines for using a prohibited AI practice?", ["art_99"],
  ("35 000 000", "35 million", "35,000,000", "35000000"), ("7 %", "7%", "seven per cent", "7 percent"))
q("enforcement", "What fine applies for supplying misleading information to authorities?", ["art_99"],
  ("7 500 000", "7.5 million", "7,500,000", "7500000"), ("1 %", "1%", "one per cent"))
q("enforcement", "How much can the Commission fine providers of general-purpose AI models?", ["art_101"],
  ("15 000 000", "15 million", "15,000,000", "15000000"), ("3 %", "3%", "three per cent"))
q("enforcement", "Within what deadline must a serious incident caused by a high-risk AI system be reported?", ["art_73"],
  "15 days", ("two days", "2 days"), ("10 days", "ten days"))
q("enforcement", "Do people have a right to an explanation of decisions made with high-risk AI?", ["art_86"],
  ("clear and meaningful explanations", "explanation"))
q("enforcement", "Can anyone file a complaint about an infringement of the AI Act?", ["art_85"],
  ("market surveillance authority", "market surveillance"))
q("enforcement", "What must providers do to monitor their high-risk AI systems after release?", ["art_72"],
  ("post-market monitoring system", "post-market monitoring"))

# --- Timeline (Article 113, as originally published) -------------------------
q("timeline", "From when does the AI Act generally apply?", ["art_113"], "2 August 2026",
  note="Original 2024 text. Later amendments may change dates; see README.")
q("timeline", "From when do the prohibitions on AI practices apply?", ["art_113"], "2 February 2025",
  note="Chapters I and II.")
q("timeline", "When do the rules on general-purpose AI models start to apply?", ["art_113"], "2 August 2025")

# --- Recitals (the legislator's reasoning) ------------------------------------
q("recital", "Why does the AI Act's definition of an AI system exclude simple rule-based software?", ["rct_12"],
  ("simpler traditional software systems", "traditional software"),
  ("rules defined solely by natural persons", "rules defined"))

# --- Unanswerable: the system should say it cannot find an answer ------------
q("unanswerable", "What corporate income tax rate does the AI Act set for AI companies?", [])
q("unanswerable", "Which company received the first fine under the AI Act?", [])
q("unanswerable", "How many parameters does GPT-5 have according to the AI Act?", [])
q("unanswerable", "What monthly price may companies charge consumers for AI chatbot subscriptions?", [])
q("unanswerable", "What is the minimum salary for AI engineers under the AI Act?", [])

# =============================================================================
# TEST SPLIT. The questions above are the dev set: pipelines were tuned on them.
# The ones below were added later and must not be used for tuning. They were
# drafted with an AI assistant from the legal text; the first phrase of every
# key fact is checked automatically, but the questions need a human review.
# =============================================================================
SPLIT = "test"

# --- Definitions (Article 3) -------------------------------------------------
q("definition", "Who is an 'importer' of an AI system?", ["art_3"], "located or established in the Union", ("third country", "outside the EU"))
q("definition", "What is meant by a 'distributor' of AI systems?", ["art_3"], "in the supply chain")
q("definition", "What does 'placing on the market' mean?", ["art_3"], "first making available")
q("definition", "What does 'putting into service' mean?", ["art_3"], "for first use")
q("definition", "What is the 'intended purpose' of an AI system?", ["art_3"], ("use for which an AI system is intended by the provider", "intended by the provider"))
q("definition", "What counts as reasonably foreseeable misuse?", ["art_3"], "not in accordance with its intended purpose")
q("definition", "What is training data?", ["art_3"], ("fitting its learnable parameters", "learnable parameters"))
q("definition", "What is the difference between validation data and testing data?", ["art_3"], ("underfitting or overfitting", "overfitting"), ("independent evaluation", "independent"))
q("definition", "What is biometric data?", ["art_3"], ("physical, physiological or behavioural characteristics", "behavioural characteristics"))
q("definition", "What is an emotion recognition system?", ["art_3"], ("identifying or inferring emotions or intentions", "inferring emotions"))
q("definition", "What makes biometric identification 'remote'?", ["art_3"], ("without their active involvement", "active involvement"), ("at a distance", "distance"))
q("definition", "What counts as a serious incident?", ["art_3"], ("death of a person", "death"), "critical infrastructure")
q("definition", "What is a 'widespread infringement'?", ["art_3"], ("at least two Member States", "two Member States"))
q("definition", "What does 'systemic risk' mean?", ["art_3"], ("high-impact capabilities", "high impact capabilities"), "public health")
q("definition", "What is a 'downstream provider'?", ["art_3"], "integrates an AI model")
q("definition", "What is a safety component?", ["art_3"], "safety function")
q("definition", "What is CE marking?", ["art_3"], ("in conformity with the requirements", "conformity"))
q("definition", "What is an AI regulatory sandbox?", ["art_3"], "controlled framework")
q("definition", "What is informed consent in the context of real-world testing?", ["art_3"], ("freely given, specific, unambiguous and voluntary", "voluntary"))
q("definition", "What is a floating-point operation?", ["art_3"], "mathematical operation")

# --- Subject matter and scope ------------------------------------------------
q("scope", "What is the purpose of the AI Act?", ["art_1", "rct_1"], "internal market", ("human-centric and trustworthy", "trustworthy"))
q("scope", "Does the AI Act replace the GDPR?", ["art_2"], "personal data", ("2016/679", "GDPR"))
q("scope", "Can a Member State keep laws that protect workers better than the AI Act does?", ["art_2"], "more favourable to workers")
q("scope", "Does the AI Act cover testing of an AI product in the lab before it is sold?", ["art_2"], ("prior to their being placed on the market", "before"), ("real world conditions", "real-world"))
q("scope", "Are foreign police authorities that cooperate with the EU covered by the AI Act?", ["art_2"], ("international cooperation or agreements", "international cooperation"))

# --- Prohibited practices ----------------------------------------------------
q("prohibited", "Can an AI system take advantage of someone's age or disability to influence their behaviour?", ["art_5"], ("vulnerabilities", "vulnerability"), "disability")
q("prohibited", "Who has to approve the use of live facial recognition by the police?", ["art_5"], "judicial authority", ("independent administrative authority", "administrative authority"))
q("prohibited", "How soon must the police request authorisation if they used live facial recognition in an emergency?", ["art_5"], ("24 hours", "twenty-four hours"))
q("prohibited", "Can a decision against someone be based only on the output of a real-time face recognition system?", ["art_5"], "adverse legal effect", "solely")
q("prohibited", "For which crimes may the police use live facial recognition to find a suspect?", ["anx_II"], "terrorism", "trafficking in human beings")

# --- High-risk classification ------------------------------------------------
q("high-risk", "Does an AI system that only does a narrow procedural task count as high-risk?", ["art_6"], "narrow procedural task")
q("high-risk", "By when does the Commission have to publish guidelines with examples of high-risk and not high-risk systems?", ["art_6"], "2 February 2026")
q("high-risk", "What must a provider do if it believes its Annex III system is not high-risk?", ["art_6"], ("document its assessment", "document"), ("registration", "register"))
q("high-risk", "Are lie detectors used by the police high-risk?", ["anx_III"], ("polygraphs", "polygraph"))
q("high-risk", "Is AI that monitors students for cheating during exams high-risk?", ["anx_III"], "prohibited behaviour of students")
q("high-risk", "Is AI used to price life insurance high-risk?", ["anx_III"], ("life and health insurance", "life insurance"))
q("high-risk", "Is AI that prioritises emergency calls high-risk?", ["anx_III"], "emergency calls")
q("high-risk", "Is AI that helps judges research the law considered high-risk?", ["anx_III"], "judicial authority", ("interpreting facts and the law", "law"))
q("high-risk", "Is AI meant to influence how people vote high-risk?", ["anx_III"], ("influencing the outcome of an election or referendum", "election"))
q("high-risk", "Is AI that assesses asylum applications high-risk?", ["anx_III"], "asylum")
q("high-risk", "Is AI that runs water or electricity supply high-risk?", ["anx_III"], ("supply of water, gas, heating or electricity", "electricity"))
q("high-risk", "Which criteria does the Commission weigh before adding a use case to the high-risk list?", ["art_7"], "intended purpose of the AI system", ("imbalance of power", "vulnerable position"))
q("high-risk", "Can a use case be removed from the list of high-risk systems?", ["art_7"], ("removing high-risk AI systems", "removing"))
q("high-risk", "Which EU product safety laws are covered, for example for toys and lifts?", ["anx_I"], ("safety of toys", "toys"), "lifts")
q("high-risk", "Is the EU law on medical devices on the list of harmonisation legislation?", ["anx_I"], ("2017/745", "medical devices"))
q("high-risk", "Which aviation and vehicle laws are in the list of other harmonisation legislation?", ["anx_I"], "civil aviation", "motor vehicles")

# --- Requirements for high-risk AI -------------------------------------------
q("requirements", "If a product already falls under other EU safety law, must its AI documentation be done twice?", ["art_8"], ("avoid duplication", "duplication"), "choice of integrating")
q("requirements", "Must risk management consider the effect of an AI system on children?", ["art_9"], ("persons under the age of 18", "under the age of 18", "minors"))
q("requirements", "When must a high-risk AI system be tested?", ["art_9"], "prior to their being placed on the market", ("prior defined metrics", "metrics"))
q("requirements", "Do data sets have to reflect the place where a high-risk AI system will be used?", ["art_10"], ("geographical, contextual, behavioural or functional setting", "geographical"))
q("requirements", "What data governance practices are required for training, validation and testing data?", ["art_10"], "design choices", ("data collection processes", "data collection"), ("possible biases", "bias"))
q("requirements", "Can small companies provide technical documentation in a simpler form?", ["art_11"], ("simplified manner", "simplified"), ("simplified technical documentation form", "form"))
q("requirements", "What has to be logged for remote biometric identification systems?", ["art_12"], ("period of each use", "start date and time"), "reference database")
q("requirements", "In what format must instructions for use be provided?", ["art_13"], "digital format", ("concise, complete, correct and clear", "clear"))
q("requirements", "Must a human be able to override the output of a high-risk AI system?", ["art_14"], ("override or reverse", "override"))
q("requirements", "How must AI systems that keep learning after release deal with feedback loops?", ["art_15"], "feedback loops", ("mitigation measures", "mitigation"))
q("requirements", "Does training on local data give any legal benefit to a provider?", ["art_42"], "presumed to comply", ("geographical, behavioural, contextual or functional setting", "geographical"))
q("requirements", "Does a cybersecurity certificate help to show that an AI system is secure enough?", ["art_42"], ("cybersecurity scheme", "cybersecurity certificate"), "presumed to comply")
q("requirements", "What must technical documentation say about the data used for training?", ["anx_IV"], ("provenance", "origin"), ("labelling procedures", "labelling"))

# --- Obligations of operators ------------------------------------------------
q("obligations", "Where must a provider put its name and contact address?", ["art_16"], "packaging", ("accompanying documentation", "documentation"))
q("obligations", "Do high-risk AI systems have to be accessible to people with disabilities?", ["art_16"], "accessibility requirements")
q("obligations", "For how long must providers store automatically generated logs?", ["art_19"], ("at least six months", "six months", "6 months"))
q("obligations", "What must a provider do when it finds out that its product breaks the rules?", ["art_20"], "corrective actions", ("withdraw it", "withdraw"), ("recall it", "recall"))
q("obligations", "In which language must documents be given to an authority that asks for them?", ["art_21"], "official languages")
q("obligations", "What must a shop or reseller check before selling a high-risk AI system?", ["art_24"], "CE marking", ("EU declaration of conformity", "declaration of conformity"), "instructions for use")
q("obligations", "Who is responsible for storage and transport conditions of a high-risk AI system?", ["art_23", "art_24"], "storage or transport conditions")
q("obligations", "What can an authorised representative do if the provider breaks the rules?", ["art_22"], "terminate the mandate")
q("obligations", "Must suppliers of components sign an agreement with the provider of a high-risk AI system?", ["art_25"], "written agreement")
q("obligations", "Must employers tell workers before using a high-risk AI system at work?", ["art_26"], ("workers’ representatives", "workers' representatives"), "affected workers")
q("obligations", "Who should be in charge of human oversight on the deployer's side?", ["art_26"], ("competence, training and authority", "training"))
q("obligations", "Must people be told that a high-risk AI system is used to make decisions about them?", ["art_26"], ("inform the natural persons", "inform"))
q("obligations", "What has to be described in a fundamental rights impact assessment?", ["art_27"], "categories of natural persons", ("specific risks of harm", "risks of harm"))
q("obligations", "Who must be notified of the results of the fundamental rights impact assessment?", ["art_27"], "market surveillance authority")
q("obligations", "Can very small companies use a simpler quality management system?", ["art_63"], ("Microenterprises", "microenterprise"), ("simplified manner", "simplified"))
q("obligations", "Can companies voluntarily follow the high-risk rules for other AI systems?", ["art_95"], ("codes of conduct", "code of conduct"), "voluntary application")

# --- Notified bodies and conformity assessment -------------------------------
q("conformity", "Who supervises the organisations that assess high-risk AI systems?", ["art_28"], "notifying authority", "monitoring")
q("conformity", "What must an organisation submit to become a notified body?", ["art_29"], ("accreditation certificate", "accreditation"), ("description of the conformity assessment activities", "description"))
q("conformity", "How long do other countries have to object to a newly notified body?", ["art_30"], ("two weeks", "2 weeks"), ("two months", "2 months"))
q("conformity", "May a notified body give consultancy to the companies whose AI it assesses?", ["art_31"], ("consultancy services", "consultancy"), ("independence", "independent"))
q("conformity", "Can a notified body outsource part of an assessment?", ["art_33"], ("agreement of the provider", "agreement"), ("full responsibility", "responsibility"))
q("conformity", "Should notified bodies take into account that a company is small?", ["art_34"], ("size of the provider", "size"), "unnecessary burdens")
q("conformity", "Where can I find the list of notified bodies?", ["art_35"], "publicly available", ("identification number", "Commission"))
q("conformity", "What happens to certificates when a notified body shuts down?", ["art_36"], ("nine months", "9 months"), "another notified body")
q("conformity", "What can the Commission do if it doubts that a notified body is competent?", ["art_37"], "investigate", ("suspend, restrict or withdraw", "withdraw"))
q("conformity", "Can a testing organisation from outside the EU act as a notified body?", ["art_39"], ("third country", "outside the EU"), "agreement")
q("conformity", "What is the advantage of following harmonised standards?", ["art_40"], "presumed to be in conformity")
q("conformity", "What can the Commission do if no suitable harmonised standard exists?", ["art_41"], "common specifications")
q("conformity", "For how many years is a certificate valid?", ["art_44"], ("five years", "5 years"), ("four years", "4 years"))
q("conformity", "Can someone appeal against a decision of a notified body?", ["art_44"], ("appeal procedure", "appeal"))
q("conformity", "Can a high-risk AI system be used before its conformity assessment is finished in exceptional cases?", ["art_46"], "public security", ("limited period", "limited"))
q("conformity", "How long must the EU declaration of conformity be kept?", ["art_47"], ("10 years", "ten years"))
q("conformity", "Does a system that is changed substantially need a new conformity assessment?", ["art_43"], "new conformity assessment procedure")
q("conformity", "What does the provider check in the internal control procedure?", ["anx_VI"], "quality management system", "technical documentation")
q("conformity", "What must a provider's application for assessment of its quality management system include?", ["anx_VII"], ("name and address of the provider", "name and address"), ("written declaration", "declaration"))
q("conformity", "Can a notified body ask for access to the training data or the model itself?", ["anx_VII"], ("training, validation, and testing data sets", "data sets"), ("trained models", "model"))
q("conformity", "Does a notified body carry out regular audits after approving a quality management system?", ["anx_VII"], ("periodic audits", "audits"))
q("conformity", "What data has to be entered in the database when registering a high-risk AI system?", ["anx_VIII"], ("trade name", "name"), ("intended purpose", "purpose"))
q("conformity", "Is the registration of police and migration AI systems public?", ["art_49"], ("secure non-public section", "non-public"))

# --- Transparency (Article 50) -----------------------------------------------
q("transparency", "Do people have to be told when emotion recognition is used on them?", ["art_50"], "emotion recognition system", ("inform the natural persons", "inform"))
q("transparency", "Is an obviously satirical deep fake treated differently?", ["art_50"], ("satirical", "satire"), ("does not hamper the display or enjoyment of the work", "hamper"))
q("transparency", "Must AI-written news articles be labelled if an editor reviewed them?", ["art_50"], ("editorial responsibility", "editorial control"), ("human review", "human"))
q("transparency", "When at the latest must users be given the transparency information?", ["art_50"], ("first interaction or exposure", "first interaction"))

# --- General-purpose AI models -----------------------------------------------
q("gpai", "Can the Commission change the computing-power threshold for systemic risk?", ["art_51"], "delegated acts", ("amend the thresholds", "thresholds"))
q("gpai", "Can a provider argue that its model has no systemic risk although it passes the threshold?", ["art_52"], ("sufficiently substantiated arguments", "arguments"))
q("gpai", "Will there be a public list of models with systemic risk?", ["art_52"], ("list of general-purpose AI models with systemic risk", "list"))
q("gpai", "Do open-source general-purpose models have to provide technical documentation?", ["art_53"], ("free and open-source licence", "open-source"), "systemic risks")
q("gpai", "Must a model developer outside the EU appoint someone in the Union?", ["art_54"], "authorised representative", ("written mandate", "mandate"))
q("gpai", "Who must be informed about a serious incident with a systemic-risk model?", ["art_55"], "AI Office", "national competent authorities")
q("gpai", "What can happen if a code of practice is not ready in time?", ["art_56"], ("common rules", "implementing acts"))
q("gpai", "What must the technical documentation of a general-purpose AI model describe?", ["anx_XI"], "number of parameters", ("energy consumption", "energy"))
q("gpai", "Must providers of systemic-risk models document their red teaming?", ["anx_XI"], "red teaming", ("adversarial testing", "adversarial"))
q("gpai", "What information must model developers give to companies that build on their model?", ["anx_XII"], "acceptable use policies", ("modality", "input"))
q("gpai", "How many business users make a model presumed to have a high impact on the market?", ["anx_XIII"], ("10 000", "10,000", "10000"))

# --- Innovation and governance -----------------------------------------------
q("governance", "How quickly do applicants for a regulatory sandbox get an answer?", ["art_58"], ("three months", "3 months"))
q("governance", "Do start-ups pay to take part in a regulatory sandbox?", ["art_58"], ("free of charge", "free"))
q("governance", "Can a sandbox participant be fined if it follows the sandbox plan in good faith?", ["art_57"], ("no administrative fines", "no fines"), "good faith")
q("governance", "Are sandbox participants liable for damage they cause to others?", ["art_57"], "liable")
q("governance", "Can personal data collected for another purpose be reused in a sandbox?", ["art_59"], "substantial public interest", ("public safety and public health", "public health"))
q("governance", "How long may testing in real-world conditions last?", ["art_60"], ("six months", "6 months"))
q("governance", "Can a person leave a real-world AI test after agreeing to take part?", ["art_60", "art_61"], ("without any resulting detriment", "withdraw"))
q("governance", "What help do Member States have to offer SMEs?", ["art_62"], "priority access", ("awareness raising and training activities", "training"))
q("governance", "Do small companies pay lower conformity assessment fees?", ["art_62"], ("reducing those fees proportionately", "fees"))
q("governance", "How often does the advisory forum meet?", ["art_67"], ("twice a year", "two times a year"))
q("governance", "Which organisations are permanent members of the advisory forum?", ["art_67"], "ENISA", ("Fundamental Rights Agency", "CENELEC"))
q("governance", "Who picks the experts of the scientific panel and what must they be independent from?", ["art_68"], "selected by the Commission", ("independence from any provider", "independent"))
q("governance", "Do countries have to pay for help from the scientific panel?", ["art_69"], ("pay fees", "fees"))
q("governance", "Which authorities must every Member State set up?", ["art_70"], "notifying authority", "market surveillance authority")
q("governance", "What does the AI Board do?", ["art_66"], ("advise and assist the Commission", "advise"), ("recommendations and written opinions", "recommendations"))
q("governance", "Who runs the EU database of high-risk systems?", ["art_71"], ("Commission", "controller"))
q("governance", "Are trade secrets and source code handed to the authorities protected?", ["art_78"], ("source code", "trade secrets"), "confidentiality")

# --- Enforcement and remedies ------------------------------------------------
q("enforcement", "Which authority supervises AI used by banks?", ["art_74"], ("financial supervision", "financial"))
q("enforcement", "Can authorities get access to the source code of a high-risk AI system?", ["art_74"], "source code", ("reasoned request", "request"))
q("enforcement", "Who supervises the EU institutions when they use AI?", ["art_70", "art_74"], "European Data Protection Supervisor")
q("enforcement", "Who checks a chatbot when the same company made both the model and the app?", ["art_75"], "AI Office", ("same provider", "same company"))
q("enforcement", "Can an authority stop a real-world test of an AI system?", ["art_76"], ("suspend or terminate", "suspend"))
q("enforcement", "Can equality bodies demand documents about a high-risk AI system?", ["art_77"], ("request and access any documentation", "documentation"), "fundamental rights")
q("enforcement", "How many days does an operator have to fix a dangerous AI system?", ["art_79"], ("15 working days", "fifteen working days"))
q("enforcement", "What if a provider wrongly labelled its system as not high-risk to avoid the rules?", ["art_80"], "misclassified", ("fines", "fine"))
q("enforcement", "Who decides when one country disputes a ban imposed by another country?", ["art_81"], "Commission", ("six months", "6 months"))
q("enforcement", "Can a system that follows all the rules still be restricted because it is dangerous?", ["art_82"], "nevertheless presents a risk")
q("enforcement", "What happens if the CE marking is missing?", ["art_83"], "CE marking has not been affixed", ("put an end to the non-compliance", "non-compliance"))
q("enforcement", "Are whistleblowers who report AI Act violations protected?", ["art_87", "rct_172"], ("2019/1937", "whistleblowers"))
q("enforcement", "Who enforces the rules for general-purpose AI models?", ["art_88"], "exclusive powers", "AI Office")
q("enforcement", "Can a company that builds on a model complain about the model's provider?", ["art_89"], ("lodge a complaint", "complaint"))
q("enforcement", "Who can warn the AI Office about a dangerous model?", ["art_90"], "scientific panel", ("qualified alert", "alert"))
q("enforcement", "Can the Commission demand access to a model through an API?", ["art_92"], ("APIs", "API"), "source code")
q("enforcement", "Can the Commission order a model to be taken off the market?", ["art_93"], ("withdraw or recall the model", "withdraw", "recall"))
q("enforcement", "How high are the fines for EU institutions that use a prohibited AI practice?", ["art_100"], ("1 500 000", "1.5 million", "1,500,000", "1500000"))
q("enforcement", "Are fines lower for small companies?", ["art_99"], ("whichever thereof is lower", "lower"))
q("enforcement", "What is the fine when an importer or deployer breaks its obligations?", ["art_99"], ("15 000 000", "15 million", "15,000,000", "15000000"), ("3 %", "3%"))

# --- Timeline and final provisions -------------------------------------------
q("timeline", "By when must models that were on the market before August 2025 comply?", ["art_111"], "2 August 2027")
q("timeline", "Do the rules apply to high-risk systems that were already in use before August 2026?", ["art_111"], ("significant changes in their designs", "significant changes"))
q("timeline", "Until when do large EU IT systems such as the Schengen Information System have to be adapted?", ["art_111"], "31 December 2030")
q("timeline", "How often does the Commission review the list of prohibited practices?", ["art_112"], ("once a year", "every year", "annually"))
q("timeline", "For how long can the Commission adopt delegated acts?", ["art_97"], ("five years", "5 years"))
q("governance", "Which guidelines does the Commission have to write?", ["art_96"], "prohibited practices", ("substantial modification", "transparency obligations"))
q("scope", "Which EU databases for visas and borders are covered by the rules on large-scale IT systems?", ["anx_X"], ("Visa Information System", "visa"), ("Schengen Information System", "Schengen"))

# --- Recitals (the legislator's reasoning) -----------------------------------
q("recital", "Which ethical principles for trustworthy AI did the expert group set out in 2019?", ["rct_27"], "human agency and oversight", ("diversity, non-discrimination and fairness", "fairness"))
q("recital", "Why is emotion recognition considered scientifically questionable?", ["rct_44"], ("limited reliability", "reliability"), ("lack of specificity", "specificity"))
q("recital", "Is a company office or a factory a publicly accessible space?", ["rct_19"], ("offices and workplaces", "workplaces"), ("factory premises", "factory", "factories"))
q("recital", "Why is social scoring seen as harmful?", ["rct_31"], ("discriminatory outcomes", "discrimination"), "exclusion of certain groups")
q("recital", "Why should people not be judged on AI predictions of their behaviour?", ["rct_42"], "presumption of innocence")
q("recital", "Why is AI in recruitment risky for workers?", ["rct_57"], ("historical patterns of discrimination", "discrimination"), ("career prospects", "livelihoods"))
q("recital", "Why is AI in education treated as sensitive?", ["rct_56"], ("educational and professional course", "education"), "historical patterns of discrimination")
q("recital", "From what number of parameters is a model considered to have significant generality?", ["rct_98"], ("at least a billion of parameters", "billion"))
q("recital", "Are large generative models an example of general-purpose AI?", ["rct_99"], "typical example")
q("recital", "What kinds of systemic risks could general-purpose AI models pose?", ["rct_110"], "major accidents", ("chemical, biological, radiological, and nuclear risks", "biological"))
q("recital", "Which techniques can be used to mark AI-generated content?", ["rct_133"], "watermarks", ("cryptographic methods", "cryptographic"))
q("recital", "Does training a model on copyrighted works need the authors' permission?", ["rct_105"], ("authorisation", "permission"), ("text and data mining", "data mining"))
q("recital", "How detailed must the summary of a model's training content be?", ["rct_107"], ("generally comprehensive in its scope", "comprehensive"), ("main data collections or sets", "data sets"))
q("recital", "Are providers encouraged to follow the rules before they become mandatory?", ["rct_178"], "voluntary basis")

# --- Unanswerable ------------------------------------------------------------
q("unanswerable", "Which programming language must high-risk AI systems be written in?", [])
q("unanswerable", "How many people work at the AI Office?", [])
q("unanswerable", "What tax breaks does the AI Act give to start-ups?", [])
q("unanswerable", "Which AI model is the most accurate according to the AI Act?", [])
q("unanswerable", "What is the prison sentence for violating the AI Act?", [])
q("unanswerable", "How much does it cost to have a high-risk AI system certified?", [])
q("unanswerable", "Who was the rapporteur of the AI Act in the European Parliament?", [])
q("unanswerable", "Which cloud providers are approved for hosting high-risk AI systems?", [])
q("unanswerable", "What does United States law say about deep fakes?", [])
q("unanswerable", "How many GPUs may a company own under the AI Act?", [])
q("unanswerable", "Which AI chatbot does the Commission recommend for schools?", [])
q("unanswerable", "What speed limit applies to self-driving cars under the AI Act?", [])


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "data" / "eval" / "questions.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for item in Q:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    n_ans = sum(x["answerable"] for x in Q)
    print(f"Wrote {len(Q)} questions ({n_ans} answerable, {len(Q) - n_ans} unanswerable) to {out}")
