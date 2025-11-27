from fastapi import FastAPI
from pydantic import BaseModel
import os
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

app = FastAPI()

# Choose model by env var; default to small model for local test
MODEL_NAME = os.environ.get("MODEL_NAME", "gpt2")  # local test uses gpt2
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME).to(device)
model.eval()

class GenerateRequest(BaseModel):
    prompt: str
    max_new_tokens: int = 100

@app.post("/generate")
def generate(req: GenerateRequest):
    inputs = tokenizer(req.prompt, return_tensors="pt", truncation=True).to(device)
    with torch.no_grad():
        outs = model.generate(**inputs, max_new_tokens=req.max_new_tokens)
    text = tokenizer.decode(outs[0], skip_special_tokens=True)
    return {"text": text}
