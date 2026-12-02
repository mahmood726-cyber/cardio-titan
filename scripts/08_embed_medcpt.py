"""Embed corpus records (MedCPT Article encoder) and review criteria (MedCPT Query encoder) on CPU.
Resumable in chunks -> data/processed/emb/. Usage: python scripts/08_embed_medcpt.py [--maxlen 256] [--bs 32]
"""
import argparse, io, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
OUT = ROOT / "data/processed/emb"


def enc(model, tok, texts, maxlen, bs, device):
    outs = []
    with torch.inference_mode():
        for i in range(0, len(texts), bs):
            b = tok(texts[i:i + bs], truncation=True, padding=True, max_length=maxlen, return_tensors="pt").to(device)
            outs.append(model(**b).last_hidden_state[:, 0, :].float().cpu().numpy())
    return np.concatenate(outs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maxlen", type=int, default=256)
    ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--chunk", type=int, default=2000)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(max(1, torch.get_num_threads()))
    df = pd.read_parquet(ROOT / "data/processed/corpus.parquet").drop_duplicates("pmid")
    pm = df["pmid"].tolist()
    txt = (df["title"].fillna("") + " " + df["abstract"].fillna("")).tolist()
    atok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Article-Encoder")
    amod = AutoModel.from_pretrained("ncbi/MedCPT-Article-Encoder").eval()
    # queries first (tiny)
    texts = json.loads((ROOT / "data/processed/reviews_text.json").read_text(encoding="utf-8"))
    qtok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Query-Encoder")
    qmod = AutoModel.from_pretrained("ncbi/MedCPT-Query-Encoder").eval()
    rids = sorted(texts)
    qt = enc(qmod, qtok, [texts[r]["title"] for r in rids], 64, 32, "cpu")
    qa = enc(qmod, qtok, [(texts[r]["title"] + ". " + texts[r]["abstract"])[:2000] for r in rids], 256, 8, "cpu")
    np.save(OUT / "q_title.npy", qt); np.save(OUT / "q_abs.npy", qa); (OUT / "q_ids.json").write_text(json.dumps(rids))
    t0 = time.time()
    for c0 in range(0, len(pm), a.chunk):
        f = OUT / f"art_{c0:07d}.npy"
        if f.exists():
            continue
        e = enc(amod, atok, txt[c0:c0 + a.chunk], a.maxlen, a.bs, "cpu")
        np.save(f, e.astype(np.float16))
        print(f"{c0 + len(e)}/{len(pm)}  {(time.time() - t0) / 60:.1f} min", flush=True)
    (OUT / "art_pmids.json").write_text(json.dumps(pm))
    print("DONE")


if __name__ == "__main__":
    main()
