# Plan: a paid API that reads handwritten English

*Research and planning notes, December 2026*

## Short answers

**Is there a Python package like Tesseract for handwriting?** Tesseract itself is a poor fit. It was built for printed text, and people who tried retraining it on handwriting report low accuracy ([Tesseract forum](https://groups.google.com/g/tesseract-ocr/c/LaKa52TBKYg/m/e7Wgo26MAQAJ), [iText KB](https://kb.itextpdf.com/itext/pdfocr-is-handwriting-recognition-supported)). These are the main open models that do read handwriting:

| Model | What it is | Licence | Fit for a paid API |
|---|---|---|---|
| **TrOCR** (Microsoft, via Hugging Face `transformers`) | Reads one line of text at a time | Weights are MIT, but the handwriting versions were trained on IAM, which is for non-commercial research only | ⚠️ Legally risky as shipped. Retrain it on data that may be used commercially |
| **olmOCR 2** (Allen AI) | 7B vision-language model that reads whole pages, built on Qwen2.5-VL-7B | Reported as Apache 2.0 | ✅ Good candidate. Ranked near the top on cursive handwriting in one vendor comparison |
| **Qwen2.5-VL-7B-Instruct** | General vision-language model that can be fine-tuned to read handwriting | Believed to be Apache 2.0 for the 7B, but the 3B and 72B have other licences. Check the model card | ✅ Good starting point for fine-tuning |
| **Chandra OCR 2** (Datalab) | Strong on handwritten forms | Free weights only for organisations under about $2M in revenue or funding | ⚠️ Fine early on; needs a paid licence after growth |
| **Kraken, PyLaia** | Classic handwriting recognisers, mostly used for historical documents | Open source | Useful as reference designs |
| **PaddleOCR, docTR, EasyOCR** | Mainly printed text | Apache 2.0 | Use them only to **find the lines of text** on a page, not to read them |

**Are there research papers to build on?** Yes. The field is mature, and the path from older to newer methods is clear (see the reading list below).

## The business reality (read this first)

- **Price competition:** Google Vision, AWS Textract and Azure Read all read handwriting for about **$1.50 per 1,000 pages** ([comparison](https://imagetotable.ai/blog/google-vs-aws-vs-azure-ocr-2026), [pricing](https://aliteq.com/idp-pricing-per-page)). A general "handwriting to text" API won't beat them on price at launch.
- **Accuracy competition:** large language models already score about 1.7% character error rate (CER) on IAM, the standard handwriting benchmark ([Emerald 2025](https://www.emerald.com/jd/article/81/7/334/1275080/Benchmarking-large-language-models-for-handwritten)). CER is the share of characters read wrong. Plenty of competitors are already that accurate.
- **Where the product can win:** pick a niche. Options:
  - A document type the big APIs read badly, such as handwritten forms, medical or field notes, school exams or delivery slips.
  - Exact punctuation and symbols, with a confidence score for every character.
  - Private or on-premises deployment, with no data kept.
  - Structured JSON output, such as "field → value".
- **What makes the product hard to copy:** owned, licensed handwriting data and test sets, not the model design.
- **Licensing is the main legal risk:**
  - **IAM:** non-commercial research only ([official site](https://fki.tic.heia-fr.ch/databases/iam-handwriting-database)).
  - **Imgur5K:** licensed CC-BY-NC, which bans commercial use ([GitHub issue](https://github.com/facebookresearch/IMGUR5K-Handwriting-Dataset/issues/6)).
  - **GNHK:** CC-BY-4.0, so commercial use is allowed with credit ([repo](https://github.com/GoodNotes/GNHK-dataset)).
  - Get legal advice before launch.

## How the system works

```
image / PDF
  → clean up the image (straighten, fix contrast, split PDF pages)
  → find the text lines (PaddleOCR or docTR detector, Apache 2.0)
  → read each line (character model, or a fine-tuned vision-language model)
  → fix likely mistakes with a language model (beam search + word statistics)
  → JSON output: text, lines and words with positions, confidence per character
```

**Recommended path: run two engines.**

1. **Accurate engine, built first:** fine-tune Qwen2.5-VL-7B or olmOCR 2 on licensed handwriting data. It gives the best accuracy fastest and handles reading order and punctuation itself. The downside is that it needs a GPU and costs more per page.
2. **Cheap engine, built in phase 3:** an in-house line reader, a CNN or Vision Transformer encoder trained with CTC. Prior art: HTR-VT and HTR-ConvText. It's about 10–50 times cheaper to run and can run on CPU. Send easy pages to it and hard pages to engine 1, using its confidence score to decide.

This doesn't reuse the MNIST code. Cutting a drawing into separate characters, as in `double_digit_enhancement.md`, fails on cursive writing, where letters join up. These models read a whole line as a sequence instead.

**Characters supported:** letters a–z and A–Z, digits 0–9, and the punctuation `. , ; : ! ? ' " - – ( ) [ ] / \ & @ # % $ + = * _`, plus spaces. That's about 95 symbols.

- The output is normalised so dash and quote variants are consistent. As an option, the original dash or quote style can be kept.
- A separate error rate is tracked for punctuation, because small marks like commas and hyphens are what models miss most.

## Training data (all must be licensed for commercial use)

1. **GNHK:** about 690 pages of English handwriting photographed in real conditions, CC-BY-4.0.
2. **Synthetic data:** render real English text in handwriting-style fonts (for example Google Fonts handwriting fonts under the OFL licence, which allows commercial use). Add distortion such as warping, blur, ink and paper texture, plus StackMix and Blot augmentation ([paper](https://arxiv.org/pdf/2108.11667)). This makes millions of examples cheaply and covers every punctuation mark.
3. **Collected data:** pay writers to copy text chosen to include lots of punctuation, with signed consent and licence terms. Aim for at least 500 writers and 50k lines. This is the real advantage over competitors.
4. **Avoid** IAM, Imgur5K, and handwriting generators trained on IAM-OnLine, except for internal comparisons that never ship.

## Reading list

| Paper | Why it matters |
|---|---|
| Graves et al., 2006, CTC | The basic method for training a model to read a line without cutting it into characters |
| Shi et al., 2015, CRNN ([arXiv 1507.05717](https://arxiv.org/abs/1507.05717)) | The classic CNN, recurrent layer and CTC design, and the simplest working baseline |
| Puigcerver, 2017, *Are Multidimensional Recurrent Layers Really Necessary for HTR?* | A strong, simple line reader |
| Yousef & Bishop, CVPR 2020, OrigamiNet | Reads whole paragraphs without finding lines first (3.1% CER on IAM) |
| Li et al., TrOCR ([arXiv 2109.10282](https://arxiv.org/abs/2109.10282)) | Transformer encoder-decoder design with a pre-training recipe |
| Coquenet et al., DAN (TPAMI 2023) | Reads a whole page end to end, including reading order |
| HTR-VT, 2024 ([arXiv 2409.08573](https://arxiv.org/pdf/2409.08573)) | Vision Transformer that works with limited data. Good design for the cheap engine |
| HTR-ConvText, 2025 ([arXiv 2512.05021](https://arxiv.org/pdf/2512.05021)) | Recent convolution and Transformer hybrid, about 4.0% CER on IAM |
| Structure-aware graph HTR ([IJCAI 2025](https://ijcai.org/proceedings/2025/0574.pdf)) | Recent state-of-the-art claims on IAM, RIMES and ICDAR |
| olmOCR ([arXiv 2503.19546](https://arxiv.org/abs/2503.19546)) | Recipe for fine-tuning a vision-language model for OCR, with open training code |

Results across papers aren't directly comparable, because papers use different IAM data splits and some ignore upper versus lower case.

## Phases

| Phase | Work | Done when |
|---|---|---|
| **0. Prove there's a gap (2–3 weeks)** | Choose a niche. Build a test set of 300 or more pages in it, with rights to use them. Measure Google, Azure, Textract, olmOCR 2 and Qwen2.5-VL on CER, word error rate and punctuation errors | A written result says either "open model plus fine-tuning can beat the cloud APIs on X" or "pick another niche" |
| **1. Accurate engine (4–6 weeks)** | Line finding plus a fine-tuned vision-language model (LoRA fine-tuning on GNHK, synthetic and early collected data). Evaluation script in CI | Beats the best cloud API on the niche test set, with punctuation errors at least 30% below the base model |
| **2. API beta (3–4 weeks)** | FastAPI `POST /v1/recognize` that takes an image or PDF and returns JSON. Background jobs for multi-page PDFs. API keys, usage counting and Stripe usage-based billing. GPU serving on a managed platform (Modal, RunPod or Replicate) to avoid managing Docker and Kubernetes early. Images deleted after processing by default | 10 beta customers. 95% of single pages return within 3 seconds. Billing is accurate |
| **3. Cheap engine and routing (6–8 weeks)** | Train an HTR-VT-style CTC reader with a word-statistics language model (KenLM + pyctcdecode). Send pages it's confident about to it, and the rest to the vision-language model | Cost per 1,000 pages down at least 5 times with less than 0.5 points of CER lost |
| **4. Harden** | Writer data collection running continuously. Customers can submit corrections that feed back into training (only with their consent). SOC 2 and GDPR groundwork. Regular re-testing | Accuracy improves each month on a fixed test set |

**Risks:**

- Training data licensing.
- GPU costs exceeding what customers will pay. Phase 0 should include cost per page.
- The big providers improving faster. The niche focus is the defence.
- Personal data such as medical notes, which brings regulation: HIPAA in the US, GDPR in Europe.

**Next step:** phase 0. Choosing the niche is the decision that matters most, and the benchmark shows whether there's a business before any training starts.

## Sources

- [Roboflow: best open-source OCR 2026](https://blog.roboflow.com/best-open-source-ocr-models/)
- [LlamaIndex: AI handwriting recognition compared](https://www.llamaindex.ai/insights/best-ai-for-handwriting-recognition)
- [portalZINE: open-source OCR with an API](https://portalzine.de/modern-open-source-ocr-with-an-api-in-2026-tika-docling-deepseek-ocr-and-the-rest/)
- [TrOCR model card](https://huggingface.co/microsoft/trocr-base-handwritten)
- [IAM database](https://fki.tic.heia-fr.ch/databases/iam-handwriting-database)
- [GNHK dataset](https://github.com/GoodNotes/GNHK-dataset)
- [Imgur5K licence issue](https://github.com/facebookresearch/IMGUR5K-Handwriting-Dataset/issues/6)
- [olmOCR 2](https://allenai.org/blog/olmocr-2)
- [Qwen2.5-VL licence discussion](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/discussions/35)
- [Hugging Face: open OCR models](https://huggingface.co/blog/ocr-open-models)
- [HTR-VT](https://arxiv.org/pdf/2409.08573)
- [HTR-ConvText](https://arxiv.org/pdf/2512.05021)
- [IJCAI 2025 structure-aware HTR](https://ijcai.org/proceedings/2025/0574.pdf)
- [StackMix](https://arxiv.org/pdf/2108.11667)
- [Emerald: LLMs for HTR](https://www.emerald.com/jd/article/81/7/334/1275080/Benchmarking-large-language-models-for-handwritten)
- [Tesseract handwriting thread](https://groups.google.com/g/tesseract-ocr/c/LaKa52TBKYg/m/e7Wgo26MAQAJ)
- [iText KB on handwriting](https://kb.itextpdf.com/itext/pdfocr-is-handwriting-recognition-supported)
- [Cloud OCR comparison 2026](https://imagetotable.ai/blog/google-vs-aws-vs-azure-ocr-2026)
- [IDP pricing per page](https://aliteq.com/idp-pricing-per-page)
