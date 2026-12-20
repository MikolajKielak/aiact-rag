"""Source of truth for the evaluation set; writes data/eval/questions.jsonl.

Each question has:
  gold_units   EUR-Lex provision ids that contain the answer (empty = unanswerable)
  key_facts    list of "any-of" groups; a good answer mentions one phrase from each
               group. The FIRST phrase of each group is copied verbatim from the
               legal text, and tests/test_questions.py checks that it really
               appears in one of the gold provisions.
  category     for per-category analysis

Questions were written by hand and checked against the Official Journal text
(OJ L 2024/1689). Edit here, then run: python scripts/build_questions.py
"""

import json
from pathlib import Path

Q = []


def q(category, question, gold, *facts, note=""):
    Q.append(
        {
            "id": f"q{len(Q) + 1:03d}",
            "category": category,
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


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "data" / "eval" / "questions.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for item in Q:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    n_ans = sum(x["answerable"] for x in Q)
    print(f"Wrote {len(Q)} questions ({n_ans} answerable, {len(Q) - n_ans} unanswerable) to {out}")
