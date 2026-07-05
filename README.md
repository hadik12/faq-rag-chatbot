# faq rag chatbot

an embeddable support chatbot that answers questions using only your own docs, a fastapi backend does the retrieval and a dependency-free js widget drops onto any site with one script tag, when the answer isn't in the docs it says so instead of making something up

## the problem

businesses get the same questions over and over, ones already answered in their docs which customers don't read, and a generic llm chatbot is worse than nothing here because it will confidently invent policies and prices that aren't true, for a customer-facing bot hallucination is a liability not a quirk

## what it does

- grounded answers, on `/ingest` your md/txt/pdf files get split into heading-aware chunks, embedded with gemini (gemini-embedding-001) and stored in a local chromadb, on `/chat` it embeds the question, pulls the top 3 chunks and tells gemini to answer only from those
- no hallucination, if the retrieved context doesn't have the answer it replies "i don't know based on the available documentation"
- source attribution, every grounded answer returns which docs/sections it used, shown under the answer in the widget
- embeddable widget, `widget.js` is plain js/css, one script tag adds a floating chat bubble, color and title set via data-attributes
- runs out of the box, the backend auto-ingests the bundled knowledge base on first start

## result

verified live in the browser against a demo knowledge base (docs for a made-up antivirus product)

![screenshot](docs/screenshot.png)

grounded question gets an answer with its source line, and a question the docs don't cover ("do you sell t-shirts?") gets the "i don't know" reply with no source, which is the whole point

## run it

```
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env     # add your GEMINI_API_KEY, free from https://ai.google.dev
uvicorn main:app --reload
```

then open http://localhost:8000/ and try the suggested question chips

## files

```
backend/
  main.py         fastapi, /ingest /chat /health, serves the demo + widget
  ingestion.py    document loading + heading-aware chunking
  rag.py          gemini embeddings, chromadb store, grounded generation
widget/
  widget.js       embeddable vanilla-js chat widget
  widget.css      widget styles
  demo.html       sample site with the widget + try-me questions
knowledge_base/   demo docs ingested on first run
```
