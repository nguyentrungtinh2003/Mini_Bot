"""Ask the assistant a question: python ask.py "How do I add a YouTube video?" """
import os
import sys

from dotenv import load_dotenv

from uploader import get_client, get_store, metadata_of

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def main():
    load_dotenv()
    question = " ".join(sys.argv[1:]) or "How do I add a YouTube video?"
    client = get_client()
    store = get_store(client)
    interaction = client.interactions.create(
       model=os.getenv("MODEL", "gemini-3.5-flash-lite"),
        system_instruction=SYSTEM_PROMPT,
        input=question,
        tools=[{"type": "file_search", "file_search_store_names": [store.name]}],
    )

    answer, cited = "", []
    for step in interaction.steps:
        if step.type != "model_output":
            continue
        for block in step.content:
            if block.type == "text":
                answer += block.text
                cited += [a.file_name for a in (block.annotations or [])
                          if a.type == "file_citation"]
    print(f"Q: {question}\n\n{answer}")

    # If the model did not write the URLs itself, add them from its citations
    if "Article URL:" not in answer:
        urls = {d.display_name: metadata_of(d).get("url")
                for d in client.file_search_stores.documents.list(parent=store.name)}
        links = dict.fromkeys(urls[name] for name in cited if urls.get(name))
        for url in list(links)[:3]:
            print(f"Article URL: {url}")


if __name__ == "__main__":
    main()
