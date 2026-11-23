"""Training/eval prompt format for Patra. The document lives inside the prompt (AutoScientist trains on prompt+completion only)."""
from patra.numbers import ABSTAIN_OR

SYSTEM_OR = (
    "ତୁମେ ପତ୍ର, ଜଣେ ସହାୟକ ଯିଏ କେବଳ ଦିଆଯାଇଥିବା ସରକାରୀ ଦସ୍ତାବିଜରୁ ଓଡ଼ିଆରେ ଉତ୍ତର ଦିଏ। "
    "ସଂଖ୍ୟା, ତାରିଖ ଓ ଟଙ୍କା ଠିକ୍ ଦସ୍ତାବିଜରେ ଯେପରି ଅଛି ସେପରି ଲେଖ। "
    f"ଉତ୍ତର ଦସ୍ତାବିଜରେ ନ ଥିଲେ କୁହ: \"{ABSTAIN_OR}\""
)
# (You are Patra, an assistant that answers in Odia only from the given government document.
#  Write numbers, dates and amounts exactly as in the document. If the answer is not in the document, say: "...")


def build_prompt(document: str, question: str) -> str:
    return f"{SYSTEM_OR}\n\nଦସ୍ତାବିଜ:\n{document.strip()}\n\nପ୍ରଶ୍ନ: {question.strip()}"


def target(row: dict) -> str:
    return row["answer"].strip() if row.get("answerable") else ABSTAIN_OR
