> **Sample output.** This is a real, unedited report produced by running the skill
> end-to-end on the seed **dMel** (arXiv 2407.15835) on 2026-06-30 — shown so you can
> see the kind of deliverable the skill produces before you run it. Its honest gaps are
> kept on purpose: a paper with no arXiv id is flagged rather than dropped, limitations
> are left blank where they couldn't be extracted rather than invented, and code is
> reported "not found" rather than guessed.

---

# What later work did with dMel

**Seed.** [dMel: Speech Tokenization made Simple](https://arxiv.org/abs/2407.15835) (Apple, 2024) — a *codec-free* speech tokenization that discretizes mel-filterbank channels into intensity bins, rather than training a neural audio codec. The pitch: a simpler, more robust discrete speech representation for applying language modeling to speech (ASR + TTS) without a separate learned tokenizer.

**How this map was built.** 13 citing papers (since 2024) were pulled and each judged from its abstract. Only **5 are genuine follow-ups**; the other 8 cite dMel in passing (TTS systems, ASR error-correction, on-device agents) and are not about speech tokenization. Citation counts are a moving snapshot. One follow-up (Tokenized Speech Enhancement) has no arXiv id, so it could not be link-verified or downloaded — flagged below.

**Relationship at a glance**

| Follow-up | Relation | Year | Cites | Code |
|---|---|---|---|---|
| MELD | improves | 2026 | 1 | not found |
| FocalCodec | competes | 2025 | 26 | not found |
| ProsodyLM | competes | 2025 | 2 | not found |
| Continuous-Diffusion SLM (scaling) | competes | 2026 | 0 | not found |
| Tokenized Speech Enhancement | extends | 2025 | 2 | not found (no arXiv) |

> **Code note:** none of the five published a repo discoverable in the paper text — the only links found were to *baselines/dependencies* (e.g. `descript-audio-codec`, `microsoft/unilm`), not the authors' own implementations. Reported as "not found" rather than guessing.

---

## MELD (2026, 1 cite) — improves
**Relation to dMel.** improves — jointly learns a discrete-latent mel-spectrogram representation *with* the speech LM, and reports beating dMel-style baselines.
**Main idea.** A discrete latent variable model over mel-spectrograms, jointly optimized with the autoregressive speech LM (rather than tokenizing first and modeling second), covering TTS, STT, and joint TTS-STT in one model.
**What it changed vs dMel.** Replaces dMel's *fixed* intensity-bin discretization with a *learned* discrete latent trained end-to-end with the LM. Its conclusion states it "improves STT performance over codec-based and discretized mel-spectrogram baselines while maintaining strong zero-shot TTS quality" — dMel is precisely a discretized mel-spectrogram baseline.
**Limitations (as stated).** The paper has a dedicated Limitations section; it was not cleanly extracted in this digest run, so it is not quoted here rather than paraphrased inaccurately.
**Code.** not found.

## FocalCodec (2025, 26 cites) — competes
**Relation to dMel.** competes — a learned low-bitrate **neural codec**, i.e. exactly the codec-based route dMel positions itself against; a parallel alternative in the speech-tokenizer space, with no head-to-head win over dMel claimed.
**Main idea.** A single binary-codebook codec built on focal modulation networks, aiming to keep both semantic and acoustic information at low bitrate without multi-codebook complexity.
**What it changed vs dMel.** Opposite design philosophy — invests in a trained codec (the complexity dMel set out to avoid) to push bitrate/quality, rather than using fixed mel bins.
**Limitations (as stated).** Not separately extracted in this run; not invented here.
**Code.** not found (only baseline repos appear in the text).

## ProsodyLM (2025, 2 cites) — competes
**Relation to dMel.** competes — proposes an alternative, prosody-friendly tokenization, arguing the standard discretize-then-LLM paradigm (dMel's family) underperforms on prosody.
**Main idea.** A tokenization scheme designed so a speech LM can learn content–prosody interdependency, which the authors find the mainstream discrete-token pipeline does not capture well via pre-training alone.
**What it changed vs dMel.** Reframes the tokenizer around prosody rather than simplicity/robustness; an alternative target, not a drop-in improvement.
**Limitations (as stated).** Not separately extracted in this run.
**Code.** not found.

## Continuous-Diffusion Spoken LM — scaling study (2026, 0 cites) — competes
**Relation to dMel.** competes — explicitly motivated by discretization being a bottleneck; explores a *continuous* diffusion SLM as the alternative to discrete tokens like dMel's.
**Main idea.** Studies scaling laws for continuous-diffusion SLMs (introducing a phoneme-JSD metric), arguing the continuous route sidesteps the discretization bottleneck of AR token models.
**What it changed vs dMel.** Abandons discrete tokens altogether — the antithesis of dMel's approach. A fresh (0-cite) paper surfaced by the recency lane, not by citations.
**Limitations (as stated).** Not separately extracted in this run.
**Code.** not found.

## Tokenized Generative Speech Enhancement (2025, 2 cites) — extends
**Relation to dMel.** extends — directly **uses dMel** as its representation for a new task.
**Main idea.** An encoder-decoder language model that maps *noisy* dMel tokens to *enhanced* dMel tokens for speech enhancement, then a flow-matching model de-quantizes them back to continuous audio.
**What it changed vs dMel.** Carries dMel into generative speech enhancement (a task dMel didn't target), exploiting that dMel needs no trained tokenizer.
**Limitations (as stated).** Not separately extracted — **and note this paper has no arXiv id**, so it could not be link-verified or downloaded in this run; the summary is from its abstract only.
**Code.** not found.
