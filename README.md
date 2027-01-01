# Lead Conversion Prediction with Deep Learning

**B2B CRM • Deep learning • AI business transformation**

A standalone portfolio demonstration inspired by my CRM lead-generation initiative at Living Colors Studio. The commercial initiative and this newly implemented demo are distinct. All included inputs and labels are generated synthetically; no confidential CRM data, customer identities or real business metrics are used.

## Business problem

A B2B services company receives inquiries through different marketing channels. Sales staff have limited time to evaluate every lead. This proof of concept ranks leads using engagement and service-fit signals, so a human salesperson can prioritize follow-up.

## Approach

- Generate 7,000 fictional pre-decision lead records and simulated 30-day conversion outcomes.
- Standardize nine numerical and binary CRM signals using training data only.
- Train a multilayer perceptron (32 and 16 ReLU hidden units, sigmoid binary output, Adam).
- Select the priority threshold on validation data, evaluate on unseen synthetic test data.
- Export the fitted weights and preprocessing parameters for identical portable browser and Python inference.
- Score individual leads, inspect illustrative sensitivities, prioritize a fictional lead queue and inspect model evaluation.

```mermaid
flowchart LR
 A[CRM lead snapshot] --> B[Validation and standardization]
 B --> C[MLP: 32 and 16 hidden units]
 C --> D[Conversion score]
 D --> E[Priority / nurture / human review]
 E --> F[Follow-up and feedback]
```

## Model evaluation

| Metric | Held-out synthetic test |
|---|---:|
| Test records | 1,050 |
| ROC AUC | 0.825 |
| PR AUC | 0.604 |
| Accuracy | 79.8% |
| Precision | 51.5% |
| Recall | 63.2% |
| F1 | 0.567 |

These are synthetic test results, not commercial results or validated production performance. Precision and recall reflect a validation-selected threshold of 27.5%. The relatively low precision means human review is important.

## Run locally

**Browser app:** open `index.html` in your browser. The trained network runs entirely on-device; no server or API key is needed.

**Python / Streamlit web app:**

```bash
pip install -r requirements.txt
streamlit run app.py
```

**Reproduce the model and run automated tests:**

```bash
python train_model.py
python -m unittest -v
```

To regenerate the standalone HTML after retraining: `python export_web.py`.

## Files

| File | Purpose |
|---|---|
| `train_model.py` | Synthetic data generation, train/validation/test evaluation and export |
| `model.json` | Fitted neural network weights, scaler, feature schema and metrics |
| `predict.py` | Dependency-free Python inference |
| `test_model.py` | Inference, range and prioritization checks |
| `app.py` | Streamlit application |
| `index.html` | Self-contained browser app |
| `index.template`, `export_web.py` | Browser app template and reproducible export |
| `requirements.txt` | Local runtime dependencies |

## Business impact

Potential KPIs: conversion rate, qualified-lead response time, sales hours per conversion, and cost per acquisition. No commercial ROI is claimed. Test the model prospectively with authorized, time-separated historical data, check calibration, monitor drift and establish human review before making real sales decisions.
