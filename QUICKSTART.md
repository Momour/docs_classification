# 🚀 Guide de Démarrage Rapide

Guide pas-à-pas pour mettre en route le système de classification en 30 minutes.

## Étape 1: Installer Ollama (5 min)

1. Télécharger Ollama pour Windows: https://ollama.com/download
2. Exécuter l'installateur `OllamaSetup.exe`
3. Ouvrir PowerShell ou CMD et exécuter:

```bash
ollama pull mistral
```

Attendez la fin du téléchargement (~4 GB).

**Vérification:**
```bash
ollama list
# Doit afficher "mistral"
```

## Étape 2: Installer Tesseract OCR (3 min)

1. Télécharger depuis: https://github.com/UB-Mannheim/tesseract/wiki
2. Exécuter l'installateur
3. **Important:** Installer dans `C:\Program Files\Tesseract-OCR`
4. Pendant l'installation, cocher "Additional language data (download)" et sélectionner **French**

**Vérification:**
```bash
"C:\Program Files\Tesseract-OCR\tesseract.exe" --version
# Doit afficher la version de Tesseract
```

## Étape 3: Installer Python et Dépendances (10 min)

### 3.1 Vérifier Python

```bash
python --version
# Doit afficher Python 3.9 ou supérieur
```

Si Python n'est pas installé, télécharger depuis https://www.python.org/downloads/

### 3.2 Créer Environnement Virtuel

Ouvrir PowerShell dans le dossier du projet:

```powershell
# Créer environnement
python -m venv venv

# Activer
.\venv\Scripts\activate

# Votre prompt devrait maintenant commencer par (venv)
```

### 3.3 Installer Bibliothèques

```bash
# Installer toutes les dépendances
pip install -r requirements.txt

# Télécharger modèle français spaCy
python -m spacy download fr_core_news_sm
```

Cela prendra 5-8 minutes selon votre connexion.

## Étape 4: Tester l'Installation (2 min)

```bash
python test_installation.py
```

**Si tout est vert (✅), vous êtes prêt!**

Si des tests échouent (❌), suivre les instructions affichées.

## Étape 5: Premier Lancement (10 min)

### Configuration Initiale

1. Ouvrir `config.py`
2. **Vérifier** le chemin Tesseract (ligne ~70):

```python
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

Modifier si vous avez installé ailleurs.

### Test Mode Batch (Recommandé pour commencer)

Créez un dossier test avec quelques documents:

```
test_documents/
├── facture_edf.pdf
├── ordonnance.pdf
└── photo_famille.jpg
```

Puis lancez:

```bash
python batch_processor.py --input ./test_documents
```

Vous verrez:
- Barre de progression
- Documents classés dans `output/SANTÉ/`, `output/ADMINISTRATIF/`, etc.
- Résumé final avec statistiques

### Mode Surveillance Continue

Pour surveiller votre dossier Google Drive:

1. Ouvrir `config.py`
2. Modifier `Paths.INPUT`:

```python
INPUT = Path("C:/Users/VotreNom/Google Drive/Documents_A_Trier")
```

3. Lancer:

```bash
python main.py
```

Le système attend maintenant les nouveaux fichiers!

## Étape 6: Validation Manuelle

Si des documents nécessitent validation (confiance <90%):

```bash
streamlit run validation_ui.py
```

Navigateur s'ouvre automatiquement sur http://localhost:8501

**Interface:**
- Prévisualisation du document
- Catégorie prédite avec score de confiance
- Boutons Approuver/Rejeter
- Navigation entre documents

## 📋 Utilisation Quotidienne

### Scénario 1: Documents Google Drive

```bash
# Terminal 1: Surveillance (toujours actif)
python main.py

# Terminal 2 (si besoin): Validation
streamlit run validation_ui.py
```

Déposez documents dans le dossier `input/`, ils sont traités automatiquement.

### Scénario 2: Gros Volume de Documents

```bash
python batch_processor.py --input C:/Archives_Famille
```

Puis validez manuellement si nécessaire.

## 🎯 Workflow Typique

```
1. Document arrive dans input/
   ↓
2. Extraction texte (natif ou OCR)
   ↓
3. Classification Mistral
   ↓
4. Décision:
   - Confiance ≥90%: Auto-validé → output/CATÉGORIE/
   - Confiance <90%: → validation/ (revue manuelle)
   ↓
5. Validation manuelle si nécessaire
   ↓
6. Document final dans output/
```

## 🔧 Personnalisation Rapide

### Changer les Seuils de Confiance

`config.py`:

```python
class ConfidenceThresholds:
    AUTO_VALIDATE = 0.85    # 85% au lieu de 90%
    MEDIUM_PRIORITY = 0.65  # Moins strict
```

### Ajouter une Catégorie

1. `config.py` - Ajouter dans `Categories`:

```python
class Categories:
    FACTURES = "FACTURES"  # Nouvelle catégorie
```

2. `config.py` - Modifier le prompt:

```python
CATÉGORIES:
1. SANTÉ - ...
2. ADMINISTRATIF - ...
3. FACTURES - Toutes les factures (énergie, internet, etc.)
4. ...
```

3. Créer dossier: `mkdir output/FACTURES`

## 🐛 Problèmes Courants

### "ModuleNotFoundError: No module named 'X'"

```bash
# Réactiver environnement virtuel
.\venv\Scripts\activate

# Réinstaller
pip install -r requirements.txt
```

### "Ollama connection error"

```bash
# Relancer Ollama
ollama serve

# Tester
ollama list
```

### "No text extracted"

- Vérifier que le PDF n'est pas protégé
- Augmenter DPI pour OCR dans `config.py`:

```python
DPI = 400  # Au lieu de 300
```

### Performance Lente

1. Vérifier RAM disponible (8 GB min libres)
2. Fermer applications lourdes
3. Réduire parallélisme Ollama:

```powershell
$env:OLLAMA_NUM_PARALLEL = "2"
```

## 📊 Vérifier les Résultats

### Consulter Logs

```powershell
# Logs application
type logs\app.log

# Temps réel
powershell Get-Content logs\app.log -Wait
```

### Base de Données

SQLite browser (gratuit): https://sqlitebrowser.org/

Ouvrir: `validation/classification_log.db`

Requête exemple:
```sql
SELECT category, COUNT(*) 
FROM documents 
WHERE status='auto_validated' 
GROUP BY category;
```

## 🎓 Aller Plus Loin

### Améliorer Précision

1. **Fine-tuning du prompt** (`config.py`):
   - Ajouter exemples spécifiques
   - Préciser critères de décision

2. **Feedback loop**: 
   - Après 100-200 validations manuelles, noter les erreurs
   - Ajuster prompt en conséquence

3. **Modèle plus gros**:
   ```bash
   ollama pull llama3.1:70b
   ```
   
   Puis dans `config.py`:
   ```python
   MODEL = "llama3.1:70b"
   ```

### Optimisation Performance

1. **GPU**: Si NVIDIA RTX, Ollama utilise automatiquement le GPU (2-3x plus rapide)

2. **Batch par type**: Regrouper PDF scannés vs natifs pour optimiser cache

3. **Caching**: Le système détecte doublons automatiquement via hash

## ✅ Checklist de Production

Avant de traiter des milliers de documents:

- [ ] Test sur 50-100 documents représentatifs
- [ ] Vérifier précision sur échantillon validé manuellement
- [ ] Sauvegarder documents originaux (le système copie mais sécurité++)
- [ ] Configurer logs rotation si volume très important
- [ ] Tester temps traitement pour estimer durée totale
- [ ] Prévoir temps validation manuelle (~15-20% docs)

## 🆘 Support

- **Logs détaillés**: `logs/error.log`
- **Test système**: `python test_installation.py`
- **Documentation Ollama**: https://ollama.com/docs
- **Tesseract issues**: https://github.com/tesseract-ocr/tesseract/issues

---

**Prêt à démarrer? Lancez `python main.py` et ajoutez vos premiers documents!** 🚀
