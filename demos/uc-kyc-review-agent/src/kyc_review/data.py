"""Synthetic data for the KYC review demo.

Everything is invented: people, documents and screening hits. The generator is
deterministic for a given seed. It plants the problems a KYC team sees every day:
expired documents, transliterated names (Müller and Mueller), wrong dates of birth,
poor scans and screening hits of different strength.
"""
import random
from datetime import date, datetime, timedelta

AS_OF = datetime(2026, 11, 30, 9, 0)
REGIONS = ["Bavaria", "Berlin", "Hamburg", "Hesse", "North Rhine-Westphalia"]

FIRST = ["Anna", "Jonas", "Lena", "Lukas", "Mia", "Felix", "Elif", "Emre", "Zeynep", "Mehmet",
         "Katarzyna", "Piotr", "Giulia", "Marco", "Sofia", "Daniel", "Hannah", "Paul", "Leonie", "Ali"]
LAST = ["Müller", "Schröder", "Weiß", "Groß", "Köhler", "Becker", "Hoffmann", "Yılmaz", "Kaya",
        "Demir", "Nowak", "Kowalski", "Rossi", "Bianchi", "Fischer", "Wagner", "Krämer", "Schäfer"]
NATIONALITY = {"Yılmaz": "TR", "Kaya": "TR", "Demir": "TR", "Nowak": "PL", "Kowalski": "PL",
               "Rossi": "IT", "Bianchi": "IT"}
TRIGGERS = ["Periodic refresh", "Address change", "New product", "Document expiry"]

SCHEMAS = {
    "customers": [
        ("customer_id", "STRING", "Customer ID"),
        ("full_name", "STRING", "Full legal name; personal data, masked by policy"),
        ("date_of_birth", "DATE", "Date of birth; personal data, masked by policy"),
        ("nationality", "STRING", "Nationality, ISO country code"),
        ("residence_country", "STRING", "Country of residence, ISO country code"),
        ("risk_rating", "STRING", "Customer risk rating: low, medium or high"),
        ("segment", "STRING", "Retail, private banking or business owner"),
        ("branch_region", "STRING", "Region of the servicing branch; used by the row filter"),
    ],
    "kyc_reviews": [
        ("review_id", "STRING", "KYC review case ID"),
        ("customer_id", "STRING", "Customer under review"),
        ("review_trigger", "STRING", "Why the review was opened"),
        ("opened_at", "TIMESTAMP", "When the review was opened"),
        ("due_date", "DATE", "Date by which the review must be completed"),
    ],
    "documents": [
        ("doc_id", "STRING", "Document ID"),
        ("customer_id", "STRING", "Customer the document belongs to"),
        ("doc_type", "STRING", "passport, national_id, residence_permit or proof_of_address"),
        ("issuing_country", "STRING", "Issuing country, ISO country code"),
        ("expiry_date", "DATE", "Expiry date read from the document"),
        ("extracted_name", "STRING", "Name read from the document; personal data, masked by policy"),
        ("extracted_dob", "DATE", "Date of birth read from the document; personal data, masked by policy"),
        ("ocr_confidence", "DOUBLE", "Confidence of the document-reading step, 0 to 1"),
        ("file_path", "STRING", "Where the extraction record is stored"),
    ],
    "screening_hits": [
        ("customer_id", "STRING", "Customer with a possible list match"),
        ("list_name", "STRING", "Screening list (synthetic)"),
        ("match_score", "DOUBLE", "Strength of the name match, 0 to 1"),
    ],
}

TRANSLIT = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "ı": "i"}


def transliterate(name: str) -> str:
    out = name
    for k, v in TRANSLIT.items():
        out = out.replace(k, v)
    return out


def generate(seed: int = 11) -> dict:
    rnd = random.Random(seed)
    customers, reviews, documents, hits = [], [], [], []
    for i in range(300):
        last = rnd.choice(LAST)
        name = f"{rnd.choice(FIRST)} {last}"
        nat = NATIONALITY.get(last, "DE")
        dob = date(rnd.randint(1950, 2004), rnd.randint(1, 12), rnd.randint(1, 28))
        risk = rnd.choices(["low", "medium", "high"], weights=[62, 30, 8])[0]
        cid = f"C-{20000 + i}"
        customers.append({
            "customer_id": cid, "full_name": name, "date_of_birth": dob, "nationality": nat,
            "residence_country": "DE", "risk_rating": risk,
            "segment": rnd.choices(["Retail", "Private banking", "Business owner"], weights=[70, 12, 18])[0],
            "branch_region": rnd.choice(REGIONS),
        })

        # One identity document, sometimes with a planted problem.
        problem = rnd.choices(["none", "expired", "translit", "wrong_name", "wrong_dob", "poor_scan", "missing"],
                              weights=[58, 10, 12, 4, 4, 8, 4])[0]
        if problem != "missing":
            doc_type = "passport" if nat != "DE" and rnd.random() < 0.6 else \
                       ("residence_permit" if nat != "DE" else "national_id")
            expiry = (AS_OF + timedelta(days=rnd.randint(-400, -5) if problem == "expired"
                                        else rnd.randint(60, 3000))).date()
            extracted = {"translit": transliterate(name).upper(),
                         "wrong_name": f"{rnd.choice(FIRST)} {rnd.choice(LAST)}"}.get(problem, name.upper())
            documents.append({
                "doc_id": f"D-{50000 + len(documents)}", "customer_id": cid, "doc_type": doc_type,
                "issuing_country": nat if doc_type != "residence_permit" else "DE",
                "expiry_date": expiry, "extracted_name": extracted,
                "extracted_dob": dob if problem != "wrong_dob" else dob + timedelta(days=rnd.choice([1, 31, 365])),
                "ocr_confidence": round(rnd.uniform(0.55, 0.84) if problem == "poor_scan" else rnd.uniform(0.91, 0.995), 3),
                "file_path": "",
            })
        if rnd.random() < 0.5:  # proof of address does not count as an identity document
            documents.append({
                "doc_id": f"D-{50000 + len(documents)}", "customer_id": cid, "doc_type": "proof_of_address",
                "issuing_country": "DE", "expiry_date": None, "extracted_name": name.upper(),
                "extracted_dob": None, "ocr_confidence": round(rnd.uniform(0.85, 0.99), 3), "file_path": "",
            })

        r = rnd.random()
        if r < 0.03:
            hits.append({"customer_id": cid, "list_name": "Sanctions list (synthetic)",
                         "match_score": round(rnd.uniform(0.86, 0.98), 2)})
        elif r < 0.09:
            hits.append({"customer_id": cid, "list_name": "PEP list (synthetic)",
                         "match_score": round(rnd.uniform(0.55, 0.84), 2)})

        if i < 240:
            opened = AS_OF - timedelta(days=rnd.randint(1, 40), hours=rnd.randint(0, 9))
            reviews.append({"review_id": f"KYC-{70000 + i}", "customer_id": cid,
                            "review_trigger": rnd.choice(TRIGGERS), "opened_at": opened,
                            "due_date": (opened + timedelta(days=rnd.choice([14, 30, 45]))).date()})

    for d in documents:
        d["file_path"] = f"kyc_documents/extractions.jsonl#{d['doc_id']}"
    return {"customers": customers, "kyc_reviews": reviews, "documents": documents,
            "screening_hits": hits}
