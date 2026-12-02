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
    ap.add_argument("--corpus", default="corpus.parquet", help="parquet under data/processed to embed (e.g. gold_cohen.parquet)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(max(1, torch.get_num_threads()))
    df = pd.read_parquet(ROOT / "data/processed" / a.corpus).drop_duplicates("pmid")
    done = set()
    for f in sorted(OUT.glob("shard_*.npz")):
        done |= set(np.load(f, allow_pickle=False)["pmids"].tolist())
    todo = df[~df["pmid"].isin(done)]
    print(f"corpus pmids={len(df)} already embedded={len(done)} todo={len(todo)}", flush=True)
    atok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Article-Encoder")
    amod = AutoModel.from_pretrained("ncbi/MedCPT-Article-Encoder").eval()
    texts = json.loads((ROOT / "data/processed/reviews_text.json").read_text(encoding="utf-8"))
    gp = ROOT / "data/processed/gold_text.json"
    if gp.exists():
        texts.update(json.loads(gp.read_text(encoding="utf-8")))
    qtok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Query-Encoder")
    qmod = AutoModel.from_pretrained("ncbi/MedCPT-Query-Encoder").eval()
    rids = sorted(texts)
    qt = enc(qmod, qtok, [texts[r]["title"] for r in rids], 64, 32, "cpu")
    qa = enc(qmod, qtok, [(texts[r]["title"] + ". " + texts[r]["abstract"])[:2000] for r in rids], 256, 8, "cpu")
    np.savez(OUT / "queries.npz", ids=np.array(rids), title=qt, abs=qa)
    t0 = time.time()
    n_shard = len(list(OUT.glob("shard_*.npz")))
    pm = todo["pmid"].tolist()
    txt = (todo["title"].fillna("") + " " + todo["abstract"].fillna("")).tolist()
    for c0 in range(0, len(pm), a.chunk):
        e = enc(amod, atok, txt[c0:c0 + a.chunk], a.maxlen, a.bs, "cpu")
        np.savez(OUT / f"shard_{n_shard:05d}.npz", pmids=np.array(pm[c0:c0 + a.chunk]), emb=e.astype(np.float16))
        n_shard += 1
        print(f"{c0 + len(e)}/{len(pm)}  {(time.time() - t0) / 60:.1f} min", flush=True)
    print("DONE")


if __name__ == "__main__":
    main()
