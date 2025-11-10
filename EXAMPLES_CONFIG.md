# Exemples de Configuration Personnalisée

Ce fichier contient des exemples de configurations pour différents cas d'usage.

## Exemple 1: Cabinet médical

```python
# Dans config.py

# Catégories spécialisées médecine
CATEGORIES = {
    "CONSULTATIONS": "Consultations",
    "ORDONNANCES": "Ordonnances",
    "ANALYSES": "Analyses Laboratoire",
    "IMAGERIE": "Imagerie Médicale",
    "ADMINISTRATIF": "Administratif",
    "MUTUELLES": "Mutuelles & Remboursements"
}

# Sous-catégories détaillées
SUBCATEGORIES = {
    "CONSULTATIONS": ["Generaliste", "Specialiste", "Urgences"],
    "ORDONNANCES": ["Medicaments", "Kinesitherapie", "Protheses"],
    "ANALYSES": ["Sang", "Urine", "Biopsie", "COVID"],
    "IMAGERIE": ["Radio", "Scanner", "IRM", "Echographie"],
    "ADMINISTRATIF": ["Courriers", "Certificats", "Arrets_Travail"],
    "MUTUELLES": ["Demandes", "Remboursements", "Rejets"]
}

# Prompt personnalisé médical
CLASSIFICATION_PROMPT_TEMPLATE = """Expert en classification documents médicaux.

CATÉGORIES:
1. CONSULTATIONS - Comptes-rendus consultations médicales
2. ORDONNANCES - Prescriptions médicaments, soins
3. ANALYSES - Résultats laboratoires (sang, urine, etc.)
4. IMAGERIE - Radio, scanner, IRM, échographies
5. ADMINISTRATIF - Certificats, arrêts travail, courriers
6. MUTUELLES - Documents assurance santé

Document: {text}

Réponse (CATEGORIE|CONFIANCE):"""
```

## Exemple 2: Gestion d'entreprise

```python
# Dans config.py

CATEGORIES = {
    "FACTURES_CLIENTS": "Factures Clients",
    "FACTURES_FOURNISSEURS": "Factures Fournisseurs",
    "COMPTABILITE": "Comptabilité",
    "JURIDIQUE": "Juridique",
    "RH": "Ressources Humaines",
    "COMMERCIAL": "Commercial"
}

SUBCATEGORIES = {
    "FACTURES_CLIENTS": ["Payees", "En_Attente", "Retard"],
    "FACTURES_FOURNISSEURS": ["A_Payer", "Payees", "Litiges"],
    "COMPTABILITE": ["Bilan", "Grand_Livre", "TVA", "Paie"],
    "JURIDIQUE": ["Contrats", "Statuts", "Courriers", "Contentieux"],
    "RH": ["Contrats_Travail", "Fiches_Paie", "Conges", "Formation"],
    "COMMERCIAL": ["Devis", "Bon_Commande", "Contrats_Clients"]
}

# Seuils ajustés pour entreprise (plus strict)
CONFIDENCE_THRESHOLD_HIGH = 0.95   # 95% pour auto-validation
CONFIDENCE_THRESHOLD_MEDIUM = 0.85  # 85% pour validation normale
```

## Exemple 3: Archives familiales

```python
# Dans config.py

CATEGORIES = {
    "ETAT_CIVIL": "État Civil",
    "PHOTOS": "Photographies",
    "CORRESPONDANCE": "Correspondance",
    "PATRIMOINE": "Patrimoine",
    "MILITAIRE": "Documents Militaires",
    "SCOLAIRE": "Scolarité & Diplômes"
}

SUBCATEGORIES = {
    "ETAT_CIVIL": ["Naissances", "Mariages", "Deces", "Livrets_Famille"],
    "PHOTOS": ["Portraits", "Evenements", "Lieux", "Non_Identifies"],
    "CORRESPONDANCE": ["Lettres", "Cartes_Postales", "Faire_Part"],
    "PATRIMOINE": ["Titres_Propriete", "Plans", "Successions", "Inventaires"],
    "MILITAIRE": ["Livrets", "Citations", "Decorations", "Correspondance"],
    "SCOLAIRE": ["Bulletins", "Diplomes", "Certificats", "Cahiers"]
}

# Renommage spécifique archives
ENABLE_SMART_RENAME = True
MAX_FILENAME_LENGTH = 150  # Plus long pour contexte historique
```

## Exemple 4: Optimisation performance

```python
# Dans config.py

# Réduire longueur texte pour vitesse
MAX_TEXT_LENGTH = 1000  # Au lieu de 1500

# Désactiver OCR preprocessing poussé (plus rapide mais moins précis)
# Dans document_processor.py, simplifier _preprocess_for_ocr()

# Modèle Ollama plus léger
OLLAMA_MODEL = "mistral:7b-instruct-q4_0"  # Version 4-bit quantifiée

# Batch processing plus agressif
BATCH_SIZE = 200
CHECKPOINT_INTERVAL = 100

# Désactiver déduplication si pas nécessaire
ENABLE_DEDUPLICATION = False

# Désactiver renommage intelligent
ENABLE_SMART_RENAME = False
```

## Exemple 5: Précision maximale (plus lent)

```python
# Dans config.py

# Texte complet au LLM
MAX_TEXT_LENGTH = 3000

# OCR haute qualité
OCR_DPI = 600  # Au lieu de 300

# Classification hiérarchique systématique
# Dans main.py, ligne classification:
classification = self.classifier.classify(text, hierarchical=True)

# Seuil très strict
CONFIDENCE_THRESHOLD_HIGH = 0.98  # 98% requis
CONFIDENCE_THRESHOLD_MEDIUM = 0.90

# Plus de retries
MAX_RETRIES = 5
RETRY_DELAY = 2
```

## Personnalisation du prompt

### Pour documents techniques
```python
CLASSIFICATION_PROMPT_TEMPLATE = """Expert en classification documents techniques.

Identifie le TYPE TECHNIQUE précis:
1. SPECIFICATIONS - Cahiers charges, specs techniques
2. PLANS - Plans CAO, schémas, blueprints
3. MANUELS - Manuels utilisateur, guides
4. RAPPORTS - Rapports tests, analyses, audits
5. PROCEDURES - Procédures, instructions de travail

Vocabulaire: [technique], [ingénierie], [normes ISO]

Document: {text}

TYPE|CONFIANCE:"""
```

### Pour documents juridiques
```python
CLASSIFICATION_PROMPT_TEMPLATE = """Expert juriste classification documents.

TYPE JURIDIQUE:
1. CONTRATS - Contrats commerciaux, baux, CDI
2. ACTES - Actes notariés, statuts, PV
3. CONTENTIEUX - Assignations, jugements, requêtes
4. COURRIERS - Mises en demeure, notifications
5. ADMINISTRATIF - Autorisations, licences, agréments

Détecte: articles de loi, références Code Civil/Commerce

Document: {text}

TYPE|CONFIANCE:"""
```

## Gestion langues multiples

```python
# Dans config.py

TESSERACT_LANG = "fra+eng"  # Français + Anglais
# Ou: "fra+eng+deu" pour ajouter Allemand

# Prompt multilingue
CLASSIFICATION_PROMPT_TEMPLATE = """Multilingual document classifier.

CATEGORIES (detect language automatically):
- MEDICAL / SANTÉ / GESUNDHEIT
- ADMINISTRATIVE / ADMINISTRATIF / VERWALTUNG  
- FINANCIAL / FINANCIER / FINANZEN
- PERSONAL / PERSONNEL / PERSÖNLICH

Document: {text}

CATEGORY|CONFIDENCE:"""
```

## Filtrage par taille

```python
# Dans config.py ou document_processor.py

MIN_FILE_SIZE = 1024  # 1 KB minimum
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB maximum

# Dans main.py, _validate_file():
size = filepath.stat().st_size
if size < MIN_FILE_SIZE:
    logger.warning("Fichier trop petit")
    return False
if size > MAX_FILE_SIZE:
    logger.warning("Fichier trop gros")
    return False
```

## Intégration cloud (avancé)

```python
# Upload auto vers Google Drive après classification
# Dans main.py, après _move_to_destination():

from googleapiclient.discovery import build
from google.oauth2 import service_account

def upload_to_drive(filepath, category):
    creds = service_account.Credentials.from_service_account_file(
        'credentials.json'
    )
    service = build('drive', 'v3', credentials=creds)
    
    # Créer dossier si nécessaire
    folder_id = get_or_create_folder(service, category)
    
    # Upload fichier
    file_metadata = {
        'name': filepath.name,
        'parents': [folder_id]
    }
    media = MediaFileUpload(str(filepath))
    file = service.files().create(
        body=file_metadata,
        media_body=media
    ).execute()
```

## Notifications (avancé)

```python
# Email notification pour documents haute priorité
# Dans main.py, après routage:

if confidence < CONFIDENCE_THRESHOLD_MEDIUM:
    send_email_notification(
        subject=f"Validation requise: {filepath.name}",
        body=f"Document nécessite validation manuelle.\nConfiance: {confidence:.1%}"
    )

# Telegram bot
import requests

def send_telegram(message):
    bot_token = "YOUR_BOT_TOKEN"
    chat_id = "YOUR_CHAT_ID"
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    requests.post(url, json={"chat_id": chat_id, "text": message})
```

Ces exemples peuvent être combinés selon vos besoins spécifiques.
