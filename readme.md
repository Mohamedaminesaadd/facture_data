# Système Intelligent d'Extraction de Factures

![Interface](screenshot.png)

Une application Python pour extraire automatiquement les données des factures (numéro, date, montant, TVA, etc.) en utilisant à la fois Tesseract OCR et le modèle Donut.

## Fonctionnalités

- Extraction de données avec deux moteurs OCR :
  - **Tesseract OCR** pour l'extraction traditionnelle
  - **Donut** (modèle Transformer) pour l'extraction intelligente
- Interface utilisateur moderne et intuitive
- Reconnaissance des champs clés :
  - Numéro de facture
  - Date
  - Montant total
  - TVA
  - Fournisseur
  - Client
  - Mode de paiement
  - IBAN/RIB
- Historique des factures traitées
- Export des données en JSON

## Prérequis

- Python 3.8+
- Tesseract OCR installé (voir instructions d'installation ci-dessous)
- GPU recommandé pour Donut (peut fonctionner sur CPU)

## Installation

1. Installer Tesseract OCR :
   - Windows : Télécharger depuis https://github.com/tesseract-ocr/tesseract
   - Linux : `sudo apt install tesseract-ocr` et `sudo apt install libtesseract-dev`
   - Mac : `brew install tesseract`

2. Cloner ce dépôt :
   ```bash
   git clone https://github.com/votre-repo/facture-extractor.git
   cd facture-extractor