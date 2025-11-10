# 📄 Système de Classification Automatique de Documents

Classification intelligente de documents français utilisant **Ollama (Mistral)**, **Python** et **OCR local**.

## 🎯 Fonctionnalités

- ✅ **Classification automatique** via LLM local (Mistral 7B)
- 🔍 **OCR intégré** pour documents scannés (Tesseract)
- 📊 **Surveillance temps réel** du dossier Google Drive
- 🎯 **Validation intelligente** basée sur seuils de confiance  
- 💾 **Base de données SQLite** pour tracking complet
- 🖥️ **Interface web** Streamlit pour validation manuelle
- 🔒 **100% local** - aucune donnée cloud

## 📦 Installation Rapide

### Prérequis

- **Python 3.9+**
- **Windows 10/11**
- **16 GB RAM** minimum
- **Ollama** installé

### Installation

```bash
# 1. Installer Ollama et télécharger Mistral
# Télécharger depuis https://ollama.com/download
ollama pull mistral

# 2. Installer Tesseract OCR
# https://github.com/UB-Mannheim/tesseract/wiki
# Installer dans C:\Program Files\Tesseract-OCR

# 3. Créer environnement Python
python -m venv venv
venv\Scripts\activate

# 4. Installer dépendances
pip install -r requirements.txt
python -m spacy download fr_core_news_sm

# 5. Tester installation
python test_installation.py
```

## 🚀 Utilisation

### Mode Surveillance Continue

```bash
python main.py
```

Surveille `input/` et traite automatiquement les nouveaux documents.

### Mode Batch

```bash
python batch_processor.py --input C:/Mes_Documents
```

Traite un dossier existant.

### Interface Validation

```bash
streamlit run validation_ui.py
```

Interface web pour valider documents à faible confiance.

## 📂 Structure

```
document_classifier/
├── input/              # Documents à traiter
├── output/             # Documents classés
│   ├── SANTÉ/
│   ├── ADMINISTRATIF/
│   ├── HISTORIQUE/
│   └── PERSONNEL/
├── validation/         # Validation manuelle
├── logs/               # Fichiers de logs
└── quarantine/         # Erreurs
```

## 🎨 Catégories

1. **SANTÉ** - Ordonnances, analyses, mutuelles
2. **ADMINISTRATIF** - Impôts, CAF, assurances, banque
3. **HISTORIQUE** - Archives, généalogie
4. **PERSONNEL** - Correspondance, photos

## ⚙️ Configuration

Éditez `config.py` pour personnaliser:

```python
class ConfidenceThresholds:
    AUTO_VALIDATE = 0.90    # Validation auto
    MEDIUM_PRIORITY = 0.70  # Priorité normale
```

## 📊 Performances

**Configuration test:** Intel i7, 16GB RAM

- **PDF natif**: 180 docs/min
- **PDF scanné**: 25 docs/min
- **Classification**: 12-20 docs/min
- **Total 1000 docs**: 70-115 minutes

## 🐛 Dépannage

### "Ollama not accessible"

```bash
ollama list
ollama serve
```

### "Tesseract not found"

Vérifier chemin dans `config.py`:
```python
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

### Consulter les logs

```bash
# Windows
type logs\app.log

# Temps réel
powershell Get-Content logs/app.log -Wait
```

## 📝 Fichiers Principaux

- `config.py` - Configuration
- `main.py` - Surveillance continue
- `batch_processor.py` - Traitement par lot
- `validation_ui.py` - Interface validation
- `document_processor.py` - Extraction texte/OCR
- `classifier.py` - Classification Ollama
- `database.py` - Gestion SQLite

## 🔒 Sécurité

- ✅ Traitement 100% local
- ✅ Aucune API externe
- ✅ Données médicales sécurisées

## 📄 Licence

Usage éducatif et personnel.

---

**Voir QUICKSTART.md pour guide détaillé pas-à-pas**
