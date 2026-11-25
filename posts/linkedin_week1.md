A small AI model was getting numbers wrong in 1 of every 5 answers about Odisha government notices.

After one week of building on Adaption: under 1 in 100. And our 4B model now gets more numbers right than GLM-5.2, a frontier model, and never invented a number on notices it had never seen.

Meet Patra (ପତ୍ର), my entry for the Adaptive Intelligence Challenge by Adaption and HackCulture.

Why now: since January 2026, Odisha requires all government work to be done in Odia. Notices about pensions, scholarships and crop support carry exact ₹ amounts, dates and deadlines. When an AI gets one wrong, someone misses a deadline or expects the wrong amount. And open models are weaker in Odia: the same model got 89% of numbers right in Hindi and Telugu, but only 79% in Odia.

What Patra does: you give it a notice and ask a question in Odia. It answers only from that notice, keeps every number exactly as written, and says "ଏହି ତଥ୍ୟ ଦିଆଯାଇଥିବା ଦସ୍ତାବିଜରେ ନାହିଁ" ("this is not in the document") instead of guessing.

Week 1, built end to end on Adaption:
📄 3,168 real Odia press releases from PIB Bhubaneswar, plus Odisha CMO, WCD and department notices. Adaption's Forge read Odia PDFs that a standard PDF reader turned into garbled text.
🧮 A number checker in code: every number in an answer must appear in the notice.
🧪 Adaptive Data, Translate and AutoScientist → 15 fine-tuned Qwen3.5 models (2B and 4B).

Results on 465 held-out questions:
❌ Wrong numbers (2B, before → after): 20.1 → 0.7 per 100 answers
✅ Numbers correct (4B): 78.9% → 95.5% (GLM-5.2: 92.8%)
🛑 Refusing tempting questions the notice doesn't answer (4B): 97.1% (GLM-5.2: 97.0%)

Where it still trails: on scanned department letters, frontier models still refuse unanswerable questions more often (92% vs 100%). That's next week's work.

Next: native Odia readers are checking a 300-question test set from notices issued after the training data, and Patra is going fully offline on a laptop.

If you read Odia and want to try it, message me.

@Adaption @HackCulture
#AdaptiveIntelligence #Odia #OpenSourceAI #LowResourceLanguages #SmallModels
