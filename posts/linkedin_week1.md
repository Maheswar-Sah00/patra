Most AI models are confident with numbers. Often too confident.

Ask one about a government scheme in Odia, a language spoken by 40 million people, and it will happily answer. Sometimes the ₹ amount or the date in its answer doesn't exist in the notice it was given.

This week I started building **Patra (ପତ୍ର)** for the Adaptive Intelligence Challenge by @Adaption with @HackCulture: a small open model that reads a government notice it has never seen, answers in Odia, keeps every number exactly as written, and says "this is not in the document" instead of guessing.

What happened in week 1:
📄 Collected 3,300+ real Odia press releases from PIB Bhubaneswar (Jan–Nov 2026), split by date, so the final test uses only notices issued *after* the training data.
🔎 Used Adaption's Forge to read a scanned 18-page Odisha Gazette.
🧮 Wrote a number checker in code: every number in an answer must appear in the source. Even big models told to "copy numbers exactly" invented one in 0.4% of answers; the checker caught all of them.
🧪 5,809 training rows → Adaptive Data → AutoScientist, training now on Qwen3.5-4B.

Next: native Odia readers build the test set, then we measure number errors per 100 answers: small model vs frontier model.

If you speak Odia and want to help test it, message me.

#AdaptiveIntelligence #Adaption #HackCulture #Odia #OpenSourceAI #LowResourceLanguages
