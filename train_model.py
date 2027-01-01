"""Reproducible B2B CRM demo: no customer records, only simulated inputs."""
from pathlib import Path
import json
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score, accuracy_score, precision_score, recall_score, f1_score, brier_score_loss, confusion_matrix

SEED = 42
FEATURES = [
    dict(key="site_visits", label="Website visits (last 30 days)", min=0, max=30, default=6),
    dict(key="email_clicks", label="Email link clicks (last 30 days)", min=0, max=15, default=3),
    dict(key="replies", label="Replies (last 30 days)", min=0, max=8, default=1),
    dict(key="days_since_contact", label="Days since last interaction", min=0, max=90, default=12),
    dict(key="quote_requested", label="Requested a quote", min=0, max=1, default=0),
    dict(key="returning_customer", label="Returning customer", min=0, max=1, default=0),
    dict(key="service_fit", label="Service fit (0–10)", min=0, max=10, default=6),
    dict(key="meetings", label="Meetings booked (last 30 days)", min=0, max=4, default=0),
    dict(key="lead_age", label="Days since lead was created", min=0, max=180, default=35),
]

def generate_data(n=7000, seed=SEED):
    rng = np.random.default_rng(seed)
    interest = rng.beta(2.2, 2.8, n)
    visits = np.clip(rng.poisson(2 + 11 * interest), 0, 30)
    clicks = np.clip(rng.poisson(.7 + 4.5 * interest), 0, 15)
    replies = np.clip(rng.poisson(.2 + 1.8 * interest), 0, 8)
    days = np.clip(np.round(rng.gamma(2.5, 6 + 8 * (1-interest), n)), 0, 90)
    quote = rng.binomial(1, .06 + .44 * interest)
    returning = rng.binomial(1, .20, n)
    fit = np.clip(np.round(rng.normal(5.5 + 2 * interest, 2, n)), 0, 10)
    meetings = np.clip(rng.poisson(.10 + 1.55 * interest), 0, 4)
    age = rng.integers(1, 181, n)
    x = np.column_stack([visits, clicks, replies, days, quote, returning, fit, meetings, age]).astype(float)
    # Only information available before decision is used. Outcome is sampled, not rule-determined.
    logit = (-4.2 + .085 * visits + .13 * clicks + .40 * replies - .035 * days +
             1.05 * quote + .65 * returning + .23 * fit + .50 * meetings - .005 * age +
             .70 * (quote * (fit >= 7)) + .30 * (meetings > 1) * (replies > 1) +
             rng.normal(0, .38, n))
    probability = 1 / (1 + np.exp(-logit))
    y = rng.binomial(1, probability)
    return x, y

def train():
    x,y = generate_data()
    train_x,rest_x,train_y,rest_y = train_test_split(x,y,test_size=.30,stratify=y,random_state=SEED)
    val_x,test_x,val_y,test_y = train_test_split(rest_x,rest_y,test_size=.5,stratify=rest_y,random_state=SEED)
    scaler = StandardScaler().fit(train_x)
    model = MLPClassifier(hidden_layer_sizes=(32,16),activation="relu",solver="adam",
                          alpha=.01,max_iter=400,batch_size=128,early_stopping=True,
                          validation_fraction=.12,n_iter_no_change=20,random_state=SEED)
    model.fit(scaler.transform(train_x),train_y)
    val_p = model.predict_proba(scaler.transform(val_x))[:,1]
    # Choose operating point on validation set only.
    rule = [(float(f1_score(val_y,val_p>=t)),float(t)) for t in np.arange(.15,.80,.025)]
    threshold = max(rule)[1]
    test_p = model.predict_proba(scaler.transform(test_x))[:,1]
    pred = test_p>=threshold
    report = dict(synthetic_rows=len(x), train_rows=len(train_x), validation_rows=len(val_x),
                  test_rows=len(test_x), positive_rate=float(y.mean()), test_positive_rate=float(test_y.mean()),
                  roc_auc=float(roc_auc_score(test_y,test_p)), pr_auc=float(average_precision_score(test_y,test_p)),
                  accuracy=float(accuracy_score(test_y,pred)), precision=float(precision_score(test_y,pred)),
                  recall=float(recall_score(test_y,pred)), f1=float(f1_score(test_y,pred)),
                  brier=float(brier_score_loss(test_y,test_p)), confusion_matrix=confusion_matrix(test_y,pred).tolist(),
                  priority_threshold=threshold, epochs=int(model.n_iter_),
                  baseline_pr_auc=float(test_y.mean()))
    export = dict(features=FEATURES, mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                  weights=[w.tolist() for w in model.coefs_], biases=[b.tolist() for b in model.intercepts_],
                  metrics=report, seed=SEED, model_type="Multilayer perceptron: 9 → 32 → 16 → 1")
    return export

if __name__=="__main__":
    result=train()
    Path(__file__).with_name("model.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result["metrics"],indent=2))
