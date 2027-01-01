"""Portable inference using trained and exported MLP weights."""
import json
import math
from pathlib import Path
MODEL = json.loads(Path(__file__).with_name("model.json").read_text())

def predict(values, model=MODEL):
    if len(values)!=len(model["features"]): raise ValueError("Nine inputs required")
    inputs=[]
    for f, v, mean, scale in zip(model["features"], values, model["mean"], model["scale"]):
        v=float(v)
        if not math.isfinite(v) or not f["min"]<=v<=f["max"]: raise ValueError(f"{f['label']} is out of range")
        inputs.append((v-mean)/scale)
    for i,(weights,bias) in enumerate(zip(model["weights"],model["biases"])):
        z=[sum(a*row[j] for a,row in zip(inputs,weights))+b for j,b in enumerate(bias)]
        inputs=[max(0,v) for v in z] if i<len(model["weights"])-1 else z
    return 1/(1+math.exp(-max(-60,min(60,inputs[0]))))

def priority(p):
    threshold=MODEL["metrics"]["priority_threshold"]
    return "High priority" if p>=threshold else ("Nurture" if p>=threshold/2 else "Low priority")
