A small AI model was getting numbers wrong in 1 of every 5 answers about Odisha government notices.

After one week of building on Adaption: under 1 in 100. That's on par with GLM-5.2, a frontier model, from a 2B model small enough to run on a laptop.

Meet Patra (ପତ୍ର), my entry for the Adaptive Intelligence Challenge by Adaption and HackCulture.

The problem: 40 million people speak Odia. Government notices about pensions, scholarships and crop support carry exact ₹ amounts, dates and deadlines. When an AI gets one of those wrong, someone misses a deadline or expects the wrong amount.

What Patra does: you give it a notice and ask a question in Odia. It answers only from that notice, keeps every number exactly as written, and says "ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ" ("this is not in the document") instead of guessing.

Week 1, built end to end on Adaption:
📄 3,168 real Odia press releases from PIB Bhubaneswar, plus Odisha CMO and WCD documents. Adaption's Forge read Odia PDFs that a standard PDF reader turned into garbled text.
🧮 A number checker in code: every number in an answer must appear in the notice.
🧪 Adaptive Data, Translate and AutoScientist → 12 fine-tuned Qwen3.5 models (2B and 4B, SFT and DPO).

Results on 465 held-out questions, same 2B model before vs after:
❌ Wrong numbers: 20.1 → 0.7 per 100 answers
✅ Numbers correct: 78.5% → 93.3% (GLM-5.2: 92.8%)
🛑 Refusing a question the notice doesn't answer: 13% → 80%

Next: native Odia readers are checking a 300-question test set from notices issued after the training data, plus closing the remaining refusal gap with DPO and running Patra fully offline.

If you read Odia and want to try it, message me.

@Adaption @HackCulture
#AdaptiveIntelligence #Odia #OpenSourceAI #LowResourceLanguages #SmallModels
